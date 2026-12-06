"""Tests for ``quicken_helper.storage.upsert`` (in-memory SQLite and a recording connection)."""

from __future__ import annotations

from decimal import Decimal
from typing import cast

import pytest
from sqlalchemy import Column, Connection, Integer, MetaData, String, Table, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import Dialect
from sqlalchemy.sql import ClauseElement

from quicken_helper.storage.database import Database
from quicken_helper.storage.engines import create_memory_engine
from quicken_helper.storage.errors import StorageError
from quicken_helper.storage.types import ExactDecimal
from quicken_helper.storage.upsert import upsert

METADATA = MetaData()
ITEMS = Table(
    "orders_item",
    METADATA,
    Column("order_id", String, primary_key=True),
    Column("line", Integer, primary_key=True),
    Column("name", String),
    Column("amount", ExactDecimal(10, 2)),
)


class RecordingConnection:
    """A connection stand-in that records executed statements.

    Attributes:
        dialect: The dialect reported to ``upsert``.
        executed: The ``(statement, parameters)`` pairs received.
    """

    def __init__(self, dialect: Dialect) -> None:
        """Use ``dialect`` as the connection dialect."""
        self.dialect = dialect
        self.executed: list[tuple[ClauseElement, object]] = []

    def execute(self, statement: ClauseElement, parameters: object) -> None:
        """Record the statement and its parameters."""
        self.executed.append((statement, parameters))


def _database() -> Database:
    """Return an in-memory database with the ``orders_item`` table."""
    database = Database(create_memory_engine())
    METADATA.create_all(database.engine)
    return database


def _rows(database: Database) -> list[tuple[object, ...]]:
    """Return every row ordered by key."""
    with database.transaction() as connection:
        result = connection.execute(
            select(ITEMS).order_by(ITEMS.c.order_id, ITEMS.c.line)
        )
        return [tuple(row) for row in result]


def test_upsert_inserts_new_rows() -> None:
    """New keys are inserted."""
    # Arrange
    database = _database()
    rows = [
        {"order_id": "A1", "line": 1, "name": "apple", "amount": Decimal("1.25")},
        {"order_id": "A1", "line": 2, "name": "bread", "amount": Decimal("3.00")},
    ]

    # Act
    with database.transaction() as connection:
        upsert(connection, ITEMS, rows, key_columns=("order_id", "line"))

    # Assert
    assert _rows(database) == [
        ("A1", 1, "apple", Decimal("1.25")),
        ("A1", 2, "bread", Decimal("3.00")),
    ]


def test_upsert_updates_existing_rows() -> None:
    """With ``update_columns=None`` every non-key column present changes."""
    # Arrange
    database = _database()
    first = [{"order_id": "A1", "line": 1, "name": "apple", "amount": Decimal("1.25")}]
    second = [{"order_id": "A1", "line": 1, "name": "pear", "amount": Decimal("2.50")}]
    with database.transaction() as connection:
        upsert(connection, ITEMS, first, key_columns=("order_id", "line"))

    # Act
    with database.transaction() as connection:
        upsert(connection, ITEMS, second, key_columns=("order_id", "line"))

    # Assert
    assert _rows(database) == [("A1", 1, "pear", Decimal("2.50"))]


def test_upsert_update_columns_limits_updates() -> None:
    """Only the named update columns change on conflict."""
    # Arrange
    database = _database()
    first = [{"order_id": "A1", "line": 1, "name": "apple", "amount": Decimal("1.25")}]
    second = [{"order_id": "A1", "line": 1, "name": "pear", "amount": Decimal("2.50")}]
    with database.transaction() as connection:
        upsert(connection, ITEMS, first, key_columns=("order_id", "line"))

    # Act
    with database.transaction() as connection:
        upsert(
            connection,
            ITEMS,
            second,
            key_columns=("order_id", "line"),
            update_columns=("amount",),
        )

    # Assert
    assert _rows(database) == [("A1", 1, "apple", Decimal("2.50"))]


def test_upsert_key_only_rows_do_nothing_on_conflict() -> None:
    """Rows with no non-key column are inserted once and ignored on conflict."""
    # Arrange
    database = _database()
    rows = [{"order_id": "A1", "line": 1}]

    # Act
    with database.transaction() as connection:
        upsert(connection, ITEMS, rows, key_columns=("order_id", "line"))
        upsert(connection, ITEMS, rows, key_columns=("order_id", "line"))

    # Assert
    assert _rows(database) == [("A1", 1, None, None)]


def test_upsert_empty_rows_is_noop() -> None:
    """An empty row sequence executes nothing."""
    # Arrange
    connection = RecordingConnection(postgresql.dialect())

    # Act
    upsert(cast("Connection", connection), ITEMS, [], key_columns=("order_id",))

    # Assert
    assert connection.executed == []


@pytest.mark.parametrize("update_columns", [None, ()])
def test_upsert_postgresql_statement_contains_on_conflict(
    update_columns: tuple[str, ...] | None,
) -> None:
    """The PostgreSQL statement holds ``ON CONFLICT`` with the key columns."""
    # Arrange
    dialect = postgresql.dialect()
    connection = RecordingConnection(dialect)
    rows = [{"order_id": "A1", "line": 1, "name": "apple"}]

    # Act
    upsert(
        cast("Connection", connection),
        ITEMS,
        rows,
        key_columns=("order_id", "line"),
        update_columns=update_columns,
    )

    # Assert
    statement, parameters = connection.executed[0]
    compiled = str(statement.compile(dialect=dialect))
    assert "ON CONFLICT (order_id, line)" in compiled
    expected = (
        "DO UPDATE SET name = excluded.name" if update_columns is None else "DO NOTHING"
    )
    assert expected in compiled
    assert parameters == rows


def test_upsert_unknown_dialect_raises_storage_error() -> None:
    """A dialect other than SQLite or PostgreSQL raises ``StorageError``."""
    # Arrange
    dialect = postgresql.dialect()
    dialect.name = "synthetic"
    connection = RecordingConnection(dialect)

    # Act / Assert
    with pytest.raises(StorageError, match="synthetic"):
        upsert(
            cast("Connection", connection),
            ITEMS,
            [{"order_id": "A1", "line": 1}],
            key_columns=("order_id", "line"),
        )
    assert connection.executed == []
