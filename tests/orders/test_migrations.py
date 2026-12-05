"""Tests of ``quicken_helper.orders.migrations``."""

from __future__ import annotations

import ast
from pathlib import Path

from sqlalchemy import inspect

from quicken_helper.orders import migrations
from quicken_helper.storage.catalog import CORE_PACKAGE, build_registry
from quicken_helper.storage.database import Database
from quicken_helper.storage.migrations import MigrationRegistry, SchemaVersion

REPO_ROOT = Path(__file__).resolve().parents[2]

EXPECTED_UNIQUE = {
    "orders": {("retailer", "order_id")},
    "order_items": {("order_pk", "position")},
    "order_charges": {("order_pk", "position")},
    "order_refunds": {("order_pk", "position")},
    "order_matches": {
        ("transaction_key",),
        ("order_pk", "target_kind", "target_position"),
    },
    "order_match_reviews": {("order_pk", "target_kind", "target_position")},
    "order_match_rejections": {
        ("order_pk", "target_kind", "target_position", "transaction_key")
    },
}


def test_child3_migrations_are_registered() -> None:
    """``register`` adds the orders package version 1 after the core package."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(CORE_PACKAGE)

    # Act
    migrations.register(registry)

    # Assert
    assert SchemaVersion("quicken_helper.orders", 1) in registry.versions()
    assert [m.package for m in registry.ordered()] == ["quicken_helper.orders"]


def test_migrations_create_tables_and_unique_constraints(database: Database) -> None:
    """Every orders table and unique constraint exists after the migrations."""
    # Act
    with database.transaction() as connection:
        inspector = inspect(connection)
        tables = set(inspector.get_table_names())
        unique = {
            table: {
                tuple(constraint["column_names"])
                for constraint in inspector.get_unique_constraints(table)
            }
            for table in EXPECTED_UNIQUE
        }

    # Assert
    assert set(EXPECTED_UNIQUE) <= tables
    assert unique == EXPECTED_UNIQUE


def test_child3_migrations_are_in_build_registry() -> None:
    """The production registry holds the orders version and runs core first."""
    # Act
    registry = build_registry()

    # Assert
    assert SchemaVersion("quicken_helper.orders", 1) in registry.versions()
    assert registry.ordered()[0].schema_version == SchemaVersion(CORE_PACKAGE, 1)


def test_migrations_module_imports_only_storage_primitives() -> None:
    """The migrations module imports only the storage migrations and types modules."""
    # Arrange
    source = (REPO_ROOT / "quicken_helper/orders/migrations.py").read_text(
        encoding="utf-8"
    )

    # Act
    imported: set[str] = set()
    # Collect each project module the file imports.
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.add(node.module)
        elif isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)

    # Assert
    assert {name for name in imported if name.startswith("quicken_helper")} == {
        "quicken_helper.storage.migrations",
        "quicken_helper.storage.types",
    }
