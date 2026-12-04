"""Idempotent insert-or-update of rows keyed by a unique column set.

``upsert`` issues the dialect's ``INSERT ... ON CONFLICT (keys) DO UPDATE`` on
SQLite and PostgreSQL, so repeating a synchronization does not duplicate rows.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING

from sqlalchemy.dialects import postgresql, sqlite

from quicken_helper.storage.errors import StorageError

if TYPE_CHECKING:
    from sqlalchemy import Connection, Table


def _update_columns(
    rows: Sequence[Mapping[str, object]],
    key_columns: Sequence[str],
    update_columns: Sequence[str] | None,
) -> list[str]:
    """Return the columns to overwrite on conflict.

    Args:
        rows: The rows to write.
        key_columns: The conflict key columns.
        update_columns: The explicit update columns, or ``None`` for every
            non-key column present in the rows.

    Returns:
        list[str]: The update columns in first-seen order.
    """
    if update_columns is not None:
        return list(update_columns)
    columns: list[str] = []
    # Collect every non-key column that appears in any row, keeping first-seen order.
    for row in rows:
        for name in row:
            if name not in key_columns and name not in columns:
                columns.append(name)
    return columns


def upsert(
    connection: Connection,
    table: Table,
    rows: Sequence[Mapping[str, object]],
    *,
    key_columns: Sequence[str],
    update_columns: Sequence[str] | None = None,
) -> None:
    """Insert ``rows``, updating existing rows that match on ``key_columns``.

    Args:
        connection: The connection of the current transaction.
        table: The target table (``key_columns`` must be unique in it).
        rows: The rows to write; an empty sequence is a no-op.
        key_columns: The conflict key columns.
        update_columns: The columns to overwrite on conflict; ``None`` means
            every non-key column present in the rows.

    Raises:
        StorageError: When the connection's dialect is neither SQLite nor PostgreSQL.
    """
    if not rows:
        return
    columns = _update_columns(rows, key_columns, update_columns)
    dialect = connection.dialect.name
    # Each supported dialect has its own insert construct with the same
    # ON CONFLICT interface; any other dialect is refused.
    if dialect == "sqlite":
        sqlite_insert = sqlite.insert(table)
        statement = (
            sqlite_insert.on_conflict_do_update(
                index_elements=list(key_columns),
                set_={name: sqlite_insert.excluded[name] for name in columns},
            )
            if columns
            else sqlite_insert.on_conflict_do_nothing(index_elements=list(key_columns))
        )
    elif dialect == "postgresql":
        pg_insert = postgresql.insert(table)
        statement = (
            pg_insert.on_conflict_do_update(
                index_elements=list(key_columns),
                set_={name: pg_insert.excluded[name] for name in columns},
            )
            if columns
            else pg_insert.on_conflict_do_nothing(index_elements=list(key_columns))
        )
    else:
        raise StorageError(f"upsert does not support the {dialect} dialect")
    connection.execute(statement, [dict(row) for row in rows])
