"""Tests for ``quicken_helper.splits.repository`` on in-memory SQLite.

Each test builds its own database with every production migration and a
fixed, steppable clock. Builds come from the real pure builder over synthetic
inputs (retailer ``example``, payee ``Example Store``, key ``txn-0001``).
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import MetaData, func, select

from quicken_helper.splits.builder import build_splits
from quicken_helper.splits.errors import ReviewStorageError
from quicken_helper.splits.flags import FlagReason, SplitMode
from quicken_helper.splits.migrations import build_tables_v1
from quicken_helper.splits.repository import BuildWrite, SplitReviewRepository
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import Database, create_memory_database
from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.storage.selection import StorageStatus
from tests.splits.split_factories import build_input, categories, item, order

if TYPE_CHECKING:
    from contextlib import AbstractContextManager

    from sqlalchemy import Connection, Engine

    from quicken_helper.splits.model import BuildResult

_START = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
_LINE_ITEMS = build_tables_v1(MetaData())["split_line_items"]


class _SteppingClock:
    """A clock that returns a fixed time advanced by one minute per call."""

    def __init__(self) -> None:
        """Start at the fixed start time."""
        self.calls = 0

    def __call__(self) -> datetime:
        """Return the next time."""
        value = _START + timedelta(minutes=self.calls)
        self.calls += 1
        return value


class _UnavailableDatabase(Database):
    """A database whose every transaction reports a storage outage."""

    def __init__(self, engine: Engine, outage: StorageUnavailableError) -> None:
        """Wrap ``engine`` and remember the outage to raise."""
        super().__init__(engine)
        self._outage = outage

    def transaction(self) -> AbstractContextManager[Connection]:
        """Raise the storage outage instead of opening a transaction."""
        raise self._outage


def _database() -> Database:
    """Return a fresh in-memory database with every production migration."""
    return create_memory_database(build_registry(), clock=lambda: _START)


def _repository(
    database: Database | None = None,
) -> tuple[SplitReviewRepository, Database]:
    """Return a repository over a fresh database and the database."""
    target = database or _database()
    return SplitReviewRepository(target, clock=_SteppingClock()), target


def _two_category_result() -> BuildResult:
    """Return a reconciling two-category build of -42.10."""
    split_order = order(
        [item(0, "30.00"), item(1, "12.10")], subtotal="42.10", total="42.10"
    )
    item_categories = categories({"item-0": "Groceries", "item-1": "Household"})
    return build_splits(build_input("-42.10", split_order, item_categories))


def _flagged_result() -> BuildResult:
    """Return a build without splits flagged ``order_unreconciled``."""
    split_order = order([item(0, "30.00")], subtotal="30.00", total="31.00")
    return build_splits(
        build_input("-31.00", split_order, categories({"item-0": "Groceries"}))
    )


def _write(
    result: BuildResult,
    *,
    key: str = "txn-0001",
    fingerprint: str = "a" * 64,
    day: date | None = date(2026, 1, 15),
) -> BuildWrite:
    """Return a synthetic build write for ``key``."""
    return BuildWrite(
        transaction_key=key,
        retailer="example",
        order_id="order-0001",
        transaction_amount=Decimal("-42.10"),
        transaction_date=day,
        payee="Example Store",
        split_mode=SplitMode.PER_CATEGORY_TAG,
        input_fingerprint=fingerprint,
        result=result,
    )


def test_split_amounts_read_back_as_decimal() -> None:
    """Split and item amounts read back as ``Decimal`` equal to the written ones."""
    # Arrange
    repository, _ = _repository()
    result = _two_category_result()

    # Act
    repository.save_build(_write(result))
    record = repository.get("txn-0001")

    # Assert
    assert record is not None
    assert record.transaction_amount == Decimal("-42.10")
    assert [split.amount for split in record.splits] == [
        split.amount for split in result.splits
    ]
    assert [split.amount for split in record.splits] == [
        Decimal("-30.00"),
        Decimal("-12.10"),
    ]
    assert all(isinstance(split.amount, Decimal) for split in record.splits)
    allocation = record.splits[0].items[0]
    assert allocation.item_key == "item-0"
    assert allocation.amount == Decimal("-30.00")
    assert isinstance(allocation.amount, Decimal)
    assert record.splits[0].item_keys == ("item-0",)
    assert record.has_splits


def test_split_builds_store_transaction_date_and_payee() -> None:
    """The build row stores the transaction date and the payee."""
    # Arrange
    repository, _ = _repository()

    # Act
    repository.save_build(_write(_two_category_result()))
    record = repository.get("txn-0001")

    # Assert
    assert record is not None
    assert record.transaction_date == date(2026, 1, 15)
    assert record.payee == "Example Store"
    assert record.split_mode == "per_category_tag"
    assert record.review_state == "pending"
    assert record.flag_reasons == ()


def test_rebuild_replaces_splits_by_cascade() -> None:
    """A changed build replaces the splits and leaves no stale item allocation."""
    # Arrange
    repository, database = _repository()
    repository.save_build(_write(_two_category_result()))

    # Act
    written = repository.save_build(_write(_flagged_result(), fingerprint="b" * 64))
    record = repository.get("txn-0001")

    # Assert
    assert written is True
    assert record is not None
    assert record.splits == ()
    assert record.review_state == "flagged"
    assert record.flag_reasons == (FlagReason.ORDER_UNRECONCILED.value,)
    with database.transaction() as connection:
        remaining = connection.execute(
            select(func.count()).select_from(_LINE_ITEMS)
        ).scalar_one()
    assert remaining == 0


def test_unchanged_fingerprint_writes_nothing_and_keeps_approved() -> None:
    """An equal fingerprint writes nothing, so an approved build stays approved."""
    # Arrange
    repository, _ = _repository()
    repository.save_build(_write(_two_category_result()))
    repository.approve("txn-0001")
    before = repository.get("txn-0001")

    # Act
    written = repository.save_build(_write(_flagged_result()))
    after = repository.get("txn-0001")

    # Assert
    assert written is False
    assert after == before
    assert after is not None
    assert after.review_state == "approved"


def test_tag_override_persists_across_rebuilds() -> None:
    """A tag override survives a rebuild of its transaction and can be cleared."""
    # Arrange
    repository, _ = _repository()
    repository.save_build(_write(_two_category_result()))
    repository.set_tag_override("example", "order-0001", ["item-0", "item-1"], "Trip")

    # Act
    repository.save_build(_write(_flagged_result(), fingerprint="b" * 64))
    kept = repository.tag_overrides("example", "order-0001")
    repository.set_tag_override("example", "order-0001", ["item-1"], "")
    cleared = repository.tag_overrides("example", "order-0001")

    # Assert
    assert kept == {"item-0": "Trip", "item-1": "Trip"}
    assert cleared == {"item-0": "Trip"}
    assert repository.tag_overrides("example", "order-0002") == {}


def test_approve_unflagged_counts_only_pending() -> None:
    """Approve-all-unflagged approves pending builds only and returns the count."""
    # Arrange
    repository, _ = _repository()
    repository.save_build(_write(_two_category_result(), key="txn-0001"))
    repository.save_build(_write(_two_category_result(), key="txn-0002"))
    repository.save_build(_write(_flagged_result(), key="txn-0003"))
    repository.approve("txn-0002")

    # Act
    count = repository.approve_unflagged()
    states = {row.transaction_key: row.review_state for row in repository.list_rows()}

    # Assert
    assert count == 1
    assert states == {
        "txn-0001": "approved",
        "txn-0002": "approved",
        "txn-0003": "flagged",
    }


def test_approve_changes_pending_and_flagged_only() -> None:
    """Approve changes a pending or flagged row and reports no change otherwise."""
    # Arrange
    repository, _ = _repository()
    repository.save_build(_write(_flagged_result(), key="txn-0001"))

    # Act
    first = repository.approve("txn-0001")
    second = repository.approve("txn-0001")
    missing = repository.approve("txn-9999")
    record = repository.get("txn-0001")

    # Assert
    assert (first, second, missing) == (True, False, False)
    assert record is not None
    assert record.review_state == "approved"
    assert record.flag_reasons == (FlagReason.ORDER_UNRECONCILED.value,)


def test_list_order_flagged_pending_approved_with_tie_order() -> None:
    """Rows list flagged, pending, then approved; newest date first; ties by key."""
    # Arrange
    repository, _ = _repository()
    newer = date(2026, 2, 1)
    older = date(2026, 1, 1)
    repository.save_build(_write(_two_category_result(), key="txn-0005", day=older))
    repository.save_build(_write(_two_category_result(), key="txn-0004", day=newer))
    repository.save_build(_write(_two_category_result(), key="txn-0003", day=newer))
    repository.save_build(_write(_flagged_result(), key="txn-0002", day=older))
    repository.save_build(_write(_two_category_result(), key="txn-0001", day=newer))
    repository.approve("txn-0001")

    # Act
    keys = [row.transaction_key for row in repository.list_rows()]

    # Assert
    assert keys == ["txn-0002", "txn-0003", "txn-0004", "txn-0005", "txn-0001"]


def test_list_order_puts_undated_rows_after_dated_rows() -> None:
    """Within a state, undated rows come after every dated row."""
    # Arrange
    repository, _ = _repository()
    repository.save_build(_write(_two_category_result(), key="txn-0001", day=None))
    repository.save_build(
        _write(_two_category_result(), key="txn-0002", day=date(2020, 1, 1))
    )

    # Act
    rows = repository.list_rows()

    # Assert
    assert [row.transaction_key for row in rows] == ["txn-0002", "txn-0001"]
    assert rows[1].transaction_date is None


def test_timestamps_come_from_injected_clock() -> None:
    """``built_at`` and ``approved_at`` are the injected clock's UTC times."""
    # Arrange
    repository, _ = _repository()

    # Act
    repository.save_build(_write(_two_category_result()))
    repository.approve("txn-0001")
    record = repository.get("txn-0001")

    # Assert
    assert record is not None
    assert record.built_at == "2026-01-01T12:00:00+00:00"
    assert record.approved_at == "2026-01-01T12:01:00+00:00"


def test_get_returns_none_for_unknown_key() -> None:
    """Reading a transaction without a stored build returns ``None``."""
    # Arrange
    repository, _ = _repository()

    # Act / Assert
    assert repository.get("txn-9999") is None


def test_database_error_raised_as_review_storage_error() -> None:
    """A database failure of a ready store is raised as ``ReviewStorageError``."""
    # Arrange: a database without the splits tables fails every statement.
    repository, _ = _repository(create_memory_database())

    # Act / Assert
    with pytest.raises(ReviewStorageError) as caught:
        repository.list_rows()
    assert caught.value.__cause__ is not None


def test_storage_unavailable_error_propagates_unchanged() -> None:
    """A storage outage keeps its own error type and is not wrapped."""
    # Arrange
    outage = StorageUnavailableError(
        StorageStatus("sqlite", "unavailable", None, (), "available")
    )
    repository = SplitReviewRepository(
        _UnavailableDatabase(_database().engine, outage), clock=_SteppingClock()
    )

    # Act / Assert
    with pytest.raises(StorageUnavailableError) as caught:
        repository.get("txn-0001")
    assert caught.value is outage
