"""In-memory fakes shared by the categories tests.

- ``MemoryFileStore``: a ``TextFileStore`` over a dictionary that can be told
  to raise ``OSError`` on read or write.
- ``MemoryVersionStore``: a ``CategoryVersionStore`` over a list.
- ``SettableClock``: a clock that starts at ``FIXED_NOW`` and advances on request.
- ``shipped_bytes`` and ``edited_bytes``: the packaged default and a valid edit.
"""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from pathlib import Path

from quicken_helper.categories.parser import serialize_definition
from quicken_helper.categories.validator import load_definition
from quicken_helper.categories.versions import VersionRecord

FIXED_NOW = datetime(2025, 6, 1, 12, 0, 0, tzinfo=UTC)
DATA_DIR = Path("C:/Users/user/AppData/Roaming/quicken_helper")


def shipped_bytes() -> bytes:
    """Return the bytes of the packaged default definition."""
    resource = files("quicken_helper.categories").joinpath(
        "data/categories-definition.xml"
    )
    return resource.read_bytes()


def edited_bytes(description: str = "Edited description") -> bytes:
    """Return a valid definition whose first category has ``description``.

    Args:
        description: The replacement description of the first category.

    Returns:
        The serialized UTF-8 bytes of the edited definition.
    """
    definition = load_definition(shipped_bytes()).definition
    assert definition is not None
    first_group = definition.groups[0]
    first = dataclasses.replace(first_group.categories[0], description=description)
    group = dataclasses.replace(
        first_group, categories=(first, *first_group.categories[1:])
    )
    edited = dataclasses.replace(definition, groups=(group, *definition.groups[1:]))
    return serialize_definition(edited).encode("utf-8")


class MemoryFileStore:
    """A dictionary-backed ``TextFileStore`` that records writes.

    Attributes:
        files: The current content per path.
        writes: Every ``(path, data)`` written, in order.
        read_error: Raised by ``read_bytes`` when set.
        write_error: Raised by ``write_bytes`` when set.
    """

    def __init__(self, initial: dict[Path, bytes] | None = None) -> None:
        """Start with ``initial`` content and no failures.

        Args:
            initial: The starting files.
        """
        self.files: dict[Path, bytes] = dict(initial or {})
        self.writes: list[tuple[Path, bytes]] = []
        self.read_error: OSError | None = None
        self.write_error: OSError | None = None

    def read_bytes(self, path: Path) -> bytes | None:
        """Return the stored bytes or ``None``; raise ``read_error`` when set."""
        if self.read_error is not None:
            raise self.read_error
        return self.files.get(path)

    def write_bytes(self, path: Path, data: bytes) -> None:
        """Store and record ``data``; raise ``write_error`` when set."""
        if self.write_error is not None:
            raise self.write_error
        self.files[path] = data
        self.writes.append((path, data))


class MemoryVersionStore:
    """A list-backed ``CategoryVersionStore`` with the repository's ordering.

    Attributes:
        records: The recorded versions in insertion order.
    """

    def __init__(self, records: tuple[VersionRecord, ...] = ()) -> None:
        """Start with ``records`` already recorded.

        Args:
            records: The starting history in insertion order.
        """
        self.records: list[VersionRecord] = list(records)

    def record(self, record: VersionRecord) -> bool:
        """Append ``record`` unless its hash is already recorded."""
        # A known hash keeps its first recording.
        if any(known.content_hash == record.content_hash for known in self.records):
            return False
        self.records.append(record)
        return True

    def list_versions(self) -> tuple[VersionRecord, ...]:
        """Return the records by ``recorded_at`` then insertion, newest first."""
        # Sort on (time, insertion index) descending, as the repository does.
        indexed = sorted(
            enumerate(self.records),
            key=lambda pair: (pair[1].recorded_at, pair[0]),
            reverse=True,
        )
        return tuple(record for _, record in indexed)

    def latest(self) -> VersionRecord | None:
        """Return the newest record or ``None``."""
        versions = self.list_versions()
        return versions[0] if versions else None


class SettableClock:
    """A clock that returns ``now`` and advances only when told.

    Attributes:
        now: The current value.
    """

    def __init__(self, start: datetime = FIXED_NOW) -> None:
        """Start at ``start``.

        Args:
            start: The first value returned.
        """
        self.now = start

    def __call__(self) -> datetime:
        """Return the current value."""
        return self.now

    def advance(self, delta: timedelta) -> None:
        """Move the clock forward by ``delta``."""
        self.now = self.now + delta
