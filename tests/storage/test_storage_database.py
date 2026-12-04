"""Tests for ``quicken_helper.storage.database`` (in-memory SQLite only)."""

from __future__ import annotations

import threading
from datetime import UTC, datetime

import pytest
import sqlalchemy
from sqlalchemy import Connection, Engine, inspect, text

from quicken_helper.storage.database import Database, create_memory_database
from quicken_helper.storage.engines import create_memory_engine
from quicken_helper.storage.errors import StorageError
from quicken_helper.storage.migrations import Migration, MigrationRegistry


def _database_with_table() -> Database:
    """Return an in-memory database with an empty ``item`` table."""
    database = Database(create_memory_engine())
    with database.transaction() as connection:
        connection.execute(text("CREATE TABLE item (id INTEGER PRIMARY KEY)"))
    return database


def _count(database: Database) -> int:
    """Return the number of ``item`` rows."""
    with database.transaction() as connection:
        return int(connection.execute(text("SELECT count(*) FROM item")).scalar_one())


def test_transaction_commits_on_success() -> None:
    """A transaction block that succeeds is committed."""
    # Arrange
    database = _database_with_table()

    # Act
    with database.transaction() as connection:
        connection.execute(text("INSERT INTO item (id) VALUES (1)"))

    # Assert
    assert _count(database) == 1


def test_transaction_rolls_back_on_exception() -> None:
    """A transaction block that raises is rolled back, including DDL."""
    # Arrange
    database = _database_with_table()

    # Act
    with pytest.raises(RuntimeError), database.transaction() as connection:
        connection.execute(text("INSERT INTO item (id) VALUES (1)"))
        connection.execute(text("CREATE TABLE other (id INTEGER)"))
        raise RuntimeError("synthetic failure")

    # Assert
    assert _count(database) == 0
    with database.transaction() as connection:
        tables = connection.execute(
            text("SELECT name FROM sqlite_master WHERE name = 'other'")
        ).all()
    assert tables == []


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("sqlite+pysqlite://", "sqlite"),
        (
            "postgresql+psycopg://synthetic_user@db.example.invalid/synthetic_db",
            "postgresql",
        ),
    ],
)
def test_dialect_name_reports_engine_dialect(url: str, expected: str) -> None:
    """``dialect_name`` reports the engine dialect without connecting."""
    # Arrange
    database = Database(sqlalchemy.create_engine(url))

    # Act
    name = database.dialect_name

    # Assert
    assert name == expected


def test_dialect_name_rejects_other_dialect(monkeypatch: pytest.MonkeyPatch) -> None:
    """Another dialect raises ``StorageError``."""
    # Arrange
    engine = sqlalchemy.create_engine("sqlite+pysqlite://")
    monkeypatch.setattr(engine.dialect, "name", "synthetic")
    database = Database(engine)

    # Act / Assert
    with pytest.raises(StorageError, match="Unsupported database dialect"):
        _ = database.dialect_name


def test_dispose_releases_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    """``dispose`` disposes the engine's pool."""
    # Arrange
    engine: Engine = create_memory_engine()
    calls: list[str] = []
    monkeypatch.setattr(engine, "dispose", lambda: calls.append("dispose"))
    database = Database(engine)

    # Act
    database.dispose()

    # Assert
    assert calls == ["dispose"]


def _registry() -> MigrationRegistry:
    """Return a registry with one migration creating ``orders_item``."""

    def upgrade(connection: Connection) -> None:
        """Create the table with explicit DDL."""
        connection.execute(text("CREATE TABLE orders_item (id INTEGER PRIMARY KEY)"))

    registry = MigrationRegistry()
    registry.register_package("quicken_helper.orders")
    registry.register(
        Migration("quicken_helper.orders", 1, "create orders_item", upgrade)
    )
    return registry


def test_create_memory_database_applies_registry() -> None:
    """The registry is applied with the injected clock; no registry means empty."""
    # Arrange
    registry = _registry()

    # Act
    database = create_memory_database(
        registry, clock=lambda: datetime(2026, 1, 1, tzinfo=UTC)
    )
    empty = create_memory_database()

    # Assert
    with database.transaction() as connection:
        applied_at = connection.execute(
            text("SELECT applied_at FROM schema_migrations")
        ).scalar_one()
        count = connection.execute(
            text("SELECT count(*) FROM orders_item")
        ).scalar_one()
    assert applied_at == "2026-01-01T00:00:00+00:00"
    assert count == 0
    with empty.transaction() as connection:
        assert inspect(connection).get_table_names() == []


def test_create_memory_database_shares_one_database_across_threads() -> None:
    """A second thread sees the rows written by the first (one shared database)."""
    # Arrange
    database = create_memory_database(_registry())
    with database.transaction() as connection:
        connection.execute(text("INSERT INTO orders_item (id) VALUES (7)"))
    seen: list[int] = []

    def read_in_thread() -> None:
        """Read the row ids from another thread."""
        with database.transaction() as connection:
            rows = connection.execute(text("SELECT id FROM orders_item")).all()
        # Collect the ids the other thread observed.
        seen.extend(int(row[0]) for row in rows)

    worker = threading.Thread(target=read_in_thread)

    # Act
    worker.start()
    worker.join()

    # Assert
    assert seen == [7]
