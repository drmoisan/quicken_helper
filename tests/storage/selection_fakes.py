"""Shared fakes for the storage selector tests (no file database, no server)."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import NoReturn

import sqlalchemy
from sqlalchemy import Engine

from quicken_helper.credentials.store import (
    DATABASE_PASSWORD_KEY,
    InMemoryCredentialStore,
)
from quicken_helper.settings.model import PostgresSettings
from quicken_helper.settings.store import InMemorySettingsFileSystem, SettingsStore
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.engines import create_memory_engine
from quicken_helper.storage.selection import StorageSelector

SETTINGS_PATH = Path("/synthetic/data/settings.json")
DATA_DIR = Path("/synthetic/data")
DB_SECRET = "synthetic-db-secret"  # noqa: S105 - test fixture data
FIXED_TIME = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)


def refuse_connection() -> NoReturn:
    """Simulate a server that refuses connections (a DBAPI error)."""
    raise sqlite3.OperationalError("connection refused")


def failing_engine() -> Engine:
    """Return an engine whose every connection attempt fails."""
    return sqlalchemy.create_engine("sqlite+pysqlite://", creator=refuse_connection)


class RecordingEngineFactory:
    """``EngineFactory`` fake returning in-memory or failing engines.

    Attributes:
        calls: ``("sqlite", path)`` or ``("postgres", (settings, password))`` per call.
        postgres_engines: Engines returned by successive ``postgres`` calls
            (a failing engine once exhausted).
        sqlite_engine: The engine returned by every ``sqlite`` call.
        on_call: Called at the start of each factory call (for lock tests).
    """

    def __init__(
        self,
        *,
        postgres_engines: list[Engine] | None = None,
        sqlite_engine: Engine | None = None,
        on_call: Callable[[], None] | None = None,
    ) -> None:
        """Configure the returned engines."""
        self.calls: list[tuple[str, object]] = []
        self.postgres_engines = list(postgres_engines or [])
        self.sqlite_engine = sqlite_engine or create_memory_engine()
        self.on_call = on_call

    def _notify(self) -> None:
        """Run the call hook when one is set."""
        if self.on_call is not None:
            self.on_call()

    def sqlite(self, path: Path) -> Engine:
        """Record the call and return the in-memory engine."""
        self._notify()
        self.calls.append(("sqlite", path))
        return self.sqlite_engine

    def postgres(self, settings: PostgresSettings, password: str) -> Engine:
        """Record the call and return the next configured engine."""
        self._notify()
        self.calls.append(("postgres", (settings, password)))
        if self.postgres_engines:
            return self.postgres_engines.pop(0)
        return failing_engine()


def make_selector(
    *,
    settings_document: dict[str, object] | None = None,
    password: str | None = DB_SECRET,
    credentials: InMemoryCredentialStore | None = None,
    factory: RecordingEngineFactory | None = None,
    ids: list[str] | None = None,
) -> tuple[
    StorageSelector, RecordingEngineFactory, SettingsStore, InMemorySettingsFileSystem
]:
    """Build a selector over in-memory settings, credentials, and engines.

    Args:
        settings_document: The settings file content, or ``None`` for no file.
        password: The vaulted database password, or ``None`` for none.
        credentials: A credential store to use instead of a fresh one.
        factory: An engine factory to use instead of a fresh one.
        ids: Identifiers returned by successive ``id_factory`` calls.

    Returns:
        tuple: The selector, the factory, the settings store, and its file system.
    """
    files: dict[Path, str] = {}
    if settings_document is not None:
        files[SETTINGS_PATH] = json.dumps(settings_document)
    file_system = InMemorySettingsFileSystem(files=files)
    settings = SettingsStore(path=SETTINGS_PATH, file_system=file_system)
    store = credentials or InMemoryCredentialStore()
    if password is not None and not store.unavailable:
        store.set(DATABASE_PASSWORD_KEY, password)
    engine_factory = factory or RecordingEngineFactory()
    pending_ids = list(ids or ["synthetic-id-1", "synthetic-id-2"])
    selector = StorageSelector(
        settings=settings,
        credentials=store,
        engines=engine_factory,
        registry=build_registry(),
        data_dir=DATA_DIR,
        clock=lambda: FIXED_TIME,
        id_factory=lambda: pending_ids.pop(0),
    )
    return selector, engine_factory, settings, file_system


POSTGRES_DOCUMENT: dict[str, object] = {
    "storage": {"engine": "postgres", "postgres": {"connect_timeout_seconds": 9}}
}
