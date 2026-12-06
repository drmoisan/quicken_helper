"""Migrations of the splits package (frozen DDL, SB26).

``register(registry)`` registers package ``quicken_helper.splits``, which
depends on the core storage package, and its version 1 migration, which
creates four new tables and alters no existing table:

- ``split_builds``: one row per built transaction with its review state, flag
  reasons, input fingerprint, and the transaction date and payee taken from
  the loaded QIF file at build time;
- ``split_lines``: the splits of a build, deleted with their build;
- ``split_line_items``: the item allocations behind each split, deleted with
  their split;
- ``split_item_tags``: the manual item tag overrides (SB19), keyed by order
  item, so they survive every rebuild.

``build_tables_v1`` is the frozen version 1 DDL; the repository builds its
live table objects with the same function, and a later schema version adds a
new builder and a new migration and leaves this function unchanged. Money
columns use ``ExactDecimal(18, 2)``: ``NUMERIC`` on PostgreSQL and decimal text
on SQLite, read back as ``Decimal``. Timestamps are ISO 8601 UTC text.

Production registration: ``quicken_helper.storage.catalog.MIGRATION_PROVIDERS``
lists this module's ``register``. This module imports only the storage
migration primitives and the money type, never the catalog.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    MetaData,
    String,
    Table,
)

from quicken_helper.storage.migrations import (
    CORE_PACKAGE,
    Migration,
    MigrationRegistry,
)
from quicken_helper.storage.types import ExactDecimal

if TYPE_CHECKING:
    from sqlalchemy import Connection

__all__ = [
    "REVIEW_STATES",
    "SPLITS_PACKAGE",
    "TABLE_NAMES",
    "build_tables_v1",
    "register",
]

SPLITS_PACKAGE = "quicken_helper.splits"
TABLE_NAMES = ("split_builds", "split_lines", "split_line_items", "split_item_tags")
REVIEW_STATES = ("pending", "flagged", "approved")
"""The review states the ``split_builds`` CHECK constraint accepts (SB21)."""


def _money() -> ExactDecimal:
    """Return the version 1 money column type (precision 18, scale 2).

    Returns:
        ExactDecimal: A fresh column type instance.
    """
    return ExactDecimal(18, 2)


def build_tables_v1(metadata: MetaData) -> dict[str, Table]:
    """Define the four version 1 tables on ``metadata`` (frozen DDL).

    Args:
        metadata: The metadata that receives the tables.

    Returns:
        dict[str, Table]: The tables by name, in ``TABLE_NAMES`` order.
    """
    states = ", ".join(f"'{state}'" for state in REVIEW_STATES)
    builds = Table(
        TABLE_NAMES[0],
        metadata,
        Column("transaction_key", String, primary_key=True),
        Column("retailer", String, nullable=False),
        Column("order_id", String, nullable=False),
        Column("transaction_amount", _money(), nullable=False),
        Column("transaction_date", Date, nullable=True),
        Column("payee", String, nullable=False),
        Column("split_mode", String, nullable=False),
        Column("input_fingerprint", String, nullable=False),
        Column("review_state", String, nullable=False),
        Column("flag_reasons", String, nullable=False),
        Column("built_at", String, nullable=False),
        Column("approved_at", String, nullable=True),
        CheckConstraint(
            f"review_state IN ({states})", name="ck_split_builds_review_state"
        ),
    )
    lines = Table(
        TABLE_NAMES[1],
        metadata,
        Column(
            "transaction_key",
            String,
            ForeignKey("split_builds.transaction_key", ondelete="CASCADE"),
            primary_key=True,
        ),
        Column("position", Integer, primary_key=True, autoincrement=False),
        Column("category", String, nullable=False),
        Column("tag", String, nullable=False, server_default=""),
        Column("memo", String, nullable=False),
        Column("amount", _money(), nullable=False),
    )
    line_items = Table(
        TABLE_NAMES[2],
        metadata,
        Column("transaction_key", String, primary_key=True),
        Column("position", Integer, primary_key=True, autoincrement=False),
        Column("item_key", String, primary_key=True),
        Column("allocated_amount", _money(), nullable=False),
        ForeignKeyConstraint(
            ["transaction_key", "position"],
            ["split_lines.transaction_key", "split_lines.position"],
            ondelete="CASCADE",
            name="fk_split_line_items_line",
        ),
    )
    tags = Table(
        TABLE_NAMES[3],
        metadata,
        Column("retailer", String, primary_key=True),
        Column("order_id", String, primary_key=True),
        Column("item_key", String, primary_key=True),
        Column("tag", String, nullable=False),
        Column("updated_at", String, nullable=False),
    )
    tables = (builds, lines, line_items, tags)
    # Key each table by its name for the repository.
    return {table.name: table for table in tables}


def _create_splits_v1(connection: Connection) -> None:
    """Create the four splits tables of version 1.

    Args:
        connection: The migration's connection.

    Returns:
        None. The tables are created on ``connection``.
    """
    metadata = MetaData()
    build_tables_v1(metadata)
    metadata.create_all(connection)


def register(registry: MigrationRegistry) -> None:
    """Register the splits package (after the core package) and its migrations.

    The package depends on the core storage package only; its tables refer to
    orders and transactions by their text keys and have no foreign key into
    another package.

    Args:
        registry: The registry to populate.

    Returns:
        None. ``registry`` is mutated.
    """
    registry.register_package(SPLITS_PACKAGE, depends_on=(CORE_PACKAGE,))
    registry.register(
        Migration(SPLITS_PACKAGE, 1, "create splits tables", _create_splits_v1)
    )
