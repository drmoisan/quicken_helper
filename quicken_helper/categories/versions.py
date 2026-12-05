"""Version records of accepted category definitions and the store Protocol.

``DefinitionSource`` lives here because both the working-copy state machine and
the repository need it, and ``working_copy`` imports this module (it re-exports
the enum). A ``VersionRecord`` is one accepted definition: its content hash, the
UTC time it was first recorded, its counts, its source, and its canonical XML,
which the working copy uses as the history fallback.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Final, Protocol

_HASH_PATTERN: Final[re.Pattern[str]] = re.compile(r"[0-9a-f]{64}")


class DefinitionSource(StrEnum):
    """Where the active definition came from."""

    WORKING_COPY = "working_copy"
    HISTORY = "history"
    SHIPPED_DEFAULT = "shipped_default"


RECORDABLE_SOURCES: Final[frozenset[DefinitionSource]] = frozenset(
    {DefinitionSource.WORKING_COPY, DefinitionSource.SHIPPED_DEFAULT}
)


@dataclass(frozen=True, slots=True)
class VersionRecord:
    """One recorded version of the category definition.

    Attributes:
        content_hash: The 64-character lowercase hex content hash.
        recorded_at: The UTC time of the first recording.
        category_count: The number of categories (non-negative).
        group_count: The number of groups (non-negative).
        source: ``working_copy`` or ``shipped_default``.
        canonical_xml: The canonical XML of the definition.
    """

    content_hash: str
    recorded_at: datetime
    category_count: int
    group_count: int
    source: DefinitionSource
    canonical_xml: str

    def __post_init__(self) -> None:
        """Validate the hash shape, the UTC timestamp, the counts, and the source.

        Raises:
            ValueError: When any invariant does not hold.
        """
        if _HASH_PATTERN.fullmatch(self.content_hash) is None:
            raise ValueError("content_hash must be 64 lowercase hex characters")
        if self.recorded_at.utcoffset() != timedelta(0):
            raise ValueError("recorded_at must be a UTC datetime")
        if self.category_count < 0 or self.group_count < 0:
            raise ValueError("counts must be non-negative")
        if self.source not in RECORDABLE_SOURCES:
            raise ValueError(f"source {self.source} cannot be recorded")


class CategoryVersionStore(Protocol):
    """Persist and list recorded definition versions."""

    def record(self, record: VersionRecord) -> bool:
        """Insert ``record`` unless its content hash is already recorded.

        Args:
            record: The version to record.

        Returns:
            True when a row was inserted.
        """
        ...

    def list_versions(self) -> tuple[VersionRecord, ...]:
        """Return every recorded version, newest first.

        Returns:
            The versions ordered by ``recorded_at``, then insertion, descending.
        """
        ...

    def latest(self) -> VersionRecord | None:
        """Return the newest recorded version, or ``None`` when none exists.

        Returns:
            The first record of ``list_versions`` or ``None``.
        """
        ...
