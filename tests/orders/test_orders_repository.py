"""Tests of ``quicken_helper.orders.repository.OrderRepository``."""

from __future__ import annotations

import dataclasses
import hashlib
import json
from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from fake_clock import FakeClock
from sqlalchemy import event, select
from strategies import make_order, matching_order, source_txn

from quicken_helper.orders import schema
from quicken_helper.orders.match_repository import MatchRepository
from quicken_helper.orders.matching.assign import MatchPair, MatchResult, ReviewItem
from quicken_helper.orders.matching.targets import TargetRef
from quicken_helper.orders.model import Order, OrderCharge, OrderItem
from quicken_helper.orders.repository import (
    OrderRepository,
    UpsertOutcome,
    content_hash,
)
from quicken_helper.storage.database import Database


@pytest.fixture
def repository(database: Database, clock: FakeClock) -> OrderRepository:
    """Return a repository over the test database and clock."""
    return OrderRepository(database, clock=clock)


@pytest.fixture
def matches(database: Database) -> MatchRepository:
    """Return a match repository over the test database."""
    return MatchRepository(database)


@pytest.fixture
def write_log(database: Database) -> Iterator[list[str]]:
    """Record every INSERT, UPDATE, or DELETE statement sent to the database."""
    statements: list[str] = []

    def record(
        conn: Any, cursor: Any, statement: str, *args: Any, **kwargs: Any
    ) -> None:
        """Keep the statement when it writes."""
        if statement.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE")):
            statements.append(statement)

    event.listen(database.engine, "before_cursor_execute", record)
    yield statements
    event.remove(database.engine, "before_cursor_execute", record)


def _imported_at(database: Database) -> object:
    """Return the ``imported_at`` value of the only stored order."""
    with database.transaction() as connection:
        return connection.execute(select(schema.orders.c.imported_at)).scalar_one()


def test_upsert_inserts_new_order(repository: OrderRepository) -> None:
    """A new order is inserted and reads back equal."""
    # Arrange
    order = make_order()

    # Act
    outcome = repository.upsert(order)

    # Assert
    assert outcome is UpsertOutcome.INSERTED
    assert repository.get_order(order.retailer, order.order_id) == order


def test_upsert_identical_content_is_unchanged_without_write(
    repository: OrderRepository,
    database: Database,
    clock: FakeClock,
    write_log: list[str],
) -> None:
    """Identical content executes no write and keeps ``imported_at``."""
    # Arrange
    repository.upsert(make_order())
    before = _imported_at(database)
    write_log.clear()
    clock.advance(3600)

    # Act
    outcome = repository.upsert(make_order())

    # Assert
    assert outcome is UpsertOutcome.UNCHANGED
    assert write_log == []
    assert _imported_at(database) == before


def test_upsert_changed_content_replaces_children(repository: OrderRepository) -> None:
    """Changed content replaces the child rows and updates the order."""
    # Arrange
    repository.upsert(make_order())
    changed = make_order(
        items=(make_order().items[1],),
        refunds=(),
        subtotal=Decimal("30.00"),
        discounts=Decimal("0"),
        total=Decimal("40.00"),
        charges_complete=False,
    )

    # Act
    outcome = repository.upsert(changed)

    # Assert
    assert outcome is UpsertOutcome.UPDATED
    stored = repository.get_order(changed.retailer, changed.order_id)
    assert stored is not None
    assert len(stored.items) == 1
    assert stored.total == Decimal("40.00")


def test_money_round_trips_as_decimal(repository: OrderRepository) -> None:
    """Fractional quantities and amounts read back as equal Decimal values."""
    # Arrange
    item = OrderItem(
        description="Synthetic produce",
        quantity=Decimal("1.5"),
        unit_price=Decimal("8.20"),
        line_total=Decimal("12.30"),
        item_tax=Decimal("0"),
    )
    order = make_order(
        items=(item,),
        refunds=(),
        subtotal=Decimal("12.30"),
        tax=Decimal("0"),
        shipping=Decimal("0"),
        fees=Decimal("0"),
        discounts=Decimal("0"),
        total=Decimal("12.30"),
        charges=(OrderCharge(amount=Decimal("12.30"), charge_date=None),),
    )

    # Act
    repository.upsert(order)
    stored = repository.get_order(order.retailer, order.order_id)

    # Assert
    assert stored is not None
    values = [stored.items[0].quantity, stored.items[0].line_total, stored.tax]
    assert all(isinstance(value, Decimal) for value in values)
    assert values == [Decimal("1.5"), Decimal("12.30"), Decimal("0")]


def test_content_hash_is_canonical() -> None:
    """The hash is the SHA-256 of the sorted-key canonical JSON of the order."""
    # Arrange
    order = make_order()
    expected_payload = {
        "retailer": "example-retailer",
        "order_id": "SYN-ORDER-0001",
        "order_date": "2025-03-04",
        "items": [
            {
                "description": "Synthetic widget",
                "quantity": "2",
                "unit_price": "10.00",
                "line_total": "20.00",
                "item_tax": "1.00",
                "returned": True,
            },
            {
                "description": "Synthetic gadget",
                "quantity": "1",
                "unit_price": "30.00",
                "line_total": "30.00",
                "item_tax": "2.00",
                "returned": False,
            },
        ],
        "charges": [
            {"amount": "30.00", "charge_date": "2025-03-04"},
            {"amount": "20.00", "charge_date": None},
        ],
        "refunds": [
            {"item_position": 0, "amount": "5.00", "refund_date": "2025-03-10"}
        ],
        "subtotal": "50.00",
        "tax": "4.00",
        "shipping": "5.00",
        "fees": "1.00",
        "discounts": "10.00",
        "total": "50.00",
        "charges_complete": True,
        "unverified_checks": [],
    }
    expected = hashlib.sha256(
        json.dumps(expected_payload, sort_keys=True).encode("utf-8")
    ).hexdigest()

    # Act / Assert
    assert content_hash(order) == expected


HASH_CHANGES: dict[str, dict[str, Any]] = {
    "retailer": {"retailer": "other-retailer"},
    "order_id": {"order_id": "SYN-ORDER-0002"},
    "order_date": {"order_date": date(2025, 3, 5)},
    "items": {"items": tuple(reversed(make_order().items)), "refunds": ()},
    "charges": {"charges": tuple(reversed(make_order().charges))},
    "refunds": {"refunds": ()},
    "subtotal": {"subtotal": None},
    "tax": {"tax": None},
    "shipping": {"shipping": None},
    "fees": {"fees": None},
    "discounts": {"discounts": None},
    "total": {"total": None},
    "charges_complete": {"charges_complete": False},
    "item_description": {
        "items": (
            dataclasses.replace(make_order().items[0], description="Other widget"),
            make_order().items[1],
        )
    },
    "charge_date": {
        "charges": (
            OrderCharge(amount=Decimal("30.00"), charge_date=None),
            make_order().charges[1],
        )
    },
    "refund_date": {
        "refunds": (dataclasses.replace(make_order().refunds[0], refund_date=None),)
    },
}


@pytest.mark.parametrize("field", list(HASH_CHANGES))
def test_content_hash_differs_when_any_field_changes(field: str) -> None:
    """Changing any order field or any child field changes the hash."""
    # Act
    changed = make_order(**HASH_CHANGES[field])

    # Assert
    assert content_hash(changed) != content_hash(make_order())


def test_get_order_round_trips_every_field(repository: OrderRepository) -> None:
    """A stored order reads back with every field, including the computed ones."""
    # Arrange
    order = make_order(charges_complete=False, total=None, subtotal=None)

    # Act
    repository.upsert(order)
    stored = repository.get_order(order.retailer, order.order_id)

    # Assert
    assert stored == order
    assert stored is not None
    assert stored.unverified_checks == order.unverified_checks
    assert stored.charges_complete is False


def test_list_orders_sorted(repository: OrderRepository) -> None:
    """Orders list by order date, retailer, then order id."""
    # Arrange
    late = matching_order("SYN-ORDER-0009", order_date=date(2025, 3, 9))
    first = matching_order("SYN-ORDER-0002", retailer="a-retailer")
    second = matching_order("SYN-ORDER-0001")
    third = matching_order("SYN-ORDER-0003")
    # Upsert in reverse of the expected order.
    for order in (late, third, second, first):
        repository.upsert(order)

    # Act
    listed = repository.list_orders()

    # Assert
    assert [(o.retailer, o.order_id) for o in listed] == [
        ("a-retailer", "SYN-ORDER-0002"),
        ("example-retailer", "SYN-ORDER-0001"),
        ("example-retailer", "SYN-ORDER-0003"),
        ("example-retailer", "SYN-ORDER-0009"),
    ]


def test_get_order_unknown_returns_none(repository: OrderRepository) -> None:
    """An unknown order reads as ``None``."""
    # Act / Assert
    assert repository.get_order("example-retailer", "SYN-ORDER-0404") is None


def _charge_ref(position: int) -> TargetRef:
    """Return the charge target of the synthetic order at ``position``."""
    return TargetRef("example-retailer", "SYN-ORDER-0001", "charge", position)


def _two_charge_order(*charges: str) -> Order:
    """Return the synthetic order with the given charges."""
    return matching_order(charges=charges or ("30.00", "20.00"))


def test_update_deletes_auto_matches_and_reviews(
    repository: OrderRepository, matches: MatchRepository
) -> None:
    """An updated order loses its ``auto`` matches and its reviews."""
    # Arrange
    repository.upsert(_two_charge_order())
    txn = source_txn("-30.00")
    result = MatchResult(
        pairs=(MatchPair(_charge_ref(0), txn.key),),
        reviews=(ReviewItem(_charge_ref(1), "no_candidate", ()),),
        excluded_before_start_count=0,
    )
    matches.replace_auto_results(result, transactions={txn.key: txn})

    # Act
    repository.upsert(_two_charge_order("30.00", "20.00", "1.00"))

    # Assert
    assert matches.list_matches() == ()
    assert matches.list_reviews() == ()


def test_update_keeps_manual_match_with_unchanged_target(
    repository: OrderRepository, matches: MatchRepository
) -> None:
    """A ``manual`` match of an unchanged target survives the update."""
    # Arrange
    repository.upsert(_two_charge_order())
    matches.pin(_charge_ref(0), source_txn("-30.00"))

    # Act
    repository.upsert(_two_charge_order("30.00", "20.00", "1.00"))

    # Assert
    assert [(m.target, m.status) for m in matches.list_matches()] == [
        (_charge_ref(0), "manual")
    ]


def test_update_drops_manual_match_of_removed_target(
    repository: OrderRepository, matches: MatchRepository
) -> None:
    """A ``manual`` match of a removed target is dropped."""
    # Arrange
    repository.upsert(_two_charge_order())
    matches.pin(_charge_ref(1), source_txn("-20.00"))

    # Act
    repository.upsert(_two_charge_order("30.00"))

    # Assert
    assert matches.list_matches() == ()


def test_update_drops_manual_match_of_changed_amount(
    repository: OrderRepository, matches: MatchRepository
) -> None:
    """A ``manual`` match whose target amount changed is dropped."""
    # Arrange
    repository.upsert(_two_charge_order())
    matches.pin(_charge_ref(0), source_txn("-30.00"))

    # Act
    repository.upsert(_two_charge_order("35.00", "20.00"))

    # Assert
    assert matches.list_matches() == ()


def test_update_drops_rejections_of_removed_target(
    repository: OrderRepository, matches: MatchRepository
) -> None:
    """Rejections of a removed target are dropped; others are kept."""
    # Arrange
    repository.upsert(_two_charge_order())
    kept = source_txn("-30.00")
    dropped = source_txn("-20.00")
    matches.pin(_charge_ref(0), kept)
    matches.unpin(_charge_ref(0))
    matches.pin(_charge_ref(1), dropped)
    matches.unpin(_charge_ref(1))

    # Act
    repository.upsert(_two_charge_order("30.00"))

    # Assert
    assert [(r.target, r.transaction_key) for r in matches.list_rejections()] == [
        (_charge_ref(0), kept.key)
    ]
