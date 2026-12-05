"""Migrations of the retailer sync history (frozen DDL, spec ``## Data & State``).

``register(registry)`` registers package ``quicken_helper.orders.adapters``,
which depends on the core storage package, and its version 1 migration that
creates the empty ``retailer_sync_history`` table. The migration builds its own
``MetaData`` and table and never imports the live table of ``sync_history.py``,
so a later change of the live table does not change what version 1 created.

Production registration: ``quicken_helper.storage.catalog.MIGRATION_PROVIDERS``
lists this module's ``register``. This module imports only the storage
migration primitives, so the catalog imports neither the adapters nor ``pypdf``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, Text

from quicken_helper.storage.migrations import (
    CORE_PACKAGE,
    Migration,
    MigrationRegistry,
)

if TYPE_CHECKING:
    from sqlalchemy import Connection

__all__ = ["ADAPTERS_PACKAGE", "register"]

ADAPTERS_PACKAGE = "quicken_helper.orders.adapters"


def _create_retailer_sync_history_v1(connection: Connection) -> None:
    """Create the ``retailer_sync_history`` table of version 1.

    One row per retailer: the last successful submission (time, counts, and
    not-imported entries as JSON text) and the last error (code, reason, rule,
    and the value-free shape report as JSON text).

    Args:
        connection: The migration's connection.
    """
    metadata = MetaData()
    Table(
        "retailer_sync_history",
        metadata,
        Column("retailer", String, primary_key=True),
        Column("last_success_at", String, nullable=True),
        Column("orders_parsed", Integer, nullable=True),
        Column("orders_created", Integer, nullable=True),
        Column("orders_updated", Integer, nullable=True),
        Column("orders_unchanged", Integer, nullable=True),
        Column("orders_before_start_date", Integer, nullable=True),
        Column("orders_not_imported", Integer, nullable=True),
        Column("last_not_imported", Text, nullable=True),
        Column("last_error_code", Integer, nullable=True),
        Column("last_error_reason", String, nullable=True),
        Column("last_error_rule", String, nullable=True),
        Column("last_error_shape", Text, nullable=True),
        Column("updated_at", DateTime(timezone=True), nullable=False),
    )
    metadata.create_all(connection)


def register(registry: MigrationRegistry) -> None:
    """Register the adapters package (after the core package) and its migration.

    Args:
        registry: The registry to populate.
    """
    registry.register_package(ADAPTERS_PACKAGE, depends_on=(CORE_PACKAGE,))
    registry.register(
        Migration(
            ADAPTERS_PACKAGE,
            1,
            "create retailer_sync_history",
            _create_retailer_sync_history_v1,
        )
    )
