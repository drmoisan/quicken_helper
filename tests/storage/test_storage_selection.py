"""Tests for ``quicken_helper.storage.selection.StorageSelector`` (engine selection)."""

from __future__ import annotations

import logging
import threading
from datetime import UTC, datetime
from pathlib import Path
from types import TracebackType

import pytest
from selection_fakes import (
    DATA_DIR,
    DB_SECRET,
    POSTGRES_DOCUMENT,
    SETTINGS_PATH,
    RecordingEngineFactory,
    failing_engine,
    make_selector,
)
from sqlalchemy import Connection, text

from quicken_helper.credentials.store import InMemoryCredentialStore
from quicken_helper.settings.model import PostgresSettings
from quicken_helper.settings.store import InMemorySettingsFileSystem, SettingsStore
from quicken_helper.storage import selection
from quicken_helper.storage.catalog import CORE_PACKAGE, build_registry
from quicken_helper.storage.database import create_memory_database
from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.storage.migrations import Migration, SchemaVersion
from quicken_helper.storage.selection import StorageSelector, StorageStatus

LOGGER_NAME = "quicken_helper.storage.selection"


def test_cached_status_before_probe_is_not_initialized() -> None:
    """Before a probe the status is ``not_initialized`` and nothing is created."""
    # Arrange
    selector, factory, _, _ = make_selector(settings_document=POSTGRES_DOCUMENT)
    unreadable = InMemorySettingsFileSystem(
        files={SETTINGS_PATH: "{}"}, fail_reads=True
    )
    other = StorageSelector(
        settings=SettingsStore(path=SETTINGS_PATH, file_system=unreadable),
        credentials=InMemoryCredentialStore(),
        engines=RecordingEngineFactory(),
        registry=build_registry(),
        data_dir=DATA_DIR,
        clock=lambda: datetime(2026, 1, 1, tzinfo=UTC),
        id_factory=lambda: "synthetic-id",
    )

    # Act
    status = selector.cached_status()
    fallback = other.cached_status()

    # Assert
    assert status == StorageStatus("postgres", "not_initialized", None, (), "available")
    assert fallback.engine == "sqlite"
    assert factory.calls == []


def test_sqlite_default_opens_default_file_and_reports_ready() -> None:
    """The default engine opens the data-directory SQLite file and is ready."""
    # Arrange
    selector, factory, _, _ = make_selector()

    # Act
    status = selector.status()

    # Assert
    assert factory.calls == [("sqlite", DATA_DIR / "quicken_helper.sqlite3")]
    assert status.engine == "sqlite"
    assert status.state == "ready"
    assert status.detail is None
    # Applied versions are sorted by package name, so core version 1 is last.
    assert status.schema_versions == (
        SchemaVersion("quicken_helper.categorization", 1),
        SchemaVersion("quicken_helper.grocery", 1),
        SchemaVersion("quicken_helper.orders", 1),
        SchemaVersion("quicken_helper.orders.adapters", 1),
        SchemaVersion("quicken_helper.splits", 1),
        SchemaVersion(CORE_PACKAGE, 1),
    )
    assert status.credential_store == "available"
    assert selector.database() is selector.database()


def test_sqlite_uses_configured_path() -> None:
    """``storage.sqlite_path`` overrides the default file."""
    # Arrange
    document: dict[str, object] = {
        "storage": {"sqlite_path": "/synthetic/other.sqlite3"}
    }
    selector, factory, _, _ = make_selector(settings_document=document)

    # Act
    selector.status()

    # Assert
    assert factory.calls == [("sqlite", Path("/synthetic/other.sqlite3"))]


def test_postgres_connect_failure_reports_unavailable_without_sqlite() -> None:
    """A connect failure is ``unavailable``; SQLite is never requested."""
    # Arrange
    selector, factory, _, _ = make_selector(settings_document=POSTGRES_DOCUMENT)

    # Act
    status = selector.status()

    # Assert
    assert status.state == "unavailable"
    assert status.engine == "postgres"
    assert status.detail is not None
    assert "127.0.0.1:55432" in status.detail
    assert all(kind == "postgres" for kind, _ in factory.calls)
    assert factory.calls == [
        ("postgres", (PostgresSettings(connect_timeout_seconds=9), DB_SECRET))
    ]


def test_database_reprobes_once_then_raises() -> None:
    """``database()`` re-probes once and raises with the ``unavailable`` status."""
    # Arrange
    selector, factory, _, _ = make_selector(settings_document=POSTGRES_DOCUMENT)
    selector.status()

    # Act
    with pytest.raises(StorageUnavailableError) as caught:
        selector.database()

    # Assert
    assert caught.value.status.state == "unavailable"
    assert len(factory.calls) == 2


def test_status_refresh_reprobes_once() -> None:
    """``status(refresh=True)`` runs exactly one more probe."""
    # Arrange
    selector, factory, _, _ = make_selector(settings_document=POSTGRES_DOCUMENT)
    selector.status()

    # Act
    selector.status(refresh=True)

    # Assert
    assert len(factory.calls) == 2


def test_refresh_recovers_to_ready_after_server_returns() -> None:
    """After a failure, a refresh against a reachable server reports ``ready``."""
    # Arrange
    from quicken_helper.storage.engines import create_memory_engine

    factory = RecordingEngineFactory(
        postgres_engines=[failing_engine(), create_memory_engine()]
    )
    selector, _, _, _ = make_selector(
        settings_document=POSTGRES_DOCUMENT, factory=factory
    )
    first = selector.status()

    # Act
    second = selector.status(refresh=True)

    # Assert
    assert first.state == "unavailable"
    assert second.state == "ready"
    assert all(kind == "postgres" for kind, _ in factory.calls)


class RecordingLock:
    """A wrapper of a real lock that exposes whether it is held."""

    def __init__(self) -> None:
        """Wrap a new real lock."""
        self._lock = threading.Lock()

    def locked(self) -> bool:
        """Return whether the lock is held."""
        return self._lock.locked()

    def __enter__(self) -> bool:
        """Acquire the real lock."""
        return self._lock.acquire()

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Release the real lock."""
        self._lock.release()


def test_probe_is_serialized_by_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    """A second caller waits for the running probe and reuses its result."""
    # Arrange
    locks: list[RecordingLock] = []

    def make_lock() -> RecordingLock:
        """Create and remember the selector's lock."""
        lock = RecordingLock()
        locks.append(lock)
        return lock

    monkeypatch.setattr(selection, "Lock", make_lock)
    held: list[bool] = []
    results: list[StorageStatus] = []
    threads: list[threading.Thread] = []

    def on_call() -> None:
        """On the first factory call, record the lock state and start a racing caller."""
        # Only the first probe starts a racer; a second probe would mean the lock failed.
        if held:
            return
        held.append(locks[0].locked())
        racer = threading.Thread(target=lambda: results.append(selector.status()))
        threads.append(racer)
        racer.start()

    factory = RecordingEngineFactory(on_call=on_call)
    selector, _, _, _ = make_selector(factory=factory)

    # Act
    status = selector.status()
    threads[0].join()

    # Assert
    assert held == [True]
    assert len(factory.calls) == 1
    assert results == [status]


def test_state_transitions_are_logged_without_secret(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Each transition logs one INFO record; none holds the password."""
    # Arrange
    from quicken_helper.storage.engines import create_memory_engine

    factory = RecordingEngineFactory(
        postgres_engines=[failing_engine(), create_memory_engine()]
    )
    selector, _, _, _ = make_selector(
        settings_document=POSTGRES_DOCUMENT, factory=factory
    )
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)

    # Act
    selector.status()
    selector.status(refresh=True)

    # Assert
    # Keep only the selector's records.
    records = [r for r in caplog.records if r.name == LOGGER_NAME]
    assert [r.levelno for r in records] == [logging.INFO, logging.INFO]
    assert "not_initialized -> unavailable" in records[0].getMessage()
    assert "unavailable -> ready" in records[1].getMessage()
    assert DB_SECRET not in caplog.text


def test_status_without_refresh_uses_cache() -> None:
    """A second ``status()`` returns the cached status without a probe."""
    # Arrange
    selector, factory, _, _ = make_selector()
    first = selector.status()

    # Act
    second = selector.status()

    # Assert
    assert second is first
    assert len(factory.calls) == 1


def test_missing_database_password_reports_unavailable() -> None:
    """No vaulted password yields ``unavailable`` naming the cause."""
    # Arrange
    selector, factory, _, _ = make_selector(
        settings_document=POSTGRES_DOCUMENT, password=None
    )

    # Act
    status = selector.status()

    # Assert
    assert status.state == "unavailable"
    assert status.detail == "database password is not in the credential store"
    assert status.credential_store == "available"
    assert factory.calls == []


def test_credential_store_unavailable_reports_unavailable() -> None:
    """An unreachable vault yields ``unavailable`` and ``credential_store`` unavailable."""
    # Arrange
    selector, factory, _, _ = make_selector(
        settings_document=POSTGRES_DOCUMENT,
        credentials=InMemoryCredentialStore(unavailable=True),
    )

    # Act
    status = selector.status()

    # Assert
    assert status.state == "unavailable"
    assert status.detail == "credential store is unavailable"
    assert status.credential_store == "unavailable"
    assert factory.calls == []


def test_unreadable_settings_report_unavailable() -> None:
    """A settings file that cannot be read yields ``unavailable`` without an engine."""
    # Arrange
    selector, factory, _, file_system = make_selector(settings_document={})
    file_system.fail_reads = True

    # Act
    status = selector.status()

    # Assert
    assert status.state == "unavailable"
    assert status.detail == "settings file cannot be read"
    assert factory.calls == []


def test_schema_ahead_reports_state(monkeypatch: pytest.MonkeyPatch) -> None:
    """A database newer than the registry reports ``schema_ahead``."""

    # Arrange
    def upgrade(connection: Connection) -> None:
        """Create a synthetic future table."""
        connection.execute(text("CREATE TABLE future_table (id INTEGER)"))

    newer = build_registry()
    newer.register_package("quicken_helper.future")
    newer.register(Migration("quicken_helper.future", 1, "future", upgrade))
    ahead = create_memory_database(newer)
    # Keep the in-memory database across the selector's dispose, as a file would.
    monkeypatch.setattr(ahead.engine, "dispose", lambda: None)
    factory = RecordingEngineFactory(sqlite_engine=ahead.engine)
    selector, _, _, _ = make_selector(factory=factory)

    # Act
    status = selector.status()

    # Assert
    assert status.state == "schema_ahead"
    assert status.detail is not None
    assert "quicken_helper.future v1" in status.detail
    with pytest.raises(StorageUnavailableError):
        selector.database()


def test_invalidate_disposes_and_resets(monkeypatch: pytest.MonkeyPatch) -> None:
    """``invalidate`` disposes the engine and resets to ``not_initialized``."""
    # Arrange
    selector, factory, _, _ = make_selector()
    selector.status()
    disposed: list[bool] = []
    monkeypatch.setattr(factory.sqlite_engine, "dispose", lambda: disposed.append(True))

    # Act
    selector.invalidate()

    # Assert
    assert disposed == [True]
    assert selector.cached_status().state == "not_initialized"
    selector.status()
    assert len(factory.calls) == 2


def test_status_detail_contains_no_secret() -> None:
    """No status detail of any failure path holds the password."""
    # Arrange
    scenarios = [
        make_selector(settings_document=POSTGRES_DOCUMENT)[0],
        make_selector(settings_document=POSTGRES_DOCUMENT, password=None)[0],
        make_selector(
            settings_document=POSTGRES_DOCUMENT,
            credentials=InMemoryCredentialStore(unavailable=True),
        )[0],
    ]

    # Act
    # Probe every scenario and collect its detail text.
    details = [str(selector.status().detail) for selector in scenarios]

    # Assert
    assert all(DB_SECRET not in detail for detail in details)
