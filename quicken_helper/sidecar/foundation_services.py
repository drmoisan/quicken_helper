"""Lazily built settings, credential, and storage services of the sidecar.

``FoundationServices`` owns the settings store, the credential store, and the
storage selector. Nothing is built at import time or during the handshake; each
object is built on the first call that needs it, so a sidecar that never calls
``settings.*`` or ``storage.*`` never reads the settings file, opens the
credential vault, or connects a database.

The module-level ``default_read_settings``, ``default_update_settings``, and
``default_storage_status`` are the production defaults of the matching
``SidecarServices`` fields; they delegate to the cached ``default_foundation()``.
``storage_error_to_rpc`` maps a storage outage to -32002 so that downstream
handlers flag work instead of prompting.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4

from quicken_helper.credentials.policy import apply_retailer_password_policy
from quicken_helper.settings.paths import SETTINGS_FILE_NAME, resolve_data_dir
from quicken_helper.settings.store import (
    LocalSettingsFileSystem,
    SettingsFileSystem,
    SettingsSnapshot,
    SettingsStore,
)
from quicken_helper.sidecar.framing import INVALID_STATE, RpcError

if TYPE_CHECKING:
    from quicken_helper.credentials.keyring_store import KeyringApi
    from quicken_helper.credentials.store import CredentialStore
    from quicken_helper.storage.engines import EngineFactory
    from quicken_helper.storage.errors import StorageUnavailableError
    from quicken_helper.storage.selection import StorageSelector, StorageStatus

LOGGER = logging.getLogger("quicken_helper.sidecar.foundation_services")


class FoundationServices:
    """Builds and serves the settings store, credential store, and selector.

    Usage: build once per process with the environment and factories; the
    sidecar calls ``read_settings``, ``update_settings``, and
    ``storage_status`` through ``SidecarServices``.

    Invariants: each collaborator is built at most once and only on first use;
    the data directory is resolved on first use from the injected environment.

    Side effects: reads and writes the settings file; may open the credential
    vault and connect a database on first use.
    """

    def __init__(
        self,
        *,
        environ: Mapping[str, str],
        credential_api_factory: Callable[[], KeyringApi],
        engines: EngineFactory,
        clock: Callable[[], datetime],
        id_factory: Callable[[], str],
        file_system: SettingsFileSystem,
    ) -> None:
        """Store the dependencies; nothing is built here.

        Args:
            environ: The environment used to resolve the data directory.
            credential_api_factory: Returns the keyring API on first use.
            engines: The engine factory of the storage selector.
            clock: The clock for migration and identity rows.
            id_factory: Returns a new database identifier.
            file_system: The settings file system adapter.
        """
        self._environ = environ
        self._credential_api_factory = credential_api_factory
        self._engines = engines
        self._clock = clock
        self._id_factory = id_factory
        self._file_system = file_system
        self._data_dir: Path | None = None
        self._settings: SettingsStore | None = None
        self._credentials: CredentialStore | None = None
        self._selector: StorageSelector | None = None

    def _resolved_data_dir(self) -> Path:
        """Return the data directory, resolving it on first use."""
        if self._data_dir is None:
            self._data_dir = resolve_data_dir(self._environ)
        return self._data_dir

    def settings_store(self) -> SettingsStore:
        """Return the settings store, building it on first use.

        Returns:
            SettingsStore: The store of ``<data dir>/settings.json``.
        """
        if self._settings is None:
            self._settings = SettingsStore(
                path=self._resolved_data_dir() / SETTINGS_FILE_NAME,
                file_system=self._file_system,
            )
        return self._settings

    def credential_store(self) -> CredentialStore:
        """Return the credential store, building it on first use.

        Returns:
            CredentialStore: The keyring-backed store.
        """
        if self._credentials is None:
            from quicken_helper.credentials.keyring_store import (
                KeyringCredentialStore,
            )

            self._credentials = KeyringCredentialStore(self._credential_api_factory())
        return self._credentials

    def selector(self) -> StorageSelector:
        """Return the storage selector, building it on first use.

        Returns:
            StorageSelector: The selector over the settings and credential stores.
        """
        if self._selector is None:
            from quicken_helper.storage.catalog import build_registry
            from quicken_helper.storage.selection import StorageSelector

            self._selector = StorageSelector(
                settings=self.settings_store(),
                credentials=self.credential_store(),
                engines=self._engines,
                registry=build_registry(),
                data_dir=self._resolved_data_dir(),
                clock=self._clock,
                id_factory=self._id_factory,
            )
        return self._selector

    def read_settings(self) -> SettingsSnapshot:
        """Read and validate the settings file.

        Returns:
            SettingsSnapshot: The effective settings, their source, and errors.

        Raises:
            SettingsIOError: When the file exists but cannot be read.
        """
        return self.settings_store().load()

    def update_settings(self, changes: Mapping[str, object]) -> SettingsSnapshot:
        """Apply a partial change set, the retailer password policy, and invalidation.

        A built selector is invalidated when the update changes ``storage.*``
        or when the settings before the update came from an invalid file, so
        a status cached for the invalid file is not reported once the file is
        replaced.

        Args:
            changes: The partial settings document.

        Returns:
            SettingsSnapshot: The updated settings.

        Raises:
            SettingsValidationError: When the merged settings are invalid.
            SettingsIOError: When the write fails.
        """
        store = self.settings_store()
        previous = store.current()
        was_invalid_file = store.source() == "invalid_file"
        snapshot = store.update(changes)
        apply_retailer_password_policy(
            self.credential_store(), previous, snapshot.settings
        )
        # A storage change can alter the engine, path, server, or identity, and
        # a replaced invalid file ends the "settings file is invalid" state, so
        # both reset the selector; other changes keep the current database open.
        storage_changed = previous.storage != snapshot.settings.storage
        if self._selector is not None and (storage_changed or was_invalid_file):
            self._selector.invalidate()
        return snapshot

    def storage_status(self, refresh: bool) -> StorageStatus:
        """Return the storage status, re-probing once when ``refresh`` is true.

        Args:
            refresh: Re-probe even when a status is cached.

        Returns:
            StorageStatus: The current status.
        """
        return self.selector().status(refresh=refresh)


def _new_database_id() -> str:
    """Return a new random database identifier."""
    return str(uuid4())


def _utc_now() -> datetime:
    """Return the current UTC time."""
    return datetime.now(UTC)


@cache
def default_foundation() -> FoundationServices:
    """Return the process-wide production ``FoundationServices`` (built once).

    Returns:
        FoundationServices: Services wired to the environment, the Windows
        credential vault, the default engine factory, and the local file system.
    """
    from quicken_helper.credentials.keyring_store import default_keyring_api
    from quicken_helper.storage.engines import DefaultEngineFactory

    return FoundationServices(
        environ=os.environ,
        credential_api_factory=default_keyring_api,
        engines=DefaultEngineFactory(),
        clock=_utc_now,
        id_factory=_new_database_id,
        file_system=LocalSettingsFileSystem(),
    )


def default_read_settings() -> SettingsSnapshot:
    """Read the settings through ``default_foundation()``."""
    return default_foundation().read_settings()


def default_update_settings(changes: Mapping[str, object]) -> SettingsSnapshot:
    """Update the settings through ``default_foundation()``."""
    return default_foundation().update_settings(changes)


def default_storage_status(refresh: bool) -> StorageStatus:
    """Return the storage status through ``default_foundation()``."""
    return default_foundation().storage_status(refresh)


def storage_error_to_rpc(error: StorageUnavailableError) -> RpcError:
    """Map a storage outage to -32002 ``invalid_state`` with ``required`` ``storage``.

    The storage state is logged at INFO; the client reads it with
    ``storage.status``.

    Args:
        error: The storage error carrying the non-ready status.

    Returns:
        RpcError: The -32002 error.
    """
    LOGGER.info("Storage is not ready; state=%s", error.status.state)
    return RpcError(INVALID_STATE, data={"required": "storage"})


__all__ = [
    "FoundationServices",
    "default_foundation",
    "default_read_settings",
    "default_storage_status",
    "default_update_settings",
    "storage_error_to_rpc",
]
