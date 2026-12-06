"""Tests of ``quicken_helper.grocery.repository`` on an in-memory database.

Every value is synthetic. The database is SQLite in memory with every
production migration applied; no file is created.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from sqlalchemy.exc import StatementError

from quicken_helper.grocery.model import (
    STATUS_OK,
    BaselineSource,
    ClassSource,
    GroceryClass,
    GroceryCorrection,
    GroceryLine,
    JudgmentResult,
    LineBuckets,
    PriceCacheEntry,
    TransactionBuckets,
    TransactionSummary,
)
from quicken_helper.grocery.repository import SqlGroceryRepository
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import Database, create_memory_database
from quicken_helper.storage.errors import InvalidMoneyValueError

FIXED_TIME = datetime(2026, 2, 1, 12, 0, tzinfo=UTC)
ORDER_KEY = "example-retailer:SYN-ORDER-0001"


def d(text: str) -> Decimal:
    """Return ``text`` as a ``Decimal``."""
    return Decimal(text)


def make_line(
    sequence: int = 0,
    *,
    order_key: str = ORDER_KEY,
    actual: str = "5.00",
    necessary: str = "4.00",
    premium: str = "1.00",
    unit_price: str | None = "4.00",
    pack_size: str | None = "1",
) -> GroceryLine:
    """Build one synthetic necessary line."""
    return GroceryLine(
        order_key=order_key,
        item_sequence=sequence,
        transaction_key="txn-0001",
        description="Synthetic Organic Eggs 12 ct",
        normalized_description="eggs",
        canonical="eggs",
        classification=GroceryClass.NECESSARY,
        class_source=ClassSource.LIST,
        is_deposit=False,
        baseline_source=BaselineSource.BLS,
        baseline_unit_price=None if unit_price is None else d(unit_price),
        baseline_unit="dozen",
        baseline_period="2026-01",
        quantity=d("1"),
        pack_size=None if pack_size is None else d(pack_size),
        pack_unit="ct",
        buckets=LineBuckets(
            actual=d(actual),
            necessary=d(necessary),
            premium=d(premium),
            discretionary=d("0"),
        ),
        flags=("review", "size_unparsed"),
        list_version="synthetic-version-1",
    )


def make_summary(
    *, transaction_key: str = "txn-0001", subtotal: str = "5.00"
) -> TransactionSummary:
    """Build one synthetic summary."""
    return TransactionSummary(
        transaction_key=transaction_key,
        order_key=ORDER_KEY,
        purchase_date=date(2026, 1, 15),
        merchant="Example Market",
        buckets=TransactionBuckets(
            subtotal=d(subtotal),
            necessary=d("4.00"),
            premium=d("1.00"),
            discretionary=d("0.00"),
            status=STATUS_OK,
        ),
    )


def make_price(*, value: str = "3.989", period: str = "M01") -> PriceCacheEntry:
    """Build one synthetic cached price."""
    return PriceCacheEntry(
        source="bls",
        series_id="APU0000708111",
        area_code="0000",
        year=2026,
        period=period,
        value=d(value),
        unit="dozen",
        fetched_at=FIXED_TIME,
    )


@pytest.fixture
def database() -> Iterator[Database]:
    """Yield a new in-memory database with every migration applied."""
    memory = create_memory_database(build_registry(), clock=lambda: FIXED_TIME)
    yield memory
    memory.dispose()


@pytest.fixture
def repository(database: Database) -> SqlGroceryRepository:
    """Return a repository over the in-memory database with a fixed clock."""
    return SqlGroceryRepository(lambda: database, clock=lambda: FIXED_TIME)


def test_money_columns_read_back_as_decimal(
    repository: SqlGroceryRepository,
) -> None:
    """Every amount of a stored line and summary reads back as ``Decimal``."""
    # Arrange
    line = make_line()
    summary = make_summary()

    # Act
    repository.store_transaction(summary, [line])
    stored_line = repository.item_lines()[0]
    stored_summary = repository.transaction_summaries()[0]

    # Assert
    assert stored_line == line
    assert stored_summary == summary
    amounts = (
        stored_line.buckets.actual,
        stored_line.buckets.necessary,
        stored_line.buckets.premium,
        stored_line.buckets.discretionary,
        stored_line.baseline_unit_price,
        stored_line.quantity,
        stored_line.pack_size,
        stored_summary.buckets.subtotal,
        stored_summary.buckets.necessary,
        stored_summary.buckets.premium,
        stored_summary.buckets.discretionary,
    )
    assert all(isinstance(amount, Decimal) for amount in amounts)
    assert stored_line.flags == ("review", "size_unparsed")
    assert stored_summary.purchase_date == date(2026, 1, 15)


def test_nullable_line_columns_read_back_as_none(
    repository: SqlGroceryRepository,
) -> None:
    """A discretionary line without a baseline stores and reads ``None`` values."""
    # Arrange
    line = replace(
        make_line(unit_price=None, pack_size=None),
        canonical=None,
        classification=GroceryClass.DISCRETIONARY,
        class_source=ClassSource.JUDGMENT,
        baseline_source=None,
        baseline_unit=None,
        baseline_period=None,
        pack_unit=None,
        flags=(),
    )

    # Act
    repository.store_transaction(make_summary(), [line])

    # Assert
    assert repository.item_lines() == (line,)


def test_pack_size_is_stored_at_the_column_scale(
    repository: SqlGroceryRepository,
) -> None:
    """A pack size with more than four fractional digits is rounded half-even."""
    # Arrange
    line = make_line(pack_size="0.06255")

    # Act
    repository.store_transaction(make_summary(), [line])

    # Assert
    assert repository.item_lines()[0].pack_size == d("0.0626")


def test_repeated_upsert_leaves_identical_rows(
    repository: SqlGroceryRepository,
) -> None:
    """Storing the same transaction twice leaves the same single rows."""
    # Arrange
    lines = [make_line(0), make_line(1)]
    summary = make_summary()

    # Act
    repository.store_transaction(summary, lines)
    first = (repository.item_lines(), repository.transaction_summaries())
    repository.store_transaction(summary, lines)
    second = (repository.item_lines(), repository.transaction_summaries())

    # Assert
    assert first == second
    assert len(second[0]) == 2
    assert len(second[1]) == 1


def test_item_upsert_keyed_by_order_key_and_sequence(
    repository: SqlGroceryRepository,
) -> None:
    """A line replaces only the row with its order key and item sequence."""
    # Arrange
    other_order = "example-retailer:SYN-ORDER-0002"
    repository.store_transaction(
        make_summary(),
        [make_line(0), make_line(1), make_line(0, order_key=other_order)],
    )
    replacement = make_line(1, actual="9.00", necessary="8.00")

    # Act: the store holds the full line set of the transaction key.
    repository.store_transaction(
        make_summary(),
        [make_line(0), replacement, make_line(0, order_key=other_order)],
    )
    stored = {
        (line.order_key, line.item_sequence): line for line in repository.item_lines()
    }

    # Assert
    assert len(stored) == 3
    assert stored[(ORDER_KEY, 1)] == replacement
    assert stored[(ORDER_KEY, 0)] == make_line(0)
    assert stored[(other_order, 0)] == make_line(0, order_key=other_order)


def test_summary_upsert_keyed_by_transaction_key(
    repository: SqlGroceryRepository,
) -> None:
    """A summary replaces only the row with its transaction key."""
    # Arrange
    repository.store_transaction(make_summary(), [])
    repository.store_transaction(make_summary(transaction_key="txn-0002"), [])
    replacement = make_summary(subtotal="7.25")

    # Act
    repository.store_transaction(replacement, [])
    stored = {row.transaction_key: row for row in repository.transaction_summaries()}

    # Assert
    assert len(stored) == 2
    assert stored["txn-0001"] == replacement
    assert stored["txn-0002"] == make_summary(transaction_key="txn-0002")


def test_price_cache_round_trip(repository: SqlGroceryRepository) -> None:
    """A cached price reads back equal, replaces its key, and is series-scoped."""
    # Arrange
    january = make_price()
    february = make_price(value="4.10", period="M02")
    other_series = replace(make_price(), series_id="APU0000703112")

    # Act
    repository.put_cached_price(make_price(value="1.00"))
    repository.put_cached_price(january)
    repository.put_cached_price(february)
    repository.put_cached_price(other_series)
    cached = repository.cached_prices("bls", "APU0000708111")

    # Assert
    assert cached == (january, replace(february, value=d("4.100000")))
    assert cached[0].fetched_at == FIXED_TIME
    assert repository.cached_prices("bls", "APU0000000000") == ()


def test_judgment_cache_round_trip(repository: SqlGroceryRepository) -> None:
    """A judgment reads back under its key and misses under any other key."""
    # Arrange
    judgment = JudgmentResult(
        classification=GroceryClass.NECESSARY, generic_name="eggs", low_confidence=False
    )
    replacement = JudgmentResult(classification=GroceryClass.DISCRETIONARY)

    # Act
    repository.put_judgment("synthetic eggs", "Example Market", "v1", judgment)
    first = repository.get_judgment("synthetic eggs", "Example Market", "v1")
    repository.put_judgment("synthetic eggs", "Example Market", "v1", replacement)
    second = repository.get_judgment("synthetic eggs", "Example Market", "v1")

    # Assert
    assert first == judgment
    assert second == replacement
    assert repository.get_judgment("synthetic eggs", "Other Market", "v1") is None
    assert repository.get_judgment("synthetic eggs", "Example Market", "v2") is None
    assert repository.get_judgment("other text", "Example Market", "v1") is None


def test_corrections_insert(repository: SqlGroceryRepository) -> None:
    """Each correction is a new row, returned in insertion order."""
    # Arrange
    named = GroceryCorrection(
        normalized_description="synthetic lettuce",
        classification=GroceryClass.NECESSARY,
        canonical="lettuce",
    )
    unnamed = GroceryCorrection(
        normalized_description="synthetic candy",
        classification=GroceryClass.DISCRETIONARY,
        canonical=None,
    )

    # Act
    repository.add_correction(named)
    repository.add_correction(unnamed)
    repository.add_correction(named)

    # Assert
    assert repository.corrections() == (named, unnamed, named)


def test_unit_price_and_cache_value_keep_six_fractional_digits(
    repository: SqlGroceryRepository,
) -> None:
    """A unit price and a cache value with fractional digits read back equal."""
    # Arrange
    line = make_line(unit_price="4.123456")
    price = make_price(value="3.989")

    # Act
    repository.store_transaction(make_summary(), [line])
    repository.put_cached_price(price)

    # Assert
    assert repository.item_lines()[0].baseline_unit_price == d("4.123456")
    assert repository.cached_prices("bls", "APU0000708111")[0].value == d("3.989")


def test_store_transaction_is_atomic(repository: SqlGroceryRepository) -> None:
    """A summary amount that needs rounding stores neither summary nor lines."""
    # Arrange
    summary = make_summary(subtotal="1.005")

    # Act
    with pytest.raises(StatementError) as caught:
        repository.store_transaction(summary, [make_line(0), make_line(1)])

    # Assert
    assert isinstance(caught.value.orig, InvalidMoneyValueError)
    assert repository.item_lines() == ()
    assert repository.transaction_summaries() == ()


def _keys(repository: SqlGroceryRepository) -> list[tuple[str, int, str]]:
    """Return order key, item sequence, and transaction key of each stored row."""
    # Read every stored row in its storage order.
    return [
        (line.order_key, line.item_sequence, line.transaction_key)
        for line in repository.item_lines()
    ]


def test_store_transaction_removes_rows_absent_from_the_new_line_set(
    repository: SqlGroceryRepository,
) -> None:
    """A second store with one of two lines leaves one row of the transaction."""
    # Arrange
    repository.store_transaction(make_summary(), [make_line(0), make_line(1)])

    # Act
    repository.store_transaction(make_summary(), [make_line(1)])

    # Assert
    assert _keys(repository) == [(ORDER_KEY, 1, "txn-0001")]
    assert len(repository.transaction_summaries()) == 1


def test_store_transaction_keeps_rows_of_other_transactions(
    repository: SqlGroceryRepository,
) -> None:
    """A store removes no row that belongs to another transaction key."""
    # Arrange
    other_order = "example-retailer:SYN-ORDER-0002"
    other_line = replace(
        make_line(0, order_key=other_order), transaction_key="txn-0002"
    )
    repository.store_transaction(make_summary(), [make_line(0), make_line(1)])
    repository.store_transaction(make_summary(transaction_key="txn-0002"), [other_line])

    # Act
    repository.store_transaction(make_summary(), [make_line(0)])

    # Assert
    assert _keys(repository) == [
        (ORDER_KEY, 0, "txn-0001"),
        (other_order, 0, "txn-0002"),
    ]


def test_failed_store_keeps_the_previous_rows(
    repository: SqlGroceryRepository,
) -> None:
    """A store that fails removes none of the rows of the earlier store."""
    # Arrange
    repository.store_transaction(make_summary(), [make_line(0), make_line(1)])

    # Act
    with pytest.raises(StatementError) as caught:
        repository.store_transaction(make_summary(subtotal="1.005"), [make_line(1)])

    # Assert
    assert isinstance(caught.value.orig, InvalidMoneyValueError)
    assert _keys(repository) == [(ORDER_KEY, 0, "txn-0001"), (ORDER_KEY, 1, "txn-0001")]
    assert repository.transaction_summaries() == (make_summary(),)


def test_delete_transactions_removes_summaries_and_rows(
    repository: SqlGroceryRepository,
) -> None:
    """Deleting one of two keys leaves the summary and rows of the other key."""
    # Arrange
    other_order = "example-retailer:SYN-ORDER-0002"
    other_line = replace(
        make_line(0, order_key=other_order), transaction_key="txn-0002"
    )
    other_summary = make_summary(transaction_key="txn-0002")
    repository.store_transaction(make_summary(), [make_line(0), make_line(1)])
    repository.store_transaction(other_summary, [other_line])

    # Act
    repository.delete_transactions(["txn-0001"])

    # Assert
    assert _keys(repository) == [(other_order, 0, "txn-0002")]
    assert repository.transaction_summaries() == (other_summary,)


def test_delete_transactions_with_no_key_writes_nothing(database: Database) -> None:
    """An empty key sequence opens no transaction and removes nothing."""
    # Arrange
    calls: list[int] = []

    def accessor() -> Database:
        """Record the call and return the database."""
        calls.append(1)
        return database

    repository = SqlGroceryRepository(accessor, clock=lambda: FIXED_TIME)
    repository.store_transaction(make_summary(), [make_line(0)])
    calls_before = len(calls)

    # Act
    repository.delete_transactions([])

    # Assert
    assert len(calls) == calls_before
    assert len(repository.item_lines()) == 1
    assert len(repository.transaction_summaries()) == 1


def test_repository_construction_does_not_call_database(database: Database) -> None:
    """The database callable is first called by an operation."""
    # Arrange
    calls: list[int] = []

    def accessor() -> Database:
        """Record the call and return the database."""
        calls.append(1)
        return database

    factory: Callable[[], Database] = accessor

    # Act
    repository = SqlGroceryRepository(factory)
    after_construction = len(calls)
    repository.item_lines()

    # Assert
    assert after_construction == 0
    assert len(calls) == 1


def test_default_clock_stamps_a_judgment(database: Database) -> None:
    """Without an injected clock the repository still stores and reads a judgment."""
    # Arrange
    repository = SqlGroceryRepository(lambda: database)
    judgment = JudgmentResult(classification=GroceryClass.NECESSARY)

    # Act
    repository.put_judgment("synthetic text", "Example Market", "v1", judgment)

    # Assert
    assert repository.get_judgment("synthetic text", "Example Market", "v1") == judgment
