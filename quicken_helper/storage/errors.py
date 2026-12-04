"""The storage error hierarchy.

Every storage error derives from ``StorageError``. Messages name the cause and
never hold a secret (passwords are never part of a storage message).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quicken_helper.storage.migrations import SchemaVersion
    from quicken_helper.storage.selection import StorageStatus


class StorageError(Exception):
    """Base of every storage error."""


class StorageUnavailableError(StorageError):
    """Storage is not in the ``ready`` state.

    Attributes:
        status: The storage status at the time of the failure.
    """

    def __init__(self, status: StorageStatus) -> None:
        """Store the status and build a message from its state and detail.

        Args:
            status: The non-ready storage status.
        """
        self.status = status
        detail = f": {status.detail}" if status.detail else ""
        super().__init__(f"Storage is {status.state}{detail}")


class InvalidMoneyValueError(StorageError, ValueError):
    """A money value is NaN, infinite, needs rounding, or exceeds the precision."""


class MigrationError(StorageError):
    """Base of the migration registry and runner errors."""


class DuplicateMigrationError(MigrationError):
    """A ``(package, version)`` pair was registered twice."""


class MigrationGapError(MigrationError):
    """A package's versions are not the contiguous sequence 1..n."""


class MigrationOrderError(MigrationError):
    """An unknown package, an unknown or cyclic dependency, or an invalid name or version."""


class SchemaAheadError(MigrationError):
    """The database holds migrations the registry does not contain.

    Attributes:
        unknown: The applied versions absent from the registry.
    """

    def __init__(self, unknown: tuple[SchemaVersion, ...]) -> None:
        """Store the unknown versions and name them in the message.

        Args:
            unknown: The applied versions absent from the registry.
        """
        self.unknown = unknown
        # Name every unknown version so the outage detail is actionable.
        names = ", ".join(f"{item.package} v{item.version}" for item in unknown)
        super().__init__(f"Database schema is newer than this build: {names}")
