"""Migrations of the grocery package (frozen DDL).

``register(registry)`` registers package ``quicken_helper.grocery``, which
depends on the core storage package, and its version 1 migration, which
creates five tables:

- ``grocery_item_analysis``: one analyzed grocery item per order key and item
  sequence, with its classification, baseline, buckets, and flags;
- ``grocery_transaction_summary``: the bucket sums and partition status of one
  transaction key;
- ``grocery_price_cache``: published baseline prices by source, series, year,
  and period;
- ``grocery_judgment_cache``: judgments by normalized description, merchant,
  and list version;
- ``grocery_corrections``: user corrections in insertion order.

``build_tables_v1`` is the frozen version 1 DDL. The repository builds its
live tables with the same function; a later schema version adds a new builder
and a new migration and leaves this function unchanged.

Column scales: bucket amounts use scale 2, baseline unit prices and cached
price values use scale 6, and quantity and pack size use scale 4. Review flags
are stored only in ``grocery_item_analysis.flags``. The tables hold order keys
and transaction keys as text; no column is added to, and no foreign key
refers to, a table of another package. Timestamps are ISO 8601 UTC text.

Production registration: ``quicken_helper.storage.catalog.MIGRATION_PROVIDERS``
lists this module's ``register``. This module imports only the storage
migration primitives and the decimal type, never the catalog.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Column, Date, Integer, MetaData, String, Table

from quicken_helper.storage.migrations import (
    CORE_PACKAGE,
    Migration,
    MigrationRegistry,
)
from quicken_helper.storage.types import ExactDecimal

if TYPE_CHECKING:
    from sqlalchemy import Connection

__all__ = [
    "GROCERY_PACKAGE",
    "PACK_SCALE",
    "TABLE_NAMES",
    "build_tables_v1",
    "register",
]

GROCERY_PACKAGE = "quicken_helper.grocery"
PACK_SCALE = 4
TABLE_NAMES = (
    "grocery_item_analysis",
    "grocery_transaction_summary",
    "grocery_price_cache",
    "grocery_judgment_cache",
    "grocery_corrections",
)


def _money() -> ExactDecimal:
    """Return the version 1 bucket amount column type (precision 18, scale 2)."""
    return ExactDecimal(18, 2)


def _unit_price() -> ExactDecimal:
    """Return the version 1 unit price column type (precision 18, scale 6)."""
    return ExactDecimal(18, 6)


def _measure() -> ExactDecimal:
    """Return the version 1 quantity and pack size column type (scale 4)."""
    return ExactDecimal(18, PACK_SCALE)


def build_tables_v1(metadata: MetaData) -> dict[str, Table]:
    """Define the five version 1 tables on ``metadata`` (frozen DDL).

    Args:
        metadata: The metadata that receives the tables.

    Returns:
        dict[str, Table]: The tables by name, in ``TABLE_NAMES`` order.
    """
    items = Table(
        TABLE_NAMES[0],
        metadata,
        Column("order_key", String, primary_key=True),
        Column("item_sequence", Integer, primary_key=True),
        Column("transaction_key", String, nullable=False),
        Column("description", String, nullable=False),
        Column("normalized_description", String, nullable=False),
        Column("canonical", String, nullable=True),
        Column("classification", String, nullable=False),
        Column("class_source", String, nullable=False),
        Column("is_deposit", Boolean, nullable=False),
        Column("baseline_unit_price", _unit_price(), nullable=True),
        Column("baseline_unit", String, nullable=True),
        Column("baseline_source", String, nullable=True),
        Column("baseline_period", String, nullable=True),
        Column("quantity", _measure(), nullable=False),
        Column("pack_size", _measure(), nullable=True),
        Column("pack_unit", String, nullable=True),
        Column("actual", _money(), nullable=False),
        Column("necessary", _money(), nullable=False),
        Column("premium", _money(), nullable=False),
        Column("discretionary", _money(), nullable=False),
        Column("flags", String, nullable=False),
        Column("list_version", String, nullable=False),
        Column("analyzed_at", String, nullable=False),
    )
    summaries = Table(
        TABLE_NAMES[1],
        metadata,
        Column("transaction_key", String, primary_key=True),
        Column("order_key", String, nullable=False),
        Column("purchase_date", Date, nullable=False),
        Column("merchant", String, nullable=False),
        Column("subtotal", _money(), nullable=False),
        Column("necessary", _money(), nullable=False),
        Column("premium", _money(), nullable=False),
        Column("discretionary", _money(), nullable=False),
        Column("status", String, nullable=False),
        Column("analyzed_at", String, nullable=False),
    )
    prices = Table(
        TABLE_NAMES[2],
        metadata,
        Column("source", String, primary_key=True),
        Column("series_id", String, primary_key=True),
        Column("year", Integer, primary_key=True),
        Column("period", String, primary_key=True),
        Column("area_code", String, nullable=False),
        Column("value", _unit_price(), nullable=False),
        Column("unit", String, nullable=False),
        Column("fetched_at", String, nullable=False),
    )
    judgments = Table(
        TABLE_NAMES[3],
        metadata,
        Column("normalized_description", String, primary_key=True),
        Column("merchant", String, primary_key=True),
        Column("list_version", String, primary_key=True),
        Column("classification", String, nullable=False),
        Column("generic_name", String, nullable=True),
        Column("low_confidence", Boolean, nullable=False),
        Column("created_at", String, nullable=False),
    )
    corrections = Table(
        TABLE_NAMES[4],
        metadata,
        Column("id", Integer, primary_key=True, autoincrement=True),
        Column("normalized_description", String, nullable=False),
        Column("classification", String, nullable=False),
        Column("canonical", String, nullable=True),
        Column("corrected_at", String, nullable=False),
    )
    tables = (items, summaries, prices, judgments, corrections)
    # Key each table by its name for the repository.
    return {table.name: table for table in tables}


def _create_grocery_v1(connection: Connection) -> None:
    """Create the five grocery tables of version 1.

    Args:
        connection: The migration's connection.
    """
    metadata = MetaData()
    build_tables_v1(metadata)
    metadata.create_all(connection)


def register(registry: MigrationRegistry) -> None:
    """Register the grocery package (after the core package) and its migrations.

    The package depends on the core storage package only; its tables hold
    order keys and transaction keys as text and have no foreign key.

    Args:
        registry: The registry to populate.
    """
    registry.register_package(GROCERY_PACKAGE, depends_on=(CORE_PACKAGE,))
    registry.register(
        Migration(GROCERY_PACKAGE, 1, "create grocery tables", _create_grocery_v1)
    )
