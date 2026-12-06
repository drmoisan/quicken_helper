"""Tests of the retailer sync history table and repository (spec ``## Data & State``)."""

from __future__ import annotations

import ast
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, inspect, select

from quicken_helper.orders.adapters import sync_history_migrations
from quicken_helper.orders.adapters.not_imported import NotImportedOrder, StatedAmounts
from quicken_helper.orders.adapters.sync_history import (
    NOT_IMPORTED_CAP,
    SyncCounts,
    SyncHistoryEntry,
    SyncHistoryRepository,
    retailer_sync_history,
)
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import Database, create_memory_database

FIXED_TIME = datetime(2026, 1, 20, 8, 0, tzinfo=UTC)
CAPTURED_AT = "2026-01-20T07:59:00Z"
SHAPE = ({"path": "$", "type": "object"}, {"path": "$.orders", "type": "string"})
COUNTS = SyncCounts(
    orders_parsed=3,
    orders_created=1,
    orders_updated=0,
    orders_unchanged=0,
    orders_before_start_date=1,
    orders_not_imported=1,
)


def entry(order_identifier: str = "SYN-ORDER-0002") -> NotImportedOrder:
    """Return a synthetic not-imported entry."""
    return NotImportedOrder(
        order_identifier=order_identifier,
        reason="items_subtotal",
        flags=(),
        stated=StatedAmounts(subtotal=Decimal("9.00"), total=Decimal("9.50")),
    )


@pytest.fixture
def database() -> Iterator[Database]:
    """Yield an in-memory database migrated by the production registry."""
    database = create_memory_database(build_registry(), clock=lambda: FIXED_TIME)
    yield database
    database.dispose()


@pytest.fixture
def repository(database: Database) -> SyncHistoryRepository:
    """Return a repository over the in-memory database with a fixed clock."""
    return SyncHistoryRepository(database, clock=lambda: FIXED_TIME)


def test_migration_creates_empty_table(database: Database) -> None:
    """The version 1 migration creates the empty table with every column."""
    # Arrange / Act
    with database.transaction() as connection:
        columns = {
            column["name"]
            for column in inspect(connection).get_columns("retailer_sync_history")
        }
        count = connection.execute(
            select(func.count()).select_from(retailer_sync_history)
        ).scalar_one()

    # Assert
    assert columns == {column.name for column in retailer_sync_history.columns}
    assert "last_not_imported" in columns
    assert "last_error_shape" in columns
    assert count == 0


def test_success_writes_timestamp_counts_report_and_clears_error(
    repository: SyncHistoryRepository,
) -> None:
    """A success writes time, counts, and entries, and clears the last error."""
    # Arrange
    repository.record_failure("target", -32004, "unknown_shape", "order_history", SHAPE)

    # Act
    repository.record_success("target", CAPTURED_AT, COUNTS, [entry()])
    target = repository.read_all()[0]

    # Assert
    assert target.last_success_at == CAPTURED_AT
    assert target.counts == COUNTS
    assert target.not_imported == (entry().to_json(),)
    assert (
        target.last_error_code,
        target.last_error_reason,
        target.last_error_rule,
        target.last_error_shape,
    ) == (None, None, None, None)


def test_not_imported_report_is_truncated_at_cap(
    repository: SyncHistoryRepository,
) -> None:
    """At most 200 entries are stored; the count keeps every entry."""
    # Arrange
    entries = [entry(f"SYN-ORDER-{index:04d}") for index in range(NOT_IMPORTED_CAP + 5)]
    counts = SyncCounts(
        orders_parsed=len(entries),
        orders_created=0,
        orders_updated=0,
        orders_unchanged=0,
        orders_before_start_date=0,
        orders_not_imported=len(entries),
    )

    # Act
    repository.record_success("walmart", CAPTURED_AT, counts, entries)
    walmart = repository.read_all()[1]

    # Assert
    assert len(walmart.not_imported) == NOT_IMPORTED_CAP
    assert walmart.not_imported[-1]["order_identifier"] == "SYN-ORDER-0199"
    assert walmart.counts is not None
    assert walmart.counts.orders_not_imported == NOT_IMPORTED_CAP + 5


def test_failure_writes_error_and_keeps_last_success(
    repository: SyncHistoryRepository,
) -> None:
    """A failure writes the error columns and keeps the last success."""
    # Arrange
    repository.record_success("target", CAPTURED_AT, COUNTS, [entry()])

    # Act
    repository.record_failure("target", -32004, "unknown_shape", "order_history", SHAPE)
    target = repository.read_all()[0]

    # Assert
    assert target.last_success_at == CAPTURED_AT
    assert target.counts == COUNTS
    assert target.not_imported == (entry().to_json(),)
    assert target.last_error_code == -32004
    assert target.last_error_reason == "unknown_shape"
    assert target.last_error_rule == "order_history"
    assert target.last_error_shape == SHAPE


def test_failure_without_prior_row_has_no_success(
    repository: SyncHistoryRepository,
) -> None:
    """A first failure stores the error and leaves the success fields null."""
    # Arrange / Act
    repository.record_failure("walmart", -32004, "unknown_rule", None, [])
    walmart = repository.read_all()[1]

    # Assert
    assert (walmart.last_success_at, walmart.counts, walmart.not_imported) == (
        None,
        None,
        (),
    )
    assert (walmart.last_error_reason, walmart.last_error_rule) == (
        "unknown_rule",
        None,
    )
    assert walmart.last_error_shape == ()


def test_rows_are_per_retailer(repository: SyncHistoryRepository) -> None:
    """Writing one retailer's row leaves the other retailer's entry empty."""
    # Arrange / Act
    repository.record_success("walmart", CAPTURED_AT, COUNTS, [])
    target, walmart = repository.read_all()

    # Assert
    assert target == SyncHistoryEntry(retailer="target")
    assert walmart.last_success_at == CAPTURED_AT
    assert walmart.not_imported == ()


def test_read_all_returns_one_entry_per_retailer_with_nulls_when_empty(
    repository: SyncHistoryRepository,
) -> None:
    """With no rows, ``read_all`` returns one all-null entry per retailer."""
    # Arrange / Act
    entries = repository.read_all()

    # Assert
    assert [item.retailer for item in entries] == ["target", "walmart"]
    assert all(
        (
            item.last_success_at,
            item.counts,
            item.last_error_code,
            item.last_error_reason,
            item.last_error_rule,
            item.last_error_shape,
        )
        == (None, None, None, None, None, None)
        and item.not_imported == ()
        for item in entries
    )


def test_counts_json_uses_protocol_names() -> None:
    """The counts serialize under their protocol names."""
    # Arrange / Act
    payload = COUNTS.to_json()

    # Assert
    assert payload == {
        "orders_parsed": 3,
        "orders_created": 1,
        "orders_updated": 0,
        "orders_unchanged": 0,
        "orders_before_start_date": 1,
        "orders_not_imported": 1,
    }


def test_sync_history_migrations_import_only_storage_primitives() -> None:
    """The migration module imports no package module but storage primitives."""
    # Arrange
    source = Path(sync_history_migrations.__file__).read_text(encoding="utf-8")
    allowed = {"quicken_helper.storage.migrations", "quicken_helper.storage.types"}

    # Act
    imported = {
        node.module
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ImportFrom) and node.module is not None
    } | {
        alias.name
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Import)
        for alias in node.names
    }

    # Assert
    package_imports = {name for name in imported if name.startswith("quicken_helper")}
    assert package_imports
    assert package_imports <= allowed
