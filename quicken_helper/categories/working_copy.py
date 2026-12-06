"""The keep-last-valid state machine of the category definition (spec §4).

``CategoryConfiguration`` owns the active definition. Construction performs the
initial load: a missing working copy is created from the shipped default (W1); a
valid working copy becomes active and is recorded (W2); an invalid working copy
falls back to the newest recorded version (W4) or to the shipped default (W5).
``reload`` re-reads the working copy and keeps the active definition when the
new content is invalid (W3). File-store failures raise ``DefinitionIOError``
and leave the active definition unchanged (W6). The working copy is written only
in W1, so an invalid edit stays on disk for the user to correct.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

from quicken_helper.categories.content_hash import compute_content_hash
from quicken_helper.categories.parser import serialize_definition
from quicken_helper.categories.validator import ValidationResult, load_definition
from quicken_helper.categories.versions import DefinitionSource, VersionRecord

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from quicken_helper.categories.file_store import TextFileStore
    from quicken_helper.categories.model import CategoryDefinition
    from quicken_helper.categories.versions import CategoryVersionStore

__all__ = [
    "WORKING_COPY_NAME",
    "ActiveDefinition",
    "CategoryConfiguration",
    "DefinitionIOError",
    "DefinitionSource",
    "ReloadOutcome",
]

WORKING_COPY_NAME: Final[str] = "categories-definition.xml"


class DefinitionIOError(Exception):
    """A read or write of the working copy failed; the active definition is kept."""


@dataclass(frozen=True, slots=True)
class ActiveDefinition:
    """The definition currently in use.

    Attributes:
        definition: The category definition.
        content_hash: Its content hash.
        source: Where it came from.
        recorded_at: The UTC time its version was first recorded.
    """

    definition: CategoryDefinition
    content_hash: str
    source: DefinitionSource
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class ReloadOutcome:
    """The result of one ``reload``.

    Attributes:
        accepted: True when the working copy was valid and became active.
        active: The active definition after the reload.
        validation: The validation result of the working copy.
    """

    accepted: bool
    active: ActiveDefinition
    validation: ValidationResult


class CategoryConfiguration:
    """Loads, validates, records, and serves the active category definition.

    Usage: construct once with the data directory provider, the file store, the
    shipped-default reader, the version store, and a UTC clock; construction
    performs the initial load. Call ``reload`` after the user edits the working
    copy; read ``active`` and ``last_validation`` at any time.

    Invariants: after construction a definition is always active; the working
    copy is never written after the first-run copy.

    Side effects: reads and (on first run only) writes the working copy through
    the file store; records versions through the version store.
    """

    def __init__(
        self,
        *,
        data_dir: Callable[[], Path],
        file_store: TextFileStore,
        shipped_default: Callable[[], bytes],
        versions: CategoryVersionStore,
        clock: Callable[[], datetime],
    ) -> None:
        """Store the collaborators and perform the initial load.

        Args:
            data_dir: Returns the per-user data directory.
            file_store: Reads and writes the working copy.
            shipped_default: Returns the bytes of the packaged default.
            versions: Records and lists accepted versions.
            clock: Returns the current UTC time.

        Raises:
            DefinitionIOError: When the working copy cannot be read or written.
            ValueError: When every fallback, including the shipped default, is
                invalid.
        """
        self._data_dir = data_dir
        self._file_store = file_store
        self._shipped_default = shipped_default
        self._versions = versions
        self._clock = clock
        self._last_validation = ValidationResult()
        self._active = self._initial_load()

    @property
    def active(self) -> ActiveDefinition:
        """Return the active definition."""
        return self._active

    @property
    def last_validation(self) -> ValidationResult:
        """Return the validation result of the most recent working-copy load."""
        return self._last_validation

    @property
    def working_copy_path(self) -> Path:
        """Return ``data_dir() / "categories-definition.xml"``."""
        return self._data_dir() / WORKING_COPY_NAME

    def reload(self) -> ReloadOutcome:
        """Re-read the working copy and activate it when it is valid.

        Returns:
            The outcome; ``accepted`` is false and the active definition is kept
            when the working copy is invalid or absent.

        Raises:
            DefinitionIOError: When the working copy cannot be read.
        """
        data = self._read()
        result = load_definition(b"" if data is None else data)
        self._last_validation = result.validation
        # An invalid (or deleted) working copy keeps the previous definition (W3).
        if result.definition is None:
            return ReloadOutcome(False, self._active, result.validation)
        self._active = self._accept(result.definition, DefinitionSource.WORKING_COPY)
        return ReloadOutcome(True, self._active, result.validation)

    def list_versions(self) -> tuple[VersionRecord, ...]:
        """Return the recorded versions, newest first (delegates to the store)."""
        return self._versions.list_versions()

    def _read(self) -> bytes | None:
        """Read the working copy, mapping ``OSError`` to ``DefinitionIOError``.

        Returns:
            The bytes, or ``None`` when the working copy is absent.

        Raises:
            DefinitionIOError: When the read fails.
        """
        path = self.working_copy_path
        try:
            return self._file_store.read_bytes(path)
        except OSError as error:
            raise DefinitionIOError(f"cannot read {path.name}") from error

    def _write(self, data: bytes) -> None:
        """Write the working copy, mapping ``OSError`` to ``DefinitionIOError``.

        Args:
            data: The bytes to write.

        Raises:
            DefinitionIOError: When the write fails.
        """
        path = self.working_copy_path
        try:
            self._file_store.write_bytes(path, data)
        except OSError as error:
            raise DefinitionIOError(f"cannot write {path.name}") from error

    def _initial_load(self) -> ActiveDefinition:
        """Run W1, then W2 or the W4 and W5 fallbacks.

        Returns:
            The definition to activate.

        Raises:
            DefinitionIOError: When the working copy cannot be read or written.
            ValueError: When the shipped default is invalid and no history exists.
        """
        data = self._read()
        # First run: copy the shipped bytes once, then load them as the working copy.
        if data is None:
            data = self._shipped_default()
            self._write(data)
        result = load_definition(data)
        self._last_validation = result.validation
        # A valid working copy wins; otherwise fall back to history, then default.
        if result.definition is not None:
            return self._accept(result.definition, DefinitionSource.WORKING_COPY)
        return self._fallback()

    def _fallback(self) -> ActiveDefinition:
        """Return the newest valid history version, else the shipped default.

        Returns:
            The history version (source ``history``) or the recorded shipped
            default (source ``shipped_default``).

        Raises:
            ValueError: When the shipped default is invalid.
        """
        latest = self._versions.latest()
        # History is preferred, provided its stored canonical XML still loads.
        if latest is not None:
            stored = load_definition(latest.canonical_xml.encode("utf-8"))
            if stored.definition is not None:
                return ActiveDefinition(
                    stored.definition,
                    latest.content_hash,
                    DefinitionSource.HISTORY,
                    latest.recorded_at,
                )
        shipped = load_definition(self._shipped_default())
        if shipped.definition is None:
            raise ValueError("the shipped default category definition is invalid")
        return self._accept(shipped.definition, DefinitionSource.SHIPPED_DEFAULT)

    def _accept(
        self, definition: CategoryDefinition, source: DefinitionSource
    ) -> ActiveDefinition:
        """Record ``definition`` and return it as active with its first-record time.

        Args:
            definition: A valid definition.
            source: ``working_copy`` or ``shipped_default``.

        Returns:
            The active definition; ``recorded_at`` is the time of the first
            recording of this content hash.
        """
        content_hash = compute_content_hash(definition)
        now = self._clock().astimezone(UTC)
        self._versions.record(
            VersionRecord(
                content_hash=content_hash,
                recorded_at=now,
                category_count=definition.category_count,
                group_count=definition.group_count,
                source=source,
                canonical_xml=serialize_definition(definition),
            )
        )
        # The stored record of this hash carries the first-recording time.
        recorded_at = next(
            (
                version.recorded_at
                for version in self._versions.list_versions()
                if version.content_hash == content_hash
            ),
            now,
        )
        return ActiveDefinition(definition, content_hash, source, recorded_at)
