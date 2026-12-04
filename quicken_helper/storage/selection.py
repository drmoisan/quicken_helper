"""Storage engine selection, probing, and identity checking.

``StorageSelector`` turns the ``storage.*`` settings into a ready ``Database``
(decision D1): SQLite when ``storage.engine`` is ``"sqlite"`` (the default),
PostgreSQL when it is ``"postgres"``. A probe connects, applies pending
migrations, and checks the storage identity. A configured PostgreSQL server
that cannot be reached puts storage in the ``unavailable`` state; SQLite is
never opened in its place and nothing prompts. While the last settings load
reports an invalid file, storage is ``unavailable`` with the detail
``settings file is invalid``: no engine is built and no setting is written, so
the invalid file stays unchanged. Probes are serialized by a lock,
run once per request (no retry loop), and are bounded by the configured
connect timeout.

Logging (logger ``quicken_helper.storage.selection``): each state transition at
INFO with the old and new state and the non-secret detail.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import TYPE_CHECKING, Literal

from sqlalchemy import String, column, insert, select, table
from sqlalchemy.exc import SQLAlchemyError

from quicken_helper.credentials.store import (
    DATABASE_PASSWORD_KEY,
    CredentialStore,
    CredentialStoreUnavailableError,
)
from quicken_helper.settings.paths import SQLITE_FILE_NAME
from quicken_helper.settings.store import SettingsIOError, SettingsStore
from quicken_helper.storage.database import Database
from quicken_helper.storage.errors import SchemaAheadError, StorageUnavailableError
from quicken_helper.storage.migrations import (
    MigrationRegistry,
    MigrationRunner,
    SchemaVersion,
)

if TYPE_CHECKING:
    from quicken_helper.settings.model import StorageSettings
    from quicken_helper.storage.engines import EngineFactory

LOGGER = logging.getLogger("quicken_helper.storage.selection")

StorageEngineName = Literal["sqlite", "postgres"]
StorageState = Literal[
    "ready", "not_initialized", "unavailable", "schema_ahead", "identity_mismatch"
]
CredentialStoreState = Literal["available", "unavailable"]

# A lightweight view of the core ``storage_identity`` table; the frozen DDL
# lives in the version 1 migration of ``catalog``.
_IDENTITY = table(
    "storage_identity",
    column("id", String),
    column("engine", String),
    column("created_at", String),
)


@dataclass(frozen=True)
class StorageStatus:
    """The observable storage status.

    Attributes:
        engine: The configured engine.
        state: The storage state.
        detail: A non-secret description of the cause, or ``None``.
        schema_versions: The applied migration versions.
        credential_store: Whether the credential store could be read.
    """

    engine: StorageEngineName
    state: StorageState
    detail: str | None
    schema_versions: tuple[SchemaVersion, ...]
    credential_store: CredentialStoreState


@dataclass(frozen=True)
class _ProbeResult:
    """The outcome of one probe: the status and, when ready, the database."""

    status: StorageStatus
    database: Database | None


class StorageSelector:
    """Selects, probes, and caches the storage database.

    Usage: build once per process; call ``status()`` for the cached status
    (probing on first use), ``status(refresh=True)`` to re-probe once,
    ``database()`` to obtain the ready ``Database``, and ``invalidate()`` after
    a settings update that changes ``storage.*``.

    Invariants: while ``storage.engine`` is ``"postgres"`` the engine factory's
    ``sqlite`` method is never called; while the settings source is
    ``"invalid_file"`` no engine factory method is called and no setting is
    written; ``detail`` never holds a secret; only one probe runs at a time.
    """

    def __init__(
        self,
        *,
        settings: SettingsStore,
        credentials: CredentialStore,
        engines: EngineFactory,
        registry: MigrationRegistry,
        data_dir: Path,
        clock: Callable[[], datetime],
        id_factory: Callable[[], str],
    ) -> None:
        """Create a selector; nothing is read or connected until the first probe.

        Args:
            settings: The settings store (read for ``storage.*``; written to
                save ``storage.database_id``).
            credentials: The credential store holding the database password.
            engines: The engine factory.
            registry: The migrations to apply on each probe.
            data_dir: The data directory of the default SQLite file.
            clock: The clock for migration rows and the identity row.
            id_factory: Returns a new database identifier.
        """
        self._settings = settings
        self._credentials = credentials
        self._engines = engines
        self._registry = registry
        self._data_dir = data_dir
        self._clock = clock
        self._id_factory = id_factory
        self._lock = Lock()
        self._status: StorageStatus | None = None
        self._database: Database | None = None

    def _configured_engine(self) -> StorageEngineName:
        """Return the configured engine name, ``"sqlite"`` when settings are unreadable."""
        try:
            return self._settings.current().storage.engine
        except SettingsIOError:
            return "sqlite"

    def cached_status(self) -> StorageStatus:
        """Return the last status without probing.

        Returns:
            StorageStatus: The cached status; ``not_initialized`` before the
            first probe.
        """
        if self._status is None:
            return StorageStatus(
                self._configured_engine(), "not_initialized", None, (), "available"
            )
        return self._status

    def status(self, *, refresh: bool = False) -> StorageStatus:
        """Return the status, probing once when none has run or ``refresh`` is true.

        Args:
            refresh: Re-probe even when a status is cached.

        Returns:
            StorageStatus: The current status.
        """
        with self._lock:
            if self._status is None or refresh:
                self._run_probe()
            return self.cached_status()

    def database(self) -> Database:
        """Return the ready database, re-probing once when storage is not ready.

        Returns:
            Database: The ready database.

        Raises:
            StorageUnavailableError: When the state is still not ``ready``
                after one re-probe.
        """
        with self._lock:
            if self._database is None:
                self._run_probe()
            if self._database is None:
                raise StorageUnavailableError(self.cached_status())
            return self._database

    def invalidate(self) -> None:
        """Dispose the current engine and reset the state to ``not_initialized``.

        Returns:
            None.
        """
        with self._lock:
            self._dispose()
            self._transition(None)

    def _dispose(self) -> None:
        """Dispose and forget the current database, if any."""
        if self._database is not None:
            self._database.dispose()
            self._database = None

    def _transition(self, status: StorageStatus | None) -> None:
        """Store ``status`` and log a state change at INFO.

        Args:
            status: The new status, or ``None`` for ``not_initialized``.
        """
        old = self._status.state if self._status is not None else "not_initialized"
        new = status.state if status is not None else "not_initialized"
        self._status = status
        if old != new:
            detail = status.detail if status is not None else None
            LOGGER.info("Storage state %s -> %s; detail=%s", old, new, detail)

    def _run_probe(self) -> None:
        """Run one probe and record its result (the caller holds the lock)."""
        self._dispose()
        result = self._probe()
        self._database = result.database
        self._transition(result.status)

    def _probe(self) -> _ProbeResult:
        """Connect, migrate, and check identity once.

        Returns:
            _ProbeResult: The status and, when ready, the database.
        """
        try:
            storage = self._settings.current().storage
        except SettingsIOError:
            return self._fail("sqlite", "unavailable", "settings file cannot be read")
        # An invalid file yields in-memory defaults that the file does not hold:
        # opening the default engine could switch away from the engine the file
        # names, and identity adoption would write those defaults over the file.
        # Storage therefore stays unavailable until a successful update replaces
        # the file; this check runs before any credential read or engine call.
        if self._settings.source() == "invalid_file":
            return self._fail("sqlite", "unavailable", "settings file is invalid")
        engine_name = storage.engine
        # The engine follows the setting only: a PostgreSQL failure never falls
        # back to SQLite, because that would split data across two engines.
        if engine_name == "postgres":
            try:
                password = self._credentials.get(DATABASE_PASSWORD_KEY)
            except CredentialStoreUnavailableError:
                return self._fail(
                    engine_name,
                    "unavailable",
                    "credential store is unavailable",
                    credential_store="unavailable",
                )
            if password is None:
                return self._fail(
                    engine_name,
                    "unavailable",
                    "database password is not in the credential store",
                )
            postgres = storage.postgres
            engine = self._engines.postgres(postgres, password)
            location = f"{postgres.host}:{postgres.port}"
        else:
            path = self._sqlite_path(storage)
            engine = self._engines.sqlite(path)
            location = str(path)
        return self._prepare(engine_name, Database(engine), location)

    def _sqlite_path(self, storage: StorageSettings) -> Path:
        """Return the configured SQLite path or the data-directory default.

        Args:
            storage: The storage settings.

        Returns:
            Path: The SQLite file path.
        """
        if storage.sqlite_path is not None:
            return Path(storage.sqlite_path)
        return self._data_dir / SQLITE_FILE_NAME

    def _prepare(
        self, engine_name: StorageEngineName, database: Database, location: str
    ) -> _ProbeResult:
        """Apply migrations and check identity on a new database.

        Args:
            engine_name: The configured engine.
            database: The database built for this probe.
            location: The non-secret server or file location for ``detail``.

        Returns:
            _ProbeResult: ``ready`` with the database, or a failure status
            (the database is disposed).
        """
        runner = MigrationRunner(clock=self._clock)
        try:
            runner.apply(database, self._registry)
            versions = runner.applied(database)
            identity_detail = self._check_identity(engine_name, database)
        except SchemaAheadError as error:
            database.dispose()
            return self._fail(engine_name, "schema_ahead", str(error))
        except SQLAlchemyError as error:
            database.dispose()
            return self._fail(
                engine_name,
                "unavailable",
                f"connection failed at {location} ({type(error).__name__})",
            )
        except SettingsIOError:
            database.dispose()
            return self._fail(
                engine_name, "unavailable", "settings file cannot be written"
            )
        if identity_detail is not None:
            database.dispose()
            return self._fail(
                engine_name, "identity_mismatch", identity_detail, versions=versions
            )
        return _ProbeResult(
            StorageStatus(engine_name, "ready", None, versions, "available"), database
        )

    def _check_identity(
        self, engine_name: StorageEngineName, database: Database
    ) -> str | None:
        """Check the storage identity; return a mismatch detail or ``None``.

        Args:
            engine_name: The configured engine.
            database: The migrated database.

        A ``null`` ``storage.database_id`` adopts the database identity,
        writing a new row from ``id_factory`` when the table is empty, and
        saves it to the setting. A set identifier must equal the row's
        identifier; otherwise nothing is written.

        Args:
            engine_name: The configured engine.
            database: The migrated database.

        Returns:
            str | None: ``None`` when the identity matches or was adopted;
            otherwise the non-secret mismatch detail.

        Raises:
            SettingsIOError: When the adopted identifier cannot be saved.
            SQLAlchemyError: When the identity table cannot be read or written.
        """
        expected = self._settings.current().storage.database_id
        with database.transaction() as connection:
            stored = connection.execute(select(_IDENTITY.c.id)).scalar_one_or_none()
            # A set identifier is checked, never written: an empty database or
            # a different row means the database was replaced or switched.
            if expected is not None:
                if stored is None:
                    return "database has no identity row but storage.database_id is set"
                if stored != expected:
                    return "database identity differs from storage.database_id"
                return None
            # No identifier is saved yet: adopt the existing row, or create one
            # on first initialization.
            if stored is None:
                stored = self._id_factory()
                connection.execute(
                    insert(_IDENTITY).values(
                        id=stored,
                        engine=engine_name,
                        created_at=self._clock().astimezone(UTC).isoformat(),
                    )
                )
        self._settings.update({"storage": {"database_id": stored}})
        return None

    @staticmethod
    def _fail(
        engine_name: StorageEngineName,
        state: StorageState,
        detail: str,
        *,
        credential_store: CredentialStoreState = "available",
        versions: tuple[SchemaVersion, ...] = (),
    ) -> _ProbeResult:
        """Return a non-ready probe result.

        Args:
            engine_name: The configured engine.
            state: The failure state.
            detail: The non-secret cause.
            credential_store: The credential store availability.
            versions: The applied versions, when known.

        Returns:
            _ProbeResult: The status without a database.
        """
        return _ProbeResult(
            StorageStatus(engine_name, state, detail, versions, credential_store),
            None,
        )


__all__ = [
    "StorageEngineName",
    "StorageSelector",
    "StorageState",
    "StorageStatus",
]
