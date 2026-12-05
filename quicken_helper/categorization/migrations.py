"""Migrations of the categorization package (D13).

``register(registry)`` registers package ``quicken_helper.categorization``,
which depends on the core storage package, and its version 1 migration, which
creates five tables:

- ``categorization_decision_cache``: validated model decisions by normalized
  description, normalized merchant, and category-definition version;
- ``categorization_learned_rules``: one rule per normalized description and
  merchant, created by a manual correction;
- ``categorization_manual_corrections``: one correction per item reference;
- ``categorization_runs``: one row per run with token counts and cost;
- ``categorization_item_results``: the latest result per item reference and
  definition version.

``build_tables_v1`` is the frozen version 1 DDL. The repository builds its
live tables with the same function; a later schema version adds a new builder
and a new migration and leaves this function unchanged.

Cost uses ``ExactDecimal``: ``NUMERIC`` on PostgreSQL and decimal text on
SQLite, nullable for an unpriced run. Timestamps are ISO 8601 UTC text and
confidence is decimal text, so both read back identically on both engines.

Production registration: ``quicken_helper.storage.catalog.MIGRATION_PROVIDERS``
lists this module's ``register``. This module imports only the storage
migration primitives and the decimal type, never the catalog.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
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
    "CATEGORIZATION_PACKAGE",
    "COST_PRECISION",
    "COST_SCALE",
    "TABLE_NAMES",
    "build_tables_v1",
    "register",
]

CATEGORIZATION_PACKAGE = "quicken_helper.categorization"
COST_PRECISION = 38
COST_SCALE = 18
TABLE_NAMES = (
    "categorization_decision_cache",
    "categorization_learned_rules",
    "categorization_manual_corrections",
    "categorization_runs",
    "categorization_item_results",
)


def build_tables_v1(metadata: MetaData) -> dict[str, Table]:
    """Define the five version 1 tables on ``metadata`` (frozen DDL).

    Args:
        metadata: The metadata that receives the tables.

    Returns:
        dict[str, Table]: The tables by name, in ``TABLE_NAMES`` order.
    """
    cache = Table(
        TABLE_NAMES[0],
        metadata,
        Column("description_key", String, primary_key=True),
        Column("merchant_key", String, primary_key=True),
        Column("definition_version", String, primary_key=True),
        Column("category", String, nullable=False),
        Column("confidence", String, nullable=False),
        Column("targeted_child", String, nullable=True),
        Column("event_hosting_candidate", Boolean, nullable=False),
        Column("explanation", String, nullable=False),
        Column("context_hash", String, nullable=False),
        Column("model_id", String, nullable=False),
        Column("created_at", String, nullable=False),
    )
    rules = Table(
        TABLE_NAMES[1],
        metadata,
        Column("id", Integer, primary_key=True, autoincrement=True),
        Column("rule_id", String, nullable=False, unique=True),
        Column("description_key", String, nullable=False),
        Column("merchant_key", String, nullable=False),
        Column("category", String, nullable=False),
        Column("source_correction_id", String, nullable=False),
        Column("created_at", String, nullable=False),
        UniqueConstraint(
            "description_key", "merchant_key", name="uq_categorization_rules_key"
        ),
    )
    corrections = Table(
        TABLE_NAMES[2],
        metadata,
        Column("id", Integer, primary_key=True, autoincrement=True),
        Column("correction_id", String, nullable=False, unique=True),
        Column("item_ref", String, nullable=False, unique=True),
        Column("category", String, nullable=False),
        Column("recorded_at", String, nullable=False),
    )
    runs = Table(
        TABLE_NAMES[3],
        metadata,
        Column("id", Integer, primary_key=True, autoincrement=True),
        Column("run_id", String, nullable=False, unique=True),
        Column("started_at", String, nullable=False),
        Column("finished_at", String, nullable=True),
        Column("status", String, nullable=True),
        Column("model_id", String, nullable=False),
        Column("input_tokens", Integer, nullable=False),
        Column("output_tokens", Integer, nullable=False),
        Column("cache_creation_input_tokens", Integer, nullable=False),
        Column("cache_read_input_tokens", Integer, nullable=False),
        Column("ephemeral_5m_input_tokens", Integer, nullable=False),
        Column("ephemeral_1h_input_tokens", Integer, nullable=False),
        Column("request_count", Integer, nullable=False),
        Column("cost", ExactDecimal(COST_PRECISION, COST_SCALE), nullable=True),
    )
    results = Table(
        TABLE_NAMES[4],
        metadata,
        Column("item_ref", String, primary_key=True),
        Column("definition_version", String, primary_key=True),
        Column("run_id", String, nullable=False),
        Column("transaction_id", String, nullable=False),
        Column("category", String, nullable=True),
        Column("source", String, nullable=True),
        Column("confidence", String, nullable=True),
        Column("flag_reason", String, nullable=True),
        Column("explanation", String, nullable=False),
        Column("excluded_reason", String, nullable=True),
    )
    tables = (cache, rules, corrections, runs, results)
    # Key each table by its name for the repository.
    return {table.name: table for table in tables}


def _create_categorization_v1(connection: Connection) -> None:
    """Create the five categorization tables of version 1.

    Args:
        connection: The migration's connection.
    """
    metadata = MetaData()
    build_tables_v1(metadata)
    metadata.create_all(connection)


def register(registry: MigrationRegistry) -> None:
    """Register the categorization package and its migrations.

    The package depends on the core storage package only; its tables hold
    references to orders and transactions as text and have no foreign key.

    Args:
        registry: The registry to populate.
    """
    registry.register_package(CATEGORIZATION_PACKAGE, depends_on=(CORE_PACKAGE,))
    registry.register(
        Migration(
            CATEGORIZATION_PACKAGE,
            1,
            "create categorization tables",
            _create_categorization_v1,
        )
    )
