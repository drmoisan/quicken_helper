"""Unit tests for quicken_helper.categories.binding and the package re-exports."""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass
from pathlib import Path

import pytest
from categories_support import DATA_DIR, MemoryFileStore, shipped_bytes
from sqlalchemy import Connection, Engine, create_engine, inspect
from sqlalchemy.pool import StaticPool

import quicken_helper.categories as categories
import quicken_helper.sidecar.foundation_services as foundation_services
import quicken_helper.storage.errors as storage_errors
from quicken_helper.categories import binding
from quicken_helper.categories.version_repository import VERSIONS_TABLE_NAME
from quicken_helper.categories.versions import DefinitionSource
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import create_memory_database
from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.storage.migrations import MigrationRunner, SchemaVersion
from quicken_helper.storage.selection import StorageStatus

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


def _unavailable() -> StorageUnavailableError:
    """Return a synthetic storage outage error."""
    return StorageUnavailableError(
        StorageStatus("postgres", "unavailable", "synthetic detail", (), "available")
    )


class _SwitchableEngine:
    """An engine provider whose engine can be replaced or made unavailable.

    Attributes:
        engine: The engine returned while ``available`` is true.
        available: Whether ``provide`` returns the engine or raises.
    """

    def __init__(self, engine: Engine) -> None:
        """Start available with ``engine``."""
        self.engine = engine
        self.available = True

    def provide(self) -> Engine:
        """Return the current engine or raise the synthetic outage."""
        # An unavailable provider behaves like the storage selector in an outage.
        if not self.available:
            raise _unavailable()
        return self.engine


def _patch_providers(
    monkeypatch: pytest.MonkeyPatch, provider: _SwitchableEngine
) -> MemoryFileStore:
    """Patch the binding providers with in-memory fakes and return the file store."""
    files = MemoryFileStore()
    monkeypatch.setattr(binding, "provide_data_dir", lambda: DATA_DIR)
    monkeypatch.setattr(binding, "provide_engine", provider.provide)
    monkeypatch.setattr(binding, "LocalFileStore", lambda: files)
    return files


def test_profile_store_available_while_storage_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The profile store works without storage; the configuration builds on recovery."""
    # Arrange
    engine = create_engine("sqlite+pysqlite://", poolclass=StaticPool)
    provider = _SwitchableEngine(engine)
    provider.available = False
    _patch_providers(monkeypatch, provider)

    # Act
    services = binding.open_category_services()
    profile = services.profile_store.load()
    with pytest.raises(StorageUnavailableError):
        _ = services.configuration
    provider.available = True
    configuration = services.configuration

    # Assert
    assert profile.validation.valid
    assert configuration.active.source is DefinitionSource.WORKING_COPY
    assert services.configuration is configuration
    engine.dispose()


def test_version_store_resolves_engine_per_operation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """After the provider switches engines, the version store reads and writes the new one."""
    # Arrange
    engine_a = create_engine("sqlite+pysqlite://", poolclass=StaticPool)
    engine_b = create_engine("sqlite+pysqlite://", poolclass=StaticPool)
    provider = _SwitchableEngine(engine_a)
    _patch_providers(monkeypatch, provider)
    configuration = binding.open_category_services().configuration
    provider.engine = engine_b

    # Act
    before_reload = configuration.list_versions()
    configuration.reload()
    after_reload = configuration.list_versions()

    # Assert
    assert before_reload == ()
    assert VERSIONS_TABLE_NAME in inspect(engine_b).get_table_names()
    assert [v.content_hash for v in after_reload] == [configuration.active.content_hash]
    engine_a.dispose()
    engine_b.dispose()


def test_version_store_upgrades_once_per_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Repeated version-store operations on one engine run ``upgrade`` once.

    The working copy starts invalid, so the initial load also reads ``latest``
    before falling back to the shipped default.
    """
    # Arrange
    engine = create_engine("sqlite+pysqlite://", poolclass=StaticPool)
    files = _patch_providers(monkeypatch, _SwitchableEngine(engine))
    files.files[DATA_DIR / "categories-definition.xml"] = b"<MECECategories>"
    real_upgrade = binding.upgrade
    upgrades: list[Connection] = []

    def counting_upgrade(connection: Connection) -> None:
        """Count the call and run the real upgrade."""
        upgrades.append(connection)
        real_upgrade(connection)

    monkeypatch.setattr(binding, "upgrade", counting_upgrade)
    configuration = binding.open_category_services().configuration

    # Act
    configuration.list_versions()
    configuration.reload()
    configuration.list_versions()

    # Assert
    assert configuration.active.source is DefinitionSource.SHIPPED_DEFAULT
    assert len(upgrades) == 1
    engine.dispose()


def test_storage_unavailable_error_reexported() -> None:
    """binding re-exports the storage outage type for the sidecar (D-B1)."""
    # Arrange / Act / Assert
    assert binding.StorageUnavailableError is storage_errors.StorageUnavailableError
    assert "StorageUnavailableError" in binding.__all__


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
