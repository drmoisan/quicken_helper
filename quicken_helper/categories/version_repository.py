"""SQLAlchemy Core storage of definition versions and its migration.

The table ``categories_definition_versions`` holds one row per accepted content
hash. ``CATEGORY_MIGRATIONS`` lists the frozen DDL steps of this package;
``upgrade`` applies them idempotently on one connection. The repository receives
an ``Engine`` and opens one transaction per call; it never creates an engine.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

from sqlalchemy import (
    Column,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    insert,
    select,
)

from quicken_helper.categories.versions import DefinitionSource, VersionRecord

if TYPE_CHECKING:
    from sqlalchemy import Connection, Engine

VERSIONS_TABLE_NAME: Final[str] = "categories_definition_versions"


def _versions_table(metadata: MetaData) -> Table:
    """Return the version table bound to ``metadata``.

    Args:
        metadata: The metadata that owns the table.

    Returns:
        The table with the columns of spec section 3.
    """
    return Table(
        VERSIONS_TABLE_NAME,
        metadata,
        Column("id", Integer, primary_key=True, autoincrement=True),
        Column("content_hash", String, unique=True, nullable=False),
        Column("recorded_at", String, nullable=False),
        Column("category_count", Integer, nullable=False),
        Column("group_count", Integer, nullable=False),
        Column("source", String, nullable=False),
        Column("canonical_xml", Text, nullable=False),
    )


VERSIONS_TABLE: Final[Table] = _versions_table(MetaData())


@dataclass(frozen=True, slots=True)
class CategoryMigration:
    """One frozen schema step of the categories package.

    Attributes:
        identifier: The stable migration identifier.
        upgrade: Applies the step on a connection; must be idempotent.
    """

    identifier: str
    upgrade: Callable[[Connection], None]


def _create_definition_versions(connection: Connection) -> None:
    """Create the version table from frozen DDL when it does not exist.

    Args:
        connection: The migration's connection.
    """
    _versions_table(MetaData()).create(connection, checkfirst=True)


CATEGORY_MIGRATIONS: Final[tuple[CategoryMigration, ...]] = (
    CategoryMigration(
        "categories_0001_definition_versions", _create_definition_versions
    ),
)


def upgrade(connection: Connection) -> None:
    """Apply every categories migration in order; safe to call repeatedly.

    Args:
        connection: An open connection inside a transaction.
    """
    # Each step is idempotent, so a repeated call changes nothing.
    for migration in CATEGORY_MIGRATIONS:
        migration.upgrade(connection)


def _timestamp(value: datetime) -> str:
    """Return ``value`` as fixed-width UTC ISO 8601 text, so text order is time order.

    Args:
        value: A UTC datetime.

    Returns:
        The ISO text with microseconds.
    """
    return value.astimezone(UTC).isoformat(timespec="microseconds")


def _record_from_row(row: Sequence[object]) -> VersionRecord:
    """Rebuild a ``VersionRecord`` from a selected row.

    Args:
        row: A row of (content_hash, recorded_at, category_count, group_count,
            source, canonical_xml).

    Returns:
        The record.
    """
    return VersionRecord(
        content_hash=str(row[0]),
        recorded_at=datetime.fromisoformat(str(row[1])),
        category_count=int(str(row[2])),
        group_count=int(str(row[3])),
        source=DefinitionSource(str(row[4])),
        canonical_xml=str(row[5]),
    )


class CategoryVersionRepository:
    """The SQLAlchemy Core implementation of ``CategoryVersionStore``.

    Usage: construct with the active engine after ``upgrade`` has run. Each call
    opens one transaction. ``record`` is idempotent by content hash.

    Side effects: reads and writes ``categories_definition_versions``.
    """

    def __init__(self, engine: Engine) -> None:
        """Store the engine.

        Args:
            engine: The active SQLAlchemy engine.
        """
        self._engine = engine

    def record(self, record: VersionRecord) -> bool:
        """Insert ``record`` when its content hash is unknown.

        Args:
            record: The version to record.

        Returns:
            True when a row was inserted, False when the hash already exists.
        """
        table = VERSIONS_TABLE
        with self._engine.begin() as connection:
            existing = connection.execute(
                select(table.c.id).where(table.c.content_hash == record.content_hash)
            ).first()
            # A known hash keeps its first recording, so nothing is written.
            if existing is not None:
                return False
            connection.execute(
                insert(table).values(
                    content_hash=record.content_hash,
                    recorded_at=_timestamp(record.recorded_at),
                    category_count=record.category_count,
                    group_count=record.group_count,
                    source=record.source.value,
                    canonical_xml=record.canonical_xml,
                )
            )
        return True

    def _select(self, limit: int | None) -> tuple[VersionRecord, ...]:
        """Return records newest first, optionally limited.

        Args:
            limit: The maximum number of rows, or ``None`` for all.

        Returns:
            The records ordered by ``recorded_at`` then ``id`` descending.
        """
        table = VERSIONS_TABLE
        query = select(
            table.c.content_hash,
            table.c.recorded_at,
            table.c.category_count,
            table.c.group_count,
            table.c.source,
            table.c.canonical_xml,
        ).order_by(table.c.recorded_at.desc(), table.c.id.desc())
        if limit is not None:
            query = query.limit(limit)
        with self._engine.begin() as connection:
            rows = connection.execute(query).all()
        # Convert each row back into the immutable record.
        return tuple(_record_from_row(row) for row in rows)

    def list_versions(self) -> tuple[VersionRecord, ...]:
        """Return every recorded version, newest first."""
        return self._select(None)

    def latest(self) -> VersionRecord | None:
        """Return the newest recorded version, or ``None`` when none exists."""
        newest = self._select(1)
        return newest[0] if newest else None
