"""Production wiring of the categories package to the child-1 foundation.

This is the only categories module that imports ``quicken_helper.settings`` or
``quicken_helper.storage`` (AC-40). It binds the assumptions recorded in the
child-1 binding evidence:

- A1, data directory: ``quicken_helper.settings.paths.resolve_data_dir``.
- A2, engine: the process-wide storage selector's ready ``Database.engine``.
- A3, migrations: ``register_category_migrations`` registers the categories
  package with a ``MigrationRegistry``; the version store runs the idempotent
  ``upgrade`` directly, because the selector's registry comes from
  ``quicken_helper.storage.catalog`` and a recorded version that registry lacks
  would make the next probe report ``schema_ahead``.

The family profile store needs no storage, so ``open_category_services`` builds
it without touching storage; the definition configuration is built on first
use and resolves the engine per version-store operation. ``StorageUnavailableError``
is re-exported so the sidecar can name it without importing child-1 packages.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from functools import partial
from importlib.resources import files
from typing import TYPE_CHECKING, Final

from quicken_helper.categories.file_store import LocalFileStore
from quicken_helper.categories.profile_store import FamilyProfileStore
from quicken_helper.categories.version_repository import (
    CATEGORY_MIGRATIONS,
    CategoryMigration,
    CategoryVersionRepository,
    upgrade,
)
from quicken_helper.categories.working_copy import CategoryConfiguration
from quicken_helper.settings.paths import resolve_data_dir
from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.storage.migrations import (
    CORE_PACKAGE,
    Migration,
    MigrationRegistry,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from sqlalchemy import Connection, Engine

    from quicken_helper.categories.versions import VersionRecord

CATEGORIES_PACKAGE: Final[str] = "quicken_helper.categories"
SHIPPED_DEFAULT_RESOURCE: Final[str] = "data/categories-definition.xml"


class CategoryServices:
    """The categories services of one process.

    The profile store is available as soon as the services exist, because it
    needs only the data directory. The definition configuration depends on
    storage, so it is built on the first access of ``configuration``; a build
    that raises caches nothing, and the next access retries the build.

    Attributes:
        profile_store: The family profile store, set at construction.
    """

    __slots__ = ("_configuration", "_open_configuration", "profile_store")

    def __init__(
        self,
        *,
        profile_store: FamilyProfileStore,
        open_configuration: Callable[[], CategoryConfiguration],
    ) -> None:
        """Store the profile store and the configuration builder.

        Args:
            profile_store: The family profile store.
            open_configuration: Builds the definition configuration; may raise
                ``StorageUnavailableError`` or ``DefinitionIOError``.
        """
        self.profile_store = profile_store
        self._open_configuration = open_configuration
        self._configuration: CategoryConfiguration | None = None

    @property
    def configuration(self) -> CategoryConfiguration:
        """Return the definition configuration, building it on first access.

        Returns:
            The keep-last-valid definition state machine.

        Raises:
            StorageUnavailableError: When storage is not ready during the build.
            DefinitionIOError: When the working copy cannot be read or written.
        """
        # Only a successful build is cached, so a failed build is retried later.
        if self._configuration is None:
            self._configuration = self._open_configuration()
        return self._configuration


class _EngineVersionStore:
    """A ``CategoryVersionStore`` that resolves the storage engine per operation.

    Each operation asks ``provider`` for the current engine, so a storage
    selector that changes its database after the services were built is
    followed. The versions table is created (``upgrade``) once per distinct
    engine before the first operation on it.

    Side effects:
        Reads and writes the versions table of the current engine.
    """

    def __init__(self, provider: Callable[[], Engine]) -> None:
        """Store the engine provider.

        Args:
            provider: Returns the engine of the ready storage database; raises
                ``StorageUnavailableError`` when storage is not ready.
        """
        self._provider = provider
        self._upgraded: Engine | None = None

    def _repository(self) -> CategoryVersionRepository:
        """Return a repository over the current engine, upgrading a new engine.

        Returns:
            The version repository of the current engine.

        Raises:
            StorageUnavailableError: When storage is not ready.
        """
        engine = self._provider()
        # A new engine has not been upgraded by this store yet; run the
        # idempotent upgrade once before its first use.
        if engine is not self._upgraded:
            with engine.begin() as connection:
                upgrade(connection)
            self._upgraded = engine
        return CategoryVersionRepository(engine)

    def record(self, record: VersionRecord) -> bool:
        """Record ``record`` on the current engine (delegates to the repository)."""
        return self._repository().record(record)

    def list_versions(self) -> tuple[VersionRecord, ...]:
        """Return the versions of the current engine, newest first (delegates)."""
        return self._repository().list_versions()

    def latest(self) -> VersionRecord | None:
        """Return the newest version of the current engine, or ``None`` (delegates)."""
        return self._repository().latest()


def provide_data_dir() -> Path:
    """Return the per-user data directory (A1) from the process environment."""
    return resolve_data_dir(os.environ)


def provide_engine() -> Engine:
    """Return the engine of the ready storage database (A2).

    Returns:
        The engine of the process-wide storage selector's database.

    Raises:
        StorageUnavailableError: When storage is not ready.
    """
    from quicken_helper.sidecar.foundation_services import default_foundation

    return default_foundation().selector().database().engine


def read_shipped_default() -> bytes:
    """Return the packaged default definition bytes through ``importlib.resources``."""
    return files(CATEGORIES_PACKAGE).joinpath(SHIPPED_DEFAULT_RESOURCE).read_bytes()


def _utc_now() -> datetime:
    """Return the current UTC time."""
    return datetime.now(UTC)


def _run_step(step: CategoryMigration, connection: Connection) -> None:
    """Apply one categories migration step on ``connection``.

    Args:
        step: The step to apply.
        connection: The migration's connection.
    """
    step.upgrade(connection)


def register_category_migrations(registry: MigrationRegistry) -> None:
    """Register the categories package and one migration per step (A3 provider).

    The function has the shape of a ``MIGRATION_PROVIDERS`` entry of
    ``quicken_helper.storage.catalog``; versions are the 1-based step positions.

    Args:
        registry: The registry to populate.
    """
    registry.register_package(CATEGORIES_PACKAGE, depends_on=(CORE_PACKAGE,))
    # Register each frozen step in order as a contiguous version.
    for version, step in enumerate(CATEGORY_MIGRATIONS, start=1):
        registry.register(
            Migration(
                CATEGORIES_PACKAGE, version, step.identifier, partial(_run_step, step)
            )
        )


def open_category_services() -> CategoryServices:
    """Build the production categories services without touching storage.

    Resolves the data directory once and builds the file and profile stores.
    The definition configuration is built on the first access of
    ``CategoryServices.configuration``: that build performs the initial
    definition load, and its version store resolves the engine per operation.

    Returns:
        The services holding the profile store and the configuration builder.
    """
    directory = provide_data_dir()
    file_store = LocalFileStore()

    def open_configuration() -> CategoryConfiguration:
        """Build the definition configuration over the per-operation version store.

        Returns:
            The configuration after its initial load.

        Raises:
            DefinitionIOError: When the working copy cannot be read or written.
            StorageUnavailableError: When storage is not ready.
        """
        return CategoryConfiguration(
            data_dir=lambda: directory,
            file_store=file_store,
            shipped_default=read_shipped_default,
            versions=_EngineVersionStore(provide_engine),
            clock=_utc_now,
        )

    profile_store = FamilyProfileStore(
        data_dir=lambda: directory, file_store=file_store, clock=_utc_now
    )
    return CategoryServices(
        profile_store=profile_store, open_configuration=open_configuration
    )


__all__ = [
    "CATEGORIES_PACKAGE",
    "SHIPPED_DEFAULT_RESOURCE",
    "CategoryServices",
    "StorageUnavailableError",
    "open_category_services",
    "provide_data_dir",
    "provide_engine",
    "read_shipped_default",
    "register_category_migrations",
]
