"""The explicit list of migration providers and the core storage migration.

``MIGRATION_PROVIDERS`` lists one ``register(registry)`` function per package
that owns tables. This child contributes only the core package; a downstream
package adds exactly one entry, its own ``<package>.migrations.register``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from sqlalchemy import Column, MetaData, String, Table

from quicken_helper.categorization import migrations as categorization_migrations
from quicken_helper.grocery import migrations as grocery_migrations
from quicken_helper.orders import migrations as orders_migrations
from quicken_helper.orders.adapters import (
    sync_history_migrations as adapters_migrations,
)
from quicken_helper.splits import migrations as splits_migrations
from quicken_helper.storage.migrations import (
    CORE_PACKAGE,
    Migration,
    MigrationRegistry,
)

if TYPE_CHECKING:
    from sqlalchemy import Connection

__all__ = ["CORE_PACKAGE", "MIGRATION_PROVIDERS", "build_registry", "register"]


def _create_storage_identity_v1(connection: Connection) -> None:
    """Create the ``storage_identity`` table (frozen DDL of core version 1).

    Args:
        connection: The migration's connection.
    """
    metadata = MetaData()
    table = Table(
        "storage_identity",
        metadata,
        Column("id", String, primary_key=True),
        Column("engine", String, nullable=False),
        Column("created_at", String, nullable=False),
    )
    table.create(connection)


def register(registry: MigrationRegistry) -> None:
    """Register the core package and its version 1 migration.

    Args:
        registry: The registry to populate.
    """
    registry.register_package(CORE_PACKAGE)
    registry.register(
        Migration(
            CORE_PACKAGE, 1, "create storage_identity", _create_storage_identity_v1
        )
    )


MIGRATION_PROVIDERS: tuple[Callable[[MigrationRegistry], None], ...] = (
    register,
    orders_migrations.register,
    categorization_migrations.register,
    splits_migrations.register,
    adapters_migrations.register,
    grocery_migrations.register,
)


def build_registry() -> MigrationRegistry:
    """Return a registry populated by every provider in tuple order.

    Returns:
        MigrationRegistry: The registry of every storage package.
    """
    registry = MigrationRegistry()
    # Each provider registers its own package namespace and migrations.
    for provider in MIGRATION_PROVIDERS:
        provider(registry)
    return registry
