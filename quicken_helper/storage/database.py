"""The ``Database`` wrapper around one SQLAlchemy engine.

Repositories receive a ``Database`` and never create engines. Each
``transaction()`` is one ``engine.begin()`` block: it commits when the block
succeeds and rolls back when it raises.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Literal

from quicken_helper.storage.engines import create_memory_engine
from quicken_helper.storage.errors import StorageError
from quicken_helper.storage.migrations import MigrationRegistry, MigrationRunner

if TYPE_CHECKING:
    from contextlib import AbstractContextManager

    from sqlalchemy import Connection, Engine


class Database:
    """One storage database reached through one SQLAlchemy Core engine.

    Thread safety: the engine's pool hands each thread its own connection
    (the in-memory test engine shares one connection through ``StaticPool``).

    Attributes:
        engine: The underlying engine.
    """

    def __init__(self, engine: Engine) -> None:
        """Wrap ``engine``.

        Args:
            engine: The SQLAlchemy engine.
        """
        self.engine = engine

    def transaction(self) -> AbstractContextManager[Connection]:
        """Return a context manager for one committed-or-rolled-back transaction.

        Returns:
            AbstractContextManager[Connection]: ``engine.begin()``.
        """
        return self.engine.begin()

    @property
    def dialect_name(self) -> Literal["sqlite", "postgresql"]:
        """Return the engine's dialect name.

        Returns:
            Literal["sqlite", "postgresql"]: The supported dialect name.

        Raises:
            StorageError: When the engine uses another dialect.
        """
        name = self.engine.dialect.name
        if name == "sqlite":
            return "sqlite"
        if name == "postgresql":
            return "postgresql"
        raise StorageError(f"Unsupported database dialect: {name}")

    def dispose(self) -> None:
        """Close every pooled connection of the engine.

        Returns:
            None.
        """
        self.engine.dispose()


def _utc_now() -> datetime:
    """Return the current UTC time (the default migration clock)."""
    return datetime.now(UTC)


def create_memory_database(
    registry: MigrationRegistry | None = None,
    *,
    clock: Callable[[], datetime] | None = None,
) -> Database:
    """Return an in-memory database, applying ``registry`` when given (tests).

    The database is shared by every thread of the process through
    ``StaticPool`` and lives as long as the returned object.

    Args:
        registry: The migrations to apply, or ``None`` for an empty database.
        clock: The migration clock; ``None`` uses the current UTC time.

    Returns:
        Database: The in-memory database.
    """
    database = Database(create_memory_engine())
    if registry is not None:
        MigrationRunner(clock=clock or _utc_now).apply(database, registry)
    return database
