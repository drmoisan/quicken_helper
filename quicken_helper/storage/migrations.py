"""The per-package migration registry and runner (no Alembic).

Each package registers ordered migrations ``(package, version)`` starting at 1
in its own namespace. The core package ``quicken_helper.storage`` runs first;
other packages follow in dependency order with ties broken by package name,
then by version. Each migration runs in its own transaction together with the
insertion of its ``schema_migrations`` row, so a failure leaves no partial
change and stops the run. A database holding a version the registry lacks is
newer than the code and is refused before anything is applied.

Migrations are frozen DDL: an ``upgrade`` builds its own ``MetaData`` and
tables or issues explicit DDL, never the package's live ``schema.py`` tables.

Logging (logger ``quicken_helper.storage.migrations``): one INFO record per
applied migration.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, MetaData, String, Table, inspect, select

from quicken_helper.storage.errors import (
    DuplicateMigrationError,
    MigrationGapError,
    MigrationOrderError,
    SchemaAheadError,
)

if TYPE_CHECKING:
    from sqlalchemy import Connection

    from quicken_helper.storage.database import Database

LOGGER = logging.getLogger("quicken_helper.storage.migrations")

CORE_PACKAGE = "quicken_helper.storage"
_PACKAGE_PATTERN = re.compile(r"^quicken_helper(\.[a-z_][a-z0-9_]*)+$")

_VERSION_METADATA = MetaData()
SCHEMA_MIGRATIONS = Table(
    "schema_migrations",
    _VERSION_METADATA,
    Column("package", String, primary_key=True),
    Column("version", Integer, primary_key=True),
    Column("description", String, nullable=False),
    Column("applied_at", String, nullable=False),
)


def _check_package(package: object) -> str:
    """Return ``package`` when it is a dotted name beginning ``quicken_helper.``.

    Args:
        package: The candidate package name.

    Returns:
        str: The validated name.

    Raises:
        MigrationOrderError: When the name is not a valid package name.
    """
    if not isinstance(package, str) or not _PACKAGE_PATTERN.match(package):
        raise MigrationOrderError(f"Invalid migration package name: {package!r}")
    return package


@dataclass(frozen=True, order=True)
class SchemaVersion:
    """One applied or registered migration version.

    Attributes:
        package: The dotted package name.
        version: The version number (1 or greater).
    """

    package: str
    version: int


@dataclass(frozen=True)
class Migration:
    """One schema migration of one package.

    Attributes:
        package: The dotted package name beginning ``quicken_helper.``.
        version: The version number, 1 or greater, contiguous per package.
        description: A short description recorded in ``schema_migrations``.
        upgrade: Applies the change on the given connection (frozen DDL).
    """

    package: str
    version: int
    description: str
    upgrade: Callable[[Connection], None]

    def __post_init__(self) -> None:
        """Validate the package name and version.

        Raises:
            MigrationOrderError: For an invalid package name or a version that
                is not an integer of at least 1.
        """
        _check_package(self.package)
        if isinstance(self.version, bool) or self.version < 1:
            raise MigrationOrderError(
                f"Invalid migration version for {self.package}: {self.version!r}"
            )

    @property
    def schema_version(self) -> SchemaVersion:
        """Return the ``(package, version)`` pair of this migration."""
        return SchemaVersion(self.package, self.version)


class MigrationRegistry:
    """Collects packages and their migrations and computes the run order.

    Usage: each package's ``register(registry)`` calls ``register_package``
    once and ``register`` once per migration; the runner calls ``ordered``.
    """

    def __init__(self) -> None:
        """Start with no packages."""
        self._dependencies: dict[str, tuple[str, ...]] = {}
        self._migrations: dict[str, dict[int, Migration]] = {}

    def register_package(self, package: str, *, depends_on: Sequence[str] = ()) -> None:
        """Register a package namespace and the packages it depends on.

        Args:
            package: The dotted package name.
            depends_on: Packages whose migrations must run first.

        Raises:
            MigrationOrderError: For a repeated registration or an invalid name.
        """
        _check_package(package)
        if package in self._dependencies:
            raise MigrationOrderError(f"Package registered twice: {package}")
        self._dependencies[package] = tuple(depends_on)
        self._migrations[package] = {}

    def register(self, migration: Migration) -> None:
        """Register one migration of a registered package.

        Args:
            migration: The migration.

        Raises:
            MigrationOrderError: When the package is not registered.
            DuplicateMigrationError: When the ``(package, version)`` exists.
        """
        versions = self._migrations.get(migration.package)
        if versions is None:
            raise MigrationOrderError(
                f"Migration registered for an unregistered package: {migration.package}"
            )
        if migration.version in versions:
            raise DuplicateMigrationError(
                f"Duplicate migration: {migration.package} v{migration.version}"
            )
        versions[migration.version] = migration

    def versions(self) -> frozenset[SchemaVersion]:
        """Return every registered ``(package, version)`` pair.

        Returns:
            frozenset[SchemaVersion]: The registered versions.
        """
        return frozenset(
            SchemaVersion(package, version)
            for package, versions in self._migrations.items()
            for version in versions
        )

    def _package_order(self) -> list[str]:
        """Return the packages in topological order (core first, then by name).

        Returns:
            list[str]: The package order.

        Raises:
            MigrationOrderError: For an unknown or cyclic dependency.
        """
        # Every dependency must name a registered package.
        for package, dependencies in self._dependencies.items():
            for dependency in dependencies:
                if dependency not in self._dependencies:
                    raise MigrationOrderError(
                        f"{package} depends on unknown package {dependency}"
                    )
        order: list[str] = []
        remaining = dict(self._dependencies)
        # Repeatedly take the ready package with the lowest (not core, name) key;
        # when packages remain but none is ready, the dependencies form a cycle.
        while remaining:
            ready = [
                package
                for package, dependencies in remaining.items()
                if all(dependency in order for dependency in dependencies)
            ]
            if not ready:
                raise MigrationOrderError(
                    "Cyclic package dependencies: " + ", ".join(sorted(remaining))
                )
            chosen = min(ready, key=lambda name: (name != CORE_PACKAGE, name))
            order.append(chosen)
            del remaining[chosen]
        return order

    def ordered(self) -> tuple[Migration, ...]:
        """Validate the registry and return every migration in run order.

        Returns:
            tuple[Migration, ...]: The migrations, package by package, by version.

        Raises:
            MigrationGapError: When a package's versions are not 1..n.
            MigrationOrderError: For an unknown or cyclic dependency.
        """
        result: list[Migration] = []
        # Emit each package's migrations in version order after checking that
        # its versions form the contiguous sequence 1..n.
        for package in self._package_order():
            versions = self._migrations[package]
            expected = list(range(1, len(versions) + 1))
            if sorted(versions) != expected:
                raise MigrationGapError(
                    f"{package} versions are not contiguous from 1: {sorted(versions)}"
                )
            result.extend(versions[version] for version in expected)
        return tuple(result)


class MigrationRunner:
    """Applies pending migrations and records them in ``schema_migrations``.

    Attributes:
        clock: Returns the current time; recorded as UTC ISO 8601.
    """

    def __init__(self, *, clock: Callable[[], datetime]) -> None:
        """Create a runner with an injected clock.

        Args:
            clock: Returns the current time (a naive value is read as UTC).
        """
        self.clock = clock

    def applied(self, database: Database) -> tuple[SchemaVersion, ...]:
        """Return the versions recorded in the database, sorted.

        Args:
            database: The database to read.

        Returns:
            tuple[SchemaVersion, ...]: The applied versions (empty when the
            version table does not exist).
        """
        with database.transaction() as connection:
            return self._applied(connection)

    @staticmethod
    def _applied(connection: Connection) -> tuple[SchemaVersion, ...]:
        """Read the applied versions on ``connection``.

        Args:
            connection: The open connection.

        Returns:
            tuple[SchemaVersion, ...]: The applied versions, sorted.
        """
        if not inspect(connection).has_table(SCHEMA_MIGRATIONS.name):
            return ()
        rows = connection.execute(
            select(SCHEMA_MIGRATIONS.c.package, SCHEMA_MIGRATIONS.c.version)
        ).all()
        return tuple(sorted(SchemaVersion(str(row[0]), int(row[1])) for row in rows))

    def _timestamp(self) -> str:
        """Return the clock's current value as a UTC ISO 8601 string."""
        now = self.clock()
        if now.tzinfo is None:
            now = now.replace(tzinfo=UTC)
        return now.astimezone(UTC).isoformat()

    def apply(
        self, database: Database, registry: MigrationRegistry
    ) -> tuple[Migration, ...]:
        """Apply every pending migration, one transaction per migration.

        Args:
            database: The target database.
            registry: The registered migrations.

        Returns:
            tuple[Migration, ...]: The migrations applied in this run (empty
            when the database is up to date).

        Raises:
            SchemaAheadError: When the database holds versions the registry
                lacks; nothing is applied.
            MigrationError: When the registry is invalid; nothing is applied.
            Exception: Whatever a failing ``upgrade`` raises; that migration is
                rolled back and no later migration runs.
        """
        ordered = registry.ordered()
        with database.transaction() as connection:
            SCHEMA_MIGRATIONS.create(connection, checkfirst=True)
            applied = set(self._applied(connection))
        unknown = tuple(sorted(applied - registry.versions()))
        if unknown:
            raise SchemaAheadError(unknown)
        done: list[Migration] = []
        # Run each pending migration with its version row in one transaction,
        # so a failure rolls back both and stops the run.
        for migration in ordered:
            if migration.schema_version in applied:
                continue
            with database.transaction() as connection:
                migration.upgrade(connection)
                connection.execute(
                    SCHEMA_MIGRATIONS.insert().values(
                        package=migration.package,
                        version=migration.version,
                        description=migration.description,
                        applied_at=self._timestamp(),
                    )
                )
            LOGGER.info(
                "Applied migration %s v%d: %s",
                migration.package,
                migration.version,
                migration.description,
            )
            done.append(migration)
        return tuple(done)
