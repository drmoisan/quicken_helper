"""Production wiring of the categories package to the child-1 foundation.

This is the only categories module that imports ``quicken_helper.settings`` or
``quicken_helper.storage`` (AC-40). It binds the assumptions recorded in the
child-1 binding evidence:

- A1, data directory: ``quicken_helper.settings.paths.resolve_data_dir``.
- A2, engine: the process-wide storage selector's ready ``Database.engine``.
- A3, migrations: ``register_category_migrations`` registers the categories
  package with a ``MigrationRegistry``; ``open_category_services`` runs the
  idempotent ``upgrade`` directly, because the selector's registry comes from
  ``quicken_helper.storage.catalog`` and a recorded version that registry lacks
  would make the next probe report ``schema_ahead``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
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
from quicken_helper.storage.migrations import (
    CORE_PACKAGE,
    Migration,
    MigrationRegistry,
)

if TYPE_CHECKING:
    from pathlib import Path

    from sqlalchemy import Connection, Engine

CATEGORIES_PACKAGE: Final[str] = "quicken_helper.categories"
SHIPPED_DEFAULT_RESOURCE: Final[str] = "data/categories-definition.xml"


@dataclass(frozen=True, slots=True)
class CategoryServices:
    """The categories services of one process.

    Attributes:
        configuration: The keep-last-valid definition state machine.
        profile_store: The family profile store.
    """

    configuration: CategoryConfiguration
    profile_store: FamilyProfileStore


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
    """Build the production categories services.

    Resolves the data directory once, creates the version table when missing,
    and performs the initial definition load.

    Returns:
        The configuration and the profile store.

    Raises:
        DefinitionIOError: When the working copy cannot be read or written.
        StorageUnavailableError: When storage is not ready.
    """
    directory = provide_data_dir()
    engine = provide_engine()
    with engine.begin() as connection:
        upgrade(connection)
    file_store = LocalFileStore()
    configuration = CategoryConfiguration(
        data_dir=lambda: directory,
        file_store=file_store,
        shipped_default=read_shipped_default,
        versions=CategoryVersionRepository(engine),
        clock=_utc_now,
    )
    profile_store = FamilyProfileStore(
        data_dir=lambda: directory, file_store=file_store, clock=_utc_now
    )
    return CategoryServices(configuration, profile_store)
