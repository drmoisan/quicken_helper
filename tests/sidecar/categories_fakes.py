"""In-memory category services for the sidecar tests (self-contained).

``CategoryServicesFactory`` builds real ``CategoryConfiguration`` and
``FamilyProfileStore`` objects over an in-memory file store, an in-memory
version store, and a fixed clock, and counts how often it is called. Its
``files`` and ``versions`` are shared by every build, so a test can edit the
working copy or make the store fail between calls.
"""

from __future__ import annotations

from datetime import UTC, datetime
from importlib.resources import files
from pathlib import Path

from quicken_helper.categories.binding import CategoryServices, StorageUnavailableError
from quicken_helper.categories.profile_store import FamilyProfileStore
from quicken_helper.categories.versions import VersionRecord
from quicken_helper.categories.working_copy import CategoryConfiguration
from quicken_helper.storage.selection import StorageStatus

FAKE_DATA_DIR = Path("C:/Users/user/AppData/Roaming/quicken_helper")
WORKING_COPY_PATH = FAKE_DATA_DIR / "categories-definition.xml"
PROFILE_PATH = FAKE_DATA_DIR / "family-profile.json"
FAKE_NOW = datetime(2025, 6, 1, 12, 0, 0, tzinfo=UTC)


def shipped_definition_bytes() -> bytes:
    """Return the bytes of the packaged default definition."""
    return (
        files("quicken_helper.categories")
        .joinpath("data/categories-definition.xml")
        .read_bytes()
    )


def storage_unavailable_error() -> StorageUnavailableError:
    """Return a synthetic storage outage error (state ``unavailable``)."""
    return StorageUnavailableError(
        StorageStatus("postgres", "unavailable", "synthetic detail", (), "available")
    )


class FakeFileStore:
    """A dictionary-backed file store that can fail on read or write.

    Attributes:
        contents: The current bytes per path.
        read_error: Raised by ``read_bytes`` when set.
        write_error: Raised by ``write_bytes`` when set.
    """

    def __init__(self) -> None:
        """Start empty with no failures."""
        self.contents: dict[Path, bytes] = {}
        self.read_error: OSError | None = None
        self.write_error: OSError | None = None

    def read_bytes(self, path: Path) -> bytes | None:
        """Return the stored bytes or ``None``; raise ``read_error`` when set."""
        if self.read_error is not None:
            raise self.read_error
        return self.contents.get(path)

    def write_bytes(self, path: Path, data: bytes) -> None:
        """Store ``data``; raise ``write_error`` when set."""
        if self.write_error is not None:
            raise self.write_error
        self.contents[path] = data


class FakeVersionStore:
    """A list-backed version store, newest first by time then insertion.

    Attributes:
        records: The recorded versions in insertion order.
        error: Raised by ``record``, ``list_versions``, and ``latest`` when set.
    """

    def __init__(self) -> None:
        """Start with no versions and no failure."""
        self.records: list[VersionRecord] = []
        self.error: StorageUnavailableError | None = None

    def _check(self) -> None:
        """Raise ``error`` when set, as a store over an unavailable engine does."""
        if self.error is not None:
            raise self.error

    def record(self, record: VersionRecord) -> bool:
        """Append ``record`` unless its hash is known; raise ``error`` when set."""
        self._check()
        # A known hash keeps its first recording.
        if any(known.content_hash == record.content_hash for known in self.records):
            return False
        self.records.append(record)
        return True

    def list_versions(self) -> tuple[VersionRecord, ...]:
        """Return the records newest first; raise ``error`` when set."""
        self._check()
        # Order on (time, insertion index) descending, as the repository does.
        ordered = sorted(
            enumerate(self.records),
            key=lambda pair: (pair[1].recorded_at, pair[0]),
            reverse=True,
        )
        return tuple(record for _, record in ordered)

    def latest(self) -> VersionRecord | None:
        """Return the newest record or ``None``; raise ``error`` when set."""
        versions = self.list_versions()
        return versions[0] if versions else None


class CategoryServicesFactory:
    """Builds in-memory ``CategoryServices`` and counts the builds.

    The profile store is built eagerly, as production does; the configuration
    is built through a closure on its first access.

    Attributes:
        files: The shared in-memory file store.
        versions: The shared in-memory version store.
        calls: The number of services builds so far.
        configuration_calls: The number of configuration build attempts so far.
        storage_error: Raised by the configuration build when set, as the
            production build does while storage is not ready.
    """

    def __init__(self) -> None:
        """Start with empty stores, no builds, and storage ready."""
        self.files = FakeFileStore()
        self.versions = FakeVersionStore()
        self.calls = 0
        self.configuration_calls = 0
        self.storage_error: StorageUnavailableError | None = None

    def _open_configuration(self) -> CategoryConfiguration:
        """Count the attempt and build the configuration (performs the initial load).

        Raises:
            StorageUnavailableError: When ``storage_error`` is set.
        """
        self.configuration_calls += 1
        # A storage outage fails the build before any file is read.
        if self.storage_error is not None:
            raise self.storage_error
        return CategoryConfiguration(
            data_dir=lambda: FAKE_DATA_DIR,
            file_store=self.files,
            shipped_default=shipped_definition_bytes,
            versions=self.versions,
            clock=lambda: FAKE_NOW,
        )

    def __call__(self) -> CategoryServices:
        """Build the services; the configuration is built on first access."""
        self.calls += 1
        profile_store = FamilyProfileStore(
            data_dir=lambda: FAKE_DATA_DIR,
            file_store=self.files,
            clock=lambda: FAKE_NOW,
        )
        return CategoryServices(
            profile_store=profile_store, open_configuration=self._open_configuration
        )
