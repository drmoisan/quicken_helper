"""Tests for ``quicken_helper.splits.migrations`` (SB26 tables).

Every test applies the production registry to a fresh in-memory SQLite
database, so the splits migration runs exactly as it does in production.
Every row is synthetic (transaction key ``txn-0001``, retailer ``example``).
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import Connection, MetaData, inspect, select
from sqlalchemy.exc import IntegrityError

from quicken_helper.splits.migrations import (
    REVIEW_STATES,
    SPLITS_PACKAGE,
    TABLE_NAMES,
    build_tables_v1,
)
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import Database, create_memory_database
from quicken_helper.storage.migrations import CORE_PACKAGE, SchemaVersion
from quicken_helper.storage.types import ExactDecimal

_TABLES = build_tables_v1(MetaData())
_BUILDS, _LINES, _LINE_ITEMS, _TAGS = (_TABLES[name] for name in TABLE_NAMES)


def _database() -> Database:
    """Return a fresh in-memory database with every production migration."""
    return create_memory_database(
        build_registry(), clock=lambda: datetime(2026, 1, 1, tzinfo=UTC)
    )


def _build_row(review_state: str = "pending") -> dict[str, object]:
    """Return a synthetic ``split_builds`` row in the given review state."""
    return {
        "transaction_key": "txn-0001",
        "retailer": "example",
        "order_id": "order-0001",
        "transaction_amount": Decimal("-42.10"),
        "transaction_date": None,
        "payee": "Example Store",
        "split_mode": "per_category_tag",
        "input_fingerprint": "0" * 64,
        "review_state": review_state,
        "flag_reasons": "[]",
        "built_at": "2026-01-01T00:00:00+00:00",
        "approved_at": None,
    }


def _insert_line(connection: Connection) -> None:
    """Insert one synthetic split line without a tag, plus its item row."""
    connection.execute(
        _LINES.insert().values(
            transaction_key="txn-0001",
            position=0,
            category="Groceries",
            memo="Example Widget",
            amount=Decimal("-42.10"),
        )
    )
    connection.execute(
        _LINE_ITEMS.insert().values(
            transaction_key="txn-0001",
            position=0,
            item_key="example:order-0001:item:0",
            allocated_amount=Decimal("-42.10"),
        )
    )


def test_migration_creates_tables() -> None:
    """The four tables exist with their columns, keys, and nullable columns."""
    # Arrange
    database = _database()

    # Act
    with database.transaction() as connection:
        inspector = inspect(connection)
        columns = {
            name: {
                column["name"]: column["nullable"]
                for column in inspector.get_columns(name)
            }
            for name in TABLE_NAMES
        }
        keys = {
            name: inspector.get_pk_constraint(name)["constrained_columns"]
            for name in TABLE_NAMES
        }

    # Assert
    assert set(columns["split_builds"]) == {
        "transaction_key",
        "retailer",
        "order_id",
        "transaction_amount",
        "transaction_date",
        "payee",
        "split_mode",
        "input_fingerprint",
        "review_state",
        "flag_reasons",
        "built_at",
        "approved_at",
    }
    assert columns["split_builds"]["transaction_date"] is True
    assert columns["split_builds"]["approved_at"] is True
    assert columns["split_builds"]["payee"] is False
    assert set(columns["split_lines"]) == {
        "transaction_key",
        "position",
        "category",
        "tag",
        "memo",
        "amount",
    }
    assert set(columns["split_line_items"]) == {
        "transaction_key",
        "position",
        "item_key",
        "allocated_amount",
    }
    assert set(columns["split_item_tags"]) == {
        "retailer",
        "order_id",
        "item_key",
        "tag",
        "updated_at",
    }
    assert keys == {
        "split_builds": ["transaction_key"],
        "split_lines": ["transaction_key", "position"],
        "split_line_items": ["transaction_key", "position", "item_key"],
        "split_item_tags": ["retailer", "order_id", "item_key"],
    }


def test_splits_migration_is_in_build_registry() -> None:
    """The production registry holds splits version 1 after the core package."""
    # Arrange / Act
    registry = build_registry()

    # Assert
    assert SchemaVersion(SPLITS_PACKAGE, 1) in registry.versions()
    packages = [migration.package for migration in registry.ordered()]
    assert packages.index(CORE_PACKAGE) < packages.index(SPLITS_PACKAGE)


def test_money_columns_use_exact_decimal() -> None:
    """Every money column uses ``ExactDecimal(18, 2)`` and reads back ``Decimal``."""
    # Arrange
    database = _database()
    money_columns = (
        _BUILDS.c.transaction_amount,
        _LINES.c.amount,
        _LINE_ITEMS.c.allocated_amount,
    )

    # Act
    with database.transaction() as connection:
        connection.execute(_BUILDS.insert().values(**_build_row()))
        _insert_line(connection)
        amount = connection.execute(select(_LINES.c.amount)).scalar_one()

    # Assert
    # Each money column carries the shared money type with two places.
    for column in money_columns:
        assert isinstance(column.type, ExactDecimal)
        assert (column.type.precision, column.type.scale) == (18, 2)
    assert amount == Decimal("-42.10")
    assert isinstance(amount, Decimal)


@pytest.mark.parametrize("state", REVIEW_STATES)
def test_review_state_check_accepts_each_state(state: str) -> None:
    """The CHECK constraint accepts ``pending``, ``flagged``, and ``approved``."""
    # Arrange
    database = _database()

    # Act
    with database.transaction() as connection:
        connection.execute(_BUILDS.insert().values(**_build_row(state)))
        stored = connection.execute(select(_BUILDS.c.review_state)).scalar_one()

    # Assert
    assert stored == state


def test_review_state_check_rejects_unknown_state() -> None:
    """A row with review state ``other`` violates the CHECK constraint."""
    # Arrange
    database = _database()

    # Act / Assert
    with pytest.raises(IntegrityError), database.transaction() as connection:
        connection.execute(_BUILDS.insert().values(**_build_row("other")))


def test_split_line_tag_defaults_to_empty_string() -> None:
    """A split line inserted without a tag reads back the empty string."""
    # Arrange
    database = _database()

    # Act
    with database.transaction() as connection:
        connection.execute(_BUILDS.insert().values(**_build_row()))
        _insert_line(connection)
        tag = connection.execute(select(_LINES.c.tag)).scalar_one()

    # Assert
    assert tag == ""


def test_deleting_split_build_cascades_to_split_lines() -> None:
    """Deleting a build deletes its split lines and their item allocations."""
    # Arrange
    database = _database()
    with database.transaction() as connection:
        connection.execute(_BUILDS.insert().values(**_build_row()))
        _insert_line(connection)

    # Act
    with database.transaction() as connection:
        connection.execute(
            _BUILDS.delete().where(_BUILDS.c.transaction_key == "txn-0001")
        )
        lines = connection.execute(
            select(_LINES).where(_LINES.c.transaction_key == "txn-0001")
        ).all()
        items = connection.execute(select(_LINE_ITEMS)).all()

    # Assert
    assert lines == []
    assert items == []
