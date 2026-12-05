"""Tests of ``quicken_helper.grocery.migrations``."""

from __future__ import annotations

import ast
from importlib import resources

from sqlalchemy import inspect

from quicken_helper.grocery import migrations
from quicken_helper.storage.catalog import (
    CORE_PACKAGE,
    MIGRATION_PROVIDERS,
    build_registry,
)
from quicken_helper.storage.database import Database, create_memory_database
from quicken_helper.storage.migrations import MigrationRegistry, SchemaVersion

GROCERY_TABLES = {
    "grocery_item_analysis",
    "grocery_transaction_summary",
    "grocery_price_cache",
    "grocery_judgment_cache",
    "grocery_corrections",
}


def _schema(database: Database) -> tuple[set[str], dict[str, list[str]]]:
    """Return the table names and the column names of the two order tables."""
    with database.transaction() as connection:
        inspector = inspect(connection)
        tables = set(inspector.get_table_names())
        # Read the column names of the order tables an adjacent package owns.
        columns = {
            table: [column["name"] for column in inspector.get_columns(table)]
            for table in ("orders", "order_items")
        }
    return tables, columns


def test_grocery_migrations_are_registered() -> None:
    """``register`` adds the grocery package version 1 after the core package."""
    # Arrange
    registry = MigrationRegistry()
    registry.register_package(CORE_PACKAGE)

    # Act
    migrations.register(registry)

    # Assert
    assert SchemaVersion("quicken_helper.grocery", 1) in registry.versions()
    assert [m.package for m in registry.ordered()] == ["quicken_helper.grocery"]


def test_grocery_migrations_are_in_build_registry() -> None:
    """The production registry holds the grocery version and runs core first."""
    # Act
    registry = build_registry()

    # Assert
    assert SchemaVersion("quicken_helper.grocery", 1) in registry.versions()
    assert registry.ordered()[0].schema_version == SchemaVersion(CORE_PACKAGE, 1)


def test_migrations_create_the_five_grocery_tables() -> None:
    """Applying the production registry creates the five grocery tables."""
    # Arrange / Act
    database = create_memory_database(build_registry())
    tables, _ = _schema(database)
    database.dispose()

    # Assert
    assert tuple(sorted(GROCERY_TABLES)) == tuple(sorted(migrations.TABLE_NAMES))
    assert GROCERY_TABLES <= tables


def test_grocery_migration_changes_no_other_table() -> None:
    """The grocery migration adds its five tables and alters no order table."""
    # Arrange
    without_grocery = MigrationRegistry()
    # Populate a registry from the three providers that precede the grocery one.
    for provider in MIGRATION_PROVIDERS[:3]:
        provider(without_grocery)

    # Act
    full = create_memory_database(build_registry())
    partial = create_memory_database(without_grocery)
    full_tables, full_columns = _schema(full)
    partial_tables, partial_columns = _schema(partial)
    full.dispose()
    partial.dispose()

    # Assert
    assert MIGRATION_PROVIDERS[3] is migrations.register
    assert full_tables - partial_tables == GROCERY_TABLES
    assert partial_tables - full_tables == set()
    assert full_columns == partial_columns
    assert "position" in full_columns["order_items"]


def test_grocery_migrations_module_imports_only_storage_primitives() -> None:
    """The migrations module imports only the storage migrations and types modules."""
    # Arrange
    source = (
        resources.files("quicken_helper.grocery")
        .joinpath("migrations.py")
        .read_text(encoding="utf-8")
    )

    # Act
    imported: set[str] = set()
    # Collect each module the file imports.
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
