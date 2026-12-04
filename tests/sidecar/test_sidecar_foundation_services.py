"""Tests for ``quicken_helper.sidecar.foundation_services`` (lazy foundation wiring)."""

from __future__ import annotations

import ast
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sidecar_harness import make_handler_context
from sqlalchemy import Engine

from quicken_helper.credentials import keyring_store
from quicken_helper.credentials.store import retailer_password_key
from quicken_helper.settings.model import PostgresSettings
from quicken_helper.settings.store import InMemorySettingsFileSystem, SettingsSnapshot
from quicken_helper.sidecar import foundation_services
from quicken_helper.sidecar.context import SidecarServices
from quicken_helper.sidecar.foundation_services import (
    FoundationServices,
    default_foundation,
    default_read_settings,
    default_storage_status,
    default_update_settings,
    storage_error_to_rpc,
)
from quicken_helper.sidecar.framing import INVALID_STATE
from quicken_helper.sidecar.handlers_settings import handle_storage_status
from quicken_helper.storage import engines as storage_engines
from quicken_helper.storage.engines import create_memory_engine
from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.storage.selection import StorageStatus

DATA_DIR = Path("/synthetic/data")
SETTINGS_PATH = DATA_DIR / "settings.json"
ENVIRON = {"QUICKEN_HELPER_DATA_DIR": str(DATA_DIR)}
RETAILER_SECRET = "synthetic-retailer-secret"  # noqa: S105 - test fixture data
FIXED_TIME = datetime(2026, 1, 2, tzinfo=UTC)


class FakeKeyringApi:
    """In-memory ``KeyringApi`` fake.

    Attributes:
        secrets: The stored secrets by ``(service, username)``.
    """

    def __init__(self) -> None:
        """Start with no secrets."""
        self.secrets: dict[tuple[str, str], str] = {}

    def get_password(self, service_name: str, username: str) -> str | None:
        """Return the stored secret or ``None``."""
        return self.secrets.get((service_name, username))

    def set_password(self, service_name: str, username: str, password: str) -> None:
        """Store a secret."""
        self.secrets[(service_name, username)] = password

    def delete_password(self, service_name: str, username: str) -> None:
        """Remove a secret."""
        del self.secrets[(service_name, username)]


class FakeEngines:
    """``EngineFactory`` fake returning one in-memory engine.

    Attributes:
        calls: The paths passed to ``sqlite``.
        engine: The engine returned by every call.
    """

    def __init__(self) -> None:
        """Create the shared in-memory engine."""
        self.calls: list[Path] = []
        self.engine = create_memory_engine()

    def sqlite(self, path: Path) -> Engine:
        """Record the call and return the in-memory engine."""
        self.calls.append(path)
        return self.engine

    def postgres(self, settings: PostgresSettings, password: str) -> Engine:
        """Fail: these tests configure SQLite only."""
        raise AssertionError(f"unexpected postgres engine for {settings.host}")


class Harness:
    """A ``FoundationServices`` over fakes plus the fakes themselves.

    Attributes:
        api: The keyring fake.
        api_requests: One entry per credential API factory call.
        engines: The engine factory fake.
        file_system: The settings file system fake.
        services: The services under test.
    """

    def __init__(self, document: dict[str, object] | None = None) -> None:
        """Build the services with an optional settings file."""
        self.api = FakeKeyringApi()
        self.api_requests: list[bool] = []
        self.engines = FakeEngines()
        files: dict[Path, str] = {}
        if document is not None:
            files[SETTINGS_PATH] = json.dumps(document)
        self.file_system = InMemorySettingsFileSystem(files=files)
        self.services = FoundationServices(
            environ=ENVIRON,
            credential_api_factory=self._api,
            engines=self.engines,
            clock=lambda: FIXED_TIME,
            id_factory=lambda: "synthetic-database-id",
            file_system=self.file_system,
        )

    def _api(self) -> FakeKeyringApi:
        """Record the factory call and return the keyring fake."""
        self.api_requests.append(True)
        return self.api


def test_nothing_built_until_first_call() -> None:
    """Construction reads no file, opens no vault, and builds no engine."""
    # Arrange / Act
    harness = Harness({"storage": {}})

    # Assert
    assert harness.api_requests == []
    assert harness.file_system.reads == []
    assert harness.engines.calls == []


def test_read_settings_builds_store_once() -> None:
    """``read_settings`` builds one store and reloads the file on each call."""
    # Arrange
    harness = Harness({"grocery": {"analysis_enabled": False}})

    # Act
    first = harness.services.read_settings()
    second = harness.services.read_settings()

    # Assert
    assert harness.services.settings_store() is harness.services.settings_store()
    assert harness.services.settings_store().path == SETTINGS_PATH
    assert first.source == second.source == "file"
    assert first.settings.grocery.analysis_enabled is False
    assert harness.file_system.reads == [SETTINGS_PATH, SETTINGS_PATH]
    assert harness.api_requests == []


def test_update_settings_invalidates_selector_on_storage_change() -> None:
    """A change of a ``storage`` key resets the selector to ``not_initialized``."""
    # Arrange
    harness = Harness()
    assert harness.services.storage_status(False).state == "ready"

    # Act
    harness.services.update_settings({"storage": {"sqlite_path": "/synthetic/b.db"}})

    # Assert
    assert harness.services.selector().cached_status().state == "not_initialized"


def test_update_settings_keeps_selector_for_other_changes() -> None:
    """A change outside ``storage`` keeps the current database."""
    # Arrange
    harness = Harness()
    assert harness.services.storage_status(False).state == "ready"

    # Act
    harness.services.update_settings({"grocery": {"analysis_enabled": False}})

    # Assert
    assert harness.services.selector().cached_status().state == "ready"
    assert len(harness.engines.calls) == 1


def test_update_settings_applies_retailer_password_policy() -> None:
    """Turning ``store_password`` off deletes that retailer's stored password."""
    # Arrange
    harness = Harness({"retailers": {"amazon": {"store_password": True}}})
    key = retailer_password_key("amazon")
    harness.api.secrets[(key.service, key.username)] = RETAILER_SECRET

    # Act
    snapshot = harness.services.update_settings(
        {"retailers": {"amazon": {"store_password": False}}}
    )

    # Assert
    assert snapshot.settings.retailers.amazon.store_password is False
    assert harness.api.secrets == {}


def test_storage_status_passes_refresh() -> None:
    """``storage_status(True)`` re-probes; ``storage_status(False)`` uses the cache."""
    # Arrange
    harness = Harness()

    # Act
    harness.services.storage_status(False)
    harness.services.storage_status(False)
    harness.services.storage_status(True)

    # Assert
    assert harness.engines.calls == [DATA_DIR / "quicken_helper.sqlite3"] * 2


INVALID_POSTGRES_DOCUMENT: dict[str, object] = {
    "storage": {"engine": "postgres", "postgres": {"port": 70000}}
}


def test_storage_status_reports_invalid_settings_file_through_handler() -> None:
    """``storage.status`` reports an invalid file without an engine or a write."""
    # Arrange
    harness = Harness(INVALID_POSTGRES_DOCUMENT)
    original = harness.file_system.files[SETTINGS_PATH]
    services = SidecarServices(
        read_settings=harness.services.read_settings,
        update_settings=harness.services.update_settings,
        storage_status=harness.services.storage_status,
    )
    context, _ = make_handler_context(services)

    # Act
    result = handle_storage_status(context, {})

    # Assert
    assert result == {
        "engine": "sqlite",
        "state": "unavailable",
        "detail": "settings file is invalid",
        "schema_versions": [],
        "credential_store": "available",
    }
    assert harness.engines.calls == []
    assert harness.file_system.writes == []
    assert harness.file_system.files[SETTINGS_PATH] == original


def test_update_settings_after_invalid_file_invalidates_selector() -> None:
    """A successful update over an invalid file resets the cached status."""
    # Arrange
    harness = Harness(INVALID_POSTGRES_DOCUMENT)
    assert harness.services.storage_status(False).state == "unavailable"

    # Act
    harness.services.update_settings({"grocery": {"analysis_enabled": False}})

    # Assert
    assert harness.services.selector().cached_status().state == "not_initialized"
    assert harness.services.storage_status(False).state == "ready"
    assert harness.engines.calls == [DATA_DIR / "quicken_helper.sqlite3"]


def test_storage_error_to_rpc_returns_invalid_state_storage() -> None:
    """A storage outage maps to -32002 with ``required`` ``storage``."""
    # Arrange
    error = StorageUnavailableError(
        StorageStatus("postgres", "unavailable", "synthetic detail", (), "available")
    )

    # Act
    rpc_error = storage_error_to_rpc(error)

    # Assert
    assert rpc_error.code == INVALID_STATE
    assert rpc_error.message == "invalid_state"
    assert rpc_error.data == {"required": "storage"}


class RecordingFoundation:
    """Stand-in for ``default_foundation()`` that records the delegated calls.

    Attributes:
        calls: ``(method, argument)`` per call.
        snapshot: The snapshot returned by the settings methods.
        status: The status returned by ``storage_status``.
    """

    def __init__(self) -> None:
        """Prepare the canned results."""
        self.calls: list[tuple[str, object]] = []
        self.snapshot = Harness().services.read_settings()
        self.status = StorageStatus("sqlite", "ready", None, (), "available")

    def read_settings(self) -> SettingsSnapshot:
        """Record and return the snapshot."""
        self.calls.append(("read_settings", None))
        return self.snapshot

    def update_settings(self, changes: dict[str, object]) -> SettingsSnapshot:
        """Record and return the snapshot."""
        self.calls.append(("update_settings", changes))
        return self.snapshot

    def storage_status(self, refresh: bool) -> StorageStatus:
        """Record and return the status."""
        self.calls.append(("storage_status", refresh))
        return self.status


def test_default_functions_delegate_to_default_foundation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each module-level default forwards to ``default_foundation()``."""
    # Arrange
    fake = RecordingFoundation()
    monkeypatch.setattr(foundation_services, "default_foundation", lambda: fake)
    changes: dict[str, object] = {"grocery": {"analysis_enabled": False}}

    # Act
    read = default_read_settings()
    updated = default_update_settings(changes)
    status = default_storage_status(True)

    # Assert
    assert (read, updated, status) == (fake.snapshot, fake.snapshot, fake.status)
    assert fake.calls == [
        ("read_settings", None),
        ("update_settings", changes),
        ("storage_status", True),
    ]


def test_default_foundation_wires_production_adapters_lazily(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``default_foundation`` is cached and requests no vault until first use."""
    # Arrange
    vault_requests: list[bool] = []
    api = FakeKeyringApi()

    def fake_api(*, is_windows: bool | None = None) -> FakeKeyringApi:
        """Record the request and return the fake."""
        vault_requests.append(is_windows is None)
        return api

    engines = FakeEngines()
    monkeypatch.setattr(keyring_store, "default_keyring_api", fake_api)
    monkeypatch.setattr(storage_engines, "DefaultEngineFactory", lambda: engines)
    monkeypatch.setenv("QUICKEN_HELPER_DATA_DIR", str(DATA_DIR))
    default_foundation.cache_clear()

    # Act
    try:
        first = default_foundation()
        second = default_foundation()
        requests_before_use = list(vault_requests)
        credential_store = first.credential_store()
    finally:
        default_foundation.cache_clear()

    # Assert
    assert first is second
    assert requests_before_use == []
    assert vault_requests == [True]
    assert credential_store.get(retailer_password_key("amazon")) is None
    assert first.settings_store().path == SETTINGS_PATH


def _module_level_imports(path: Path) -> set[str]:
    """Return the modules imported outside functions and classes of a file.

    Args:
        path: The Python source file.

    Returns:
        set[str]: The imported module names.
    """
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    pending: list[ast.stmt] = list(tree.body)
    # Walk the module body and nested blocks, skipping function and class bodies.
    while pending:
        node = pending.pop()
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            names.add(node.module)
        elif isinstance(node, ast.If | ast.Try | ast.With):
            # Keep only the nested statements of the block.
            pending.extend(
                child
                for child in ast.iter_child_nodes(node)
                if isinstance(child, ast.stmt)
            )
    return names


def test_foundation_modules_defer_keyring_and_psycopg_imports() -> None:
    """No foundation module imports ``keyring`` or ``psycopg`` at module level."""
    # Arrange
    module_path = Path(foundation_services.__file__)
    package_root = module_path.parents[1]
    files = [module_path]
    # Gather every Python file of the three foundation packages.
    for package in ("storage", "settings", "credentials"):
        files.extend(sorted((package_root / package).glob("*.py")))

    # Act
    offending = {
        f"{path.name}: {name}"
        for path in files
        for name in _module_level_imports(path)
        if name.split(".")[0] in {"keyring", "psycopg"}
    }

    # Assert
    assert len(files) > 10
    assert offending == set()
