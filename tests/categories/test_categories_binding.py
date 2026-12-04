"""Unit tests for quicken_helper.categories.binding and the package re-exports."""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass
from pathlib import Path

import pytest
from categories_support import DATA_DIR, MemoryFileStore, shipped_bytes
from sqlalchemy import Engine, create_engine, inspect
from sqlalchemy.pool import StaticPool

import quicken_helper.categories as categories
import quicken_helper.sidecar.foundation_services as foundation_services
from quicken_helper.categories import binding
from quicken_helper.categories.version_repository import VERSIONS_TABLE_NAME
from quicken_helper.categories.versions import DefinitionSource
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import create_memory_database
from quicken_helper.storage.migrations import MigrationRunner, SchemaVersion

REPO_ROOT = Path(__file__).resolve().parents[2]
CHILD1_PACKAGES = ("quicken_helper.settings", "quicken_helper.storage")


def _child1_imports(source: Path) -> list[str]:
    """Return the child-1 modules imported anywhere in ``source``.

    Args:
        source: A Python source file.

    Returns:
        The imported module names that start with a child-1 package.
    """
    tree = ast.parse(source.read_text(encoding="utf-8"))
    found: list[str] = []
    # Walk every import statement, including imports nested in functions.
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            found.append(node.module)
    return [name for name in found if name.startswith(CHILD1_PACKAGES)]


def test_only_binding_imports_child1_packages() -> None:
    """Only binding.py imports quicken_helper.settings or quicken_helper.storage."""
    # Arrange
    category_sources = sorted(
        (REPO_ROOT / "quicken_helper" / "categories").rglob("*.py")
    )
    sidecar_sources = sorted(
        (REPO_ROOT / "quicken_helper" / "sidecar").glob("*_categories.py")
    )

    # Act
    importers = {
        source.relative_to(REPO_ROOT).as_posix()
        for source in (*category_sources, *sidecar_sources)
        if _child1_imports(source)
    }

    # Assert
    assert len(category_sources) >= 12
    assert importers == {"quicken_helper/categories/binding.py"}


@dataclass
class _FakeDatabase:
    """A stand-in for the storage ``Database`` holding one engine."""

    engine: Engine


@dataclass
class _FakeSelector:
    """A stand-in for the storage selector returning one database."""

    ready: _FakeDatabase

    def database(self) -> _FakeDatabase:
        """Return the ready database."""
        return self.ready


@dataclass
class _FakeFoundation:
    """A stand-in for ``FoundationServices`` returning one selector."""

    ready: _FakeSelector

    def selector(self) -> _FakeSelector:
        """Return the selector."""
        return self.ready


def test_open_category_services_with_fake_providers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The wiring creates the table, copies the default, and records it."""
    # Arrange
    engine = create_engine("sqlite+pysqlite://", poolclass=StaticPool)
    files = MemoryFileStore()
    monkeypatch.setattr(binding, "provide_data_dir", lambda: DATA_DIR)
    monkeypatch.setattr(binding, "provide_engine", lambda: engine)
    monkeypatch.setattr(binding, "LocalFileStore", lambda: files)

    # Act
    services = binding.open_category_services()

    # Assert
    configuration = services.configuration
    assert VERSIONS_TABLE_NAME in inspect(engine).get_table_names()
    assert configuration.active.source is DefinitionSource.WORKING_COPY
    assert files.writes == [(DATA_DIR / "categories-definition.xml", shipped_bytes())]
    assert [v.content_hash for v in configuration.list_versions()] == [
        configuration.active.content_hash
    ]
    assert services.profile_store.profile_path == DATA_DIR / "family-profile.json"
    assert services.profile_store.load().validation.valid
    engine.dispose()


def test_provide_data_dir_uses_process_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """provide_data_dir resolves the directory from os.environ."""
    # Arrange
    seen: list[object] = []

    def fake_resolve(environ: object) -> Path:
        """Record the environment and return the fake directory."""
        seen.append(environ)
        return DATA_DIR

    monkeypatch.setattr(binding, "resolve_data_dir", fake_resolve)

    # Act
    result = binding.provide_data_dir()

    # Assert
    assert result == DATA_DIR
    assert seen == [os.environ]


def test_provide_engine_uses_storage_selector(monkeypatch: pytest.MonkeyPatch) -> None:
    """provide_engine returns the engine of the selector's ready database."""
    # Arrange
    engine = create_engine("sqlite+pysqlite://", poolclass=StaticPool)
    foundation = _FakeFoundation(_FakeSelector(_FakeDatabase(engine)))
    monkeypatch.setattr(foundation_services, "default_foundation", lambda: foundation)

    # Act
    result = binding.provide_engine()

    # Assert
    assert result is engine
    engine.dispose()


def test_read_shipped_default_reads_package_data() -> None:
    """The shipped-default reader returns the packaged XML bytes."""
    # Arrange / Act / Assert
    assert binding.read_shipped_default() == shipped_bytes()


def test_register_category_migrations_applies_with_core() -> None:
    """The provider registers a version that the storage runner applies."""
    # Arrange
    registry = build_registry()
    binding.register_category_migrations(registry)

    # Act
    database = create_memory_database(registry)
    applied = MigrationRunner(clock=lambda: binding.datetime(2025, 1, 1)).applied(
        database
    )

    # Assert
    assert SchemaVersion(binding.CATEGORIES_PACKAGE, 1) in applied
    assert VERSIONS_TABLE_NAME in inspect(database.engine).get_table_names()
    database.dispose()


def test_public_interface_exports() -> None:
    """Every spec Public Interfaces symbol is importable from the package."""
    # Arrange
    expected = {
        "BIRTHDAY_CATEGORY",
        "CHRISTMAS_CATEGORY",
        "Category",
        "CategoryGroup",
        "CategoryDefinition",
        "ValidationIssue",
        "ValidationResult",
        "DefinitionLoadResult",
        "load_definition",
        "serialize_definition",
        "compute_content_hash",
        "DefinitionSource",
        "ActiveDefinition",
        "ReloadOutcome",
        "CategoryConfiguration",
        "DefinitionIOError",
        "Gender",
        "MonthDay",
        "ChildProfile",
        "FamilyProfile",
        "validate_profile",
        "ProfileParseResult",
        "age_at",
        "LlmChild",
        "project_for_llm",
        "FamilyProfileStore",
        "ItemAttributes",
        "ReviewReason",
        "CategoryDecision",
        "ReviewFlag",
        "NoDecision",
        "DateRuleOutcome",
        "evaluate_date_rules",
        "TextFileStore",
        "VersionRecord",
        "CategoryVersionStore",
        "CategoryVersionRepository",
        "CATEGORY_MIGRATIONS",
        "CategoryMigration",
        "upgrade",
        "CategoryServices",
        "open_category_services",
    }

    # Act
    exported = set(categories.__all__)

    # Assert
    assert exported == expected
    assert all(hasattr(categories, name) for name in expected)
