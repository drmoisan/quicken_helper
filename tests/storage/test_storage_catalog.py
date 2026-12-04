"""Tests for ``quicken_helper.storage.catalog``."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import inspect

from quicken_helper.storage import catalog
from quicken_helper.storage.catalog import (
    CORE_PACKAGE,
    MIGRATION_PROVIDERS,
    build_registry,
)
from quicken_helper.storage.database import create_memory_database
from quicken_helper.storage.migrations import SchemaVersion


def test_build_registry_registers_core_v1() -> None:
    """The registry holds exactly the core package version 1."""
    # Arrange / Act
    registry = build_registry()

    # Assert
    assert CORE_PACKAGE == "quicken_helper.storage"
    assert registry.versions() == frozenset({SchemaVersion(CORE_PACKAGE, 1)})
    assert [m.description for m in registry.ordered()] == ["create storage_identity"]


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
    """The provider list is a tuple holding only the core ``register``."""
    # Arrange / Act
    providers = MIGRATION_PROVIDERS

    # Assert
    assert isinstance(providers, tuple)
    assert providers == (catalog.register,)
