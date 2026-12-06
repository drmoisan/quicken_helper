"""Tests for ``quicken_helper.storage.catalog``."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import inspect

from quicken_helper.categorization import migrations as categorization_migrations
from quicken_helper.grocery import migrations as grocery_migrations
from quicken_helper.orders import migrations as orders_migrations
from quicken_helper.orders.adapters import sync_history_migrations
from quicken_helper.splits import migrations as splits_migrations
from quicken_helper.storage import catalog
from quicken_helper.storage.catalog import (
    CORE_PACKAGE,
    MIGRATION_PROVIDERS,
    build_registry,
)
from quicken_helper.storage.database import create_memory_database
from quicken_helper.storage.migrations import SchemaVersion


def test_build_registry_registers_core_v1() -> None:
    """The registry runs core version 1 first, then the four downstream packages."""
    # Arrange / Act
    registry = build_registry()
    ordered = registry.ordered()

    # Assert
    assert CORE_PACKAGE == "quicken_helper.storage"
    assert SchemaVersion(CORE_PACKAGE, 1) in registry.versions()
    assert ordered[0].schema_version == SchemaVersion(CORE_PACKAGE, 1)
    assert ordered[0].description == "create storage_identity"
    assert ordered[1:]
    assert {m.package for m in ordered[1:]} == {
        "quicken_helper.categorization",
        "quicken_helper.grocery",
        "quicken_helper.orders",
        "quicken_helper.orders.adapters",
        "quicken_helper.splits",
    }


def test_core_migration_creates_storage_identity() -> None:
    """Applying the core migration creates ``storage_identity`` with its columns."""
    # Arrange / Act
    database = create_memory_database(
        build_registry(), clock=lambda: datetime(2026, 1, 1, tzinfo=UTC)
    )

    # Assert
    with database.transaction() as connection:
        inspector = inspect(connection)
        columns = {
            column["name"]: column["nullable"]
            for column in inspector.get_columns("storage_identity")
        }
        primary_key = inspector.get_pk_constraint("storage_identity")
    assert columns == {"id": False, "engine": False, "created_at": False}
    assert primary_key["constrained_columns"] == ["id"]


def test_migration_providers_is_explicit_tuple() -> None:
    """The tuple holds the core, orders, categorization, splits, adapters, and grocery hooks."""
    # Arrange / Act
    providers = MIGRATION_PROVIDERS

    # Assert
    assert isinstance(providers, tuple)
    assert providers == (
        catalog.register,
        orders_migrations.register,
        categorization_migrations.register,
        splits_migrations.register,
        sync_history_migrations.register,
        grocery_migrations.register,
    )
