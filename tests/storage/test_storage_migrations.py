"""Tests for ``quicken_helper.storage.migrations`` (in-memory SQLite only)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy import Connection, inspect, text

from quicken_helper.storage.database import Database, create_memory_database
from quicken_helper.storage.errors import (
    DuplicateMigrationError,
    MigrationGapError,
    MigrationOrderError,
    SchemaAheadError,
)
from quicken_helper.storage.migrations import (
    CORE_PACKAGE,
    Migration,
    MigrationRegistry,
    MigrationRunner,
    SchemaVersion,
)

FIXED_TIME = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
ORDERS = "quicken_helper.orders"
ALPHA = "quicken_helper.alpha"
BETA = "quicken_helper.beta"


def _clock() -> datetime:
    """Return a fixed synthetic instant."""
    return FIXED_TIME


def _migration(package: str, version: int, table: str) -> Migration:
    """Return a migration of ``package`` that creates ``table``."""

    def upgrade(connection: Connection) -> None:
        """Create the table with explicit DDL."""
        connection.execute(text(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY)"))

    return Migration(package, version, f"create {table}", upgrade)


def _tables(database: Database) -> set[str]:
    """Return the table names of the database."""
    with database.transaction() as connection:
        return set(inspect(connection).get_table_names())


def test_register_duplicate_raises() -> None:
    """A repeated ``(package, version)`` raises ``DuplicateMigrationError``."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(ORDERS)
    registry.register(_migration(ORDERS, 1, "orders_a"))

    # Act / Assert
    with pytest.raises(DuplicateMigrationError, match="orders v1"):
        registry.register(_migration(ORDERS, 1, "orders_b"))


def test_register_unregistered_package_raises() -> None:
    """A migration of an unregistered package raises ``MigrationOrderError``."""
    # Arrange
    registry = MigrationRegistry()

    # Act / Assert
    with pytest.raises(MigrationOrderError, match="unregistered package"):
        registry.register(_migration(ORDERS, 1, "orders_a"))


def test_register_package_twice_raises() -> None:
    """Registering a package twice raises ``MigrationOrderError``."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(ORDERS)

    # Act / Assert
    with pytest.raises(MigrationOrderError, match="registered twice"):
        registry.register_package(ORDERS)


@pytest.mark.parametrize(
    ("package", "version"),
    [
        ("orders", 1),
        ("quicken_helper", 1),
        ("quicken_helper.Orders", 1),
        ("other_app.orders", 1),
        (ORDERS, 0),
        (ORDERS, -1),
        (ORDERS, True),
    ],
)
def test_invalid_package_name_or_version_raises(package: str, version: int) -> None:
    """An invalid package name or version raises ``MigrationOrderError``."""
    # Arrange / Act / Assert
    with pytest.raises(MigrationOrderError, match="Invalid migration"):
        Migration(package, version, "synthetic", lambda connection: None)
    if package != ORDERS:
        with pytest.raises(MigrationOrderError):
            MigrationRegistry().register_package(package)


def test_ordered_detects_gap() -> None:
    """Versions 1 and 3 without 2 raise ``MigrationGapError``."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(ORDERS)
    registry.register(_migration(ORDERS, 1, "orders_a"))
    registry.register(_migration(ORDERS, 3, "orders_c"))

    # Act / Assert
    with pytest.raises(MigrationGapError, match="not contiguous"):
        registry.ordered()


def test_ordered_detects_unknown_dependency() -> None:
    """A dependency on an unregistered package raises ``MigrationOrderError``."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(ORDERS, depends_on=(ALPHA,))

    # Act / Assert
    with pytest.raises(MigrationOrderError, match="unknown package"):
        registry.ordered()


def test_ordered_detects_cycle() -> None:
    """Mutually dependent packages raise ``MigrationOrderError``."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(ALPHA, depends_on=(BETA,))
    registry.register_package(BETA, depends_on=(ALPHA,))

    # Act / Assert
    with pytest.raises(MigrationOrderError, match="Cyclic"):
        registry.ordered()


def test_apply_orders_core_then_dependencies_then_name_then_version() -> None:
    """Core first, then dependency order, ties by name, then by version."""
    # Arrange
    registry = MigrationRegistry()
    # Registration order is deliberately scrambled.
    registry.register_package(ORDERS, depends_on=(BETA,))
    registry.register_package(BETA)
    registry.register_package(ALPHA)
    registry.register_package(CORE_PACKAGE)
    registry.register(_migration(ORDERS, 2, "orders_b"))
    registry.register(_migration(ORDERS, 1, "orders_a"))
    registry.register(_migration(BETA, 1, "beta_a"))
    registry.register(_migration(ALPHA, 1, "alpha_a"))
    registry.register(_migration(CORE_PACKAGE, 1, "storage_a"))
    database = create_memory_database()

    # Act
    applied = MigrationRunner(clock=_clock).apply(database, registry)

    # Assert
    assert [(m.package, m.version) for m in applied] == [
        (CORE_PACKAGE, 1),
        (ALPHA, 1),
        (BETA, 1),
        (ORDERS, 1),
        (ORDERS, 2),
    ]


def test_apply_records_rows_with_injected_clock() -> None:
    """Each applied migration has one row with the clock's UTC ISO value."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(ORDERS)
    registry.register(_migration(ORDERS, 1, "orders_a"))
    registry.register(_migration(ORDERS, 2, "orders_b"))
    database = create_memory_database()
    eastern = timezone(timedelta(hours=-5))

    # Act
    MigrationRunner(clock=lambda: datetime(2026, 1, 1, 22, 0, tzinfo=eastern)).apply(
        database, registry
    )
    with database.transaction() as connection:
        rows = connection.execute(
            text(
                "SELECT package, version, description, applied_at FROM schema_migrations"
            )
        ).all()

    # Assert
    assert sorted(tuple(row) for row in rows) == [
        (ORDERS, 1, "create orders_a", "2026-01-02T03:00:00+00:00"),
        (ORDERS, 2, "create orders_b", "2026-01-02T03:00:00+00:00"),
    ]


def test_second_apply_is_noop() -> None:
    """A second run against an up-to-date database applies nothing."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(ORDERS)
    registry.register(_migration(ORDERS, 1, "orders_a"))
    database = create_memory_database()
    runner = MigrationRunner(clock=lambda: datetime(2026, 1, 1))
    runner.apply(database, registry)

    # Act
    second = runner.apply(database, registry)

    # Assert
    assert second == ()
    assert runner.applied(database) == (SchemaVersion(ORDERS, 1),)


def test_apply_logs_each_applied_migration_at_info(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """One INFO record per applied migration names its package and version."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(ORDERS)
    registry.register(_migration(ORDERS, 1, "orders_a"))
    registry.register(_migration(ORDERS, 2, "orders_b"))
    database = create_memory_database()
    runner = MigrationRunner(clock=_clock)
    caplog.set_level(logging.INFO, logger="quicken_helper.storage.migrations")

    # Act
    runner.apply(database, registry)
    first_count = len(caplog.records)
    runner.apply(database, registry)

    # Assert
    messages = [record.getMessage() for record in caplog.records]
    assert first_count == 2
    assert len(messages) == 2
    assert f"{ORDERS} v1" in messages[0]
    assert f"{ORDERS} v2" in messages[1]
    assert all(r.levelno == logging.INFO for r in caplog.records)


def test_failing_migration_rolls_back_and_stops() -> None:
    """A failing migration leaves no table and no row; later migrations do not run."""

    # Arrange
    def failing(connection: Connection) -> None:
        """Create a table, then fail."""
        connection.execute(text("CREATE TABLE orders_partial (id INTEGER)"))
        raise RuntimeError("synthetic migration failure")

    registry = MigrationRegistry()
    registry.register_package(ORDERS)
    registry.register(_migration(ORDERS, 1, "orders_a"))
    registry.register(Migration(ORDERS, 2, "fails", failing))
    registry.register(_migration(ORDERS, 3, "orders_c"))
    database = create_memory_database()
    runner = MigrationRunner(clock=_clock)

    # Act
    with pytest.raises(RuntimeError, match="synthetic migration failure"):
        runner.apply(database, registry)

    # Assert
    tables = _tables(database)
    assert "orders_a" in tables
    assert "orders_partial" not in tables
    assert "orders_c" not in tables
    assert runner.applied(database) == (SchemaVersion(ORDERS, 1),)


def test_schema_ahead_raises_and_applies_nothing() -> None:
    """A version row absent from the registry raises and applies nothing."""
    # Arrange
    newer = MigrationRegistry()
    newer.register_package(ORDERS)
    newer.register(_migration(ORDERS, 1, "orders_a"))
    newer.register(_migration(ORDERS, 2, "orders_b"))
    database = create_memory_database(newer, clock=_clock)
    older = MigrationRegistry()
    older.register_package(ORDERS)
    older.register(_migration(ORDERS, 1, "orders_a"))
    older.register_package(ALPHA)
    older.register(_migration(ALPHA, 1, "alpha_a"))

    # Act
    with pytest.raises(SchemaAheadError) as caught:
        MigrationRunner(clock=_clock).apply(database, older)

    # Assert
    assert caught.value.unknown == (SchemaVersion(ORDERS, 2),)
    assert "quicken_helper.orders v2" in str(caught.value)
    assert "alpha_a" not in _tables(database)


def test_applied_lists_versions() -> None:
    """``applied`` is empty before any run and lists versions after it."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(ORDERS)
    registry.register(_migration(ORDERS, 1, "orders_a"))
    database = create_memory_database()
    runner = MigrationRunner(clock=_clock)
    before = runner.applied(database)

    # Act
    runner.apply(database, registry)

    # Assert
    assert before == ()
    assert runner.applied(database) == (SchemaVersion(ORDERS, 1),)
