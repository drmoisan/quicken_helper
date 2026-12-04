"""The settings file store with an injected file system.

``SettingsStore`` loads ``settings.json``, validates it, and applies partial
updates that are written atomically. The file system is a protocol with two
implementations: ``LocalSettingsFileSystem`` (production, writes a temporary
file in the same directory and replaces the target) and
``InMemorySettingsFileSystem`` (a fake shipped for downstream tests). No store
has a default file system, so a test can never touch the real data directory.

Logging (logger ``quicken_helper.settings.store``): the load source at INFO,
validation errors at WARNING, and the names (never the values) of preserved
unknown top-level keys at INFO. Settings never hold secrets.
"""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Protocol

from quicken_helper.settings.model import DEFAULT_SETTINGS, Settings
from quicken_helper.settings.validation import (
    FieldError,
    SettingsValidationError,
    apply_changes,
    parse_settings,
    settings_to_document,
)

LOGGER = logging.getLogger("quicken_helper.settings.store")

SettingsSource = Literal["file", "defaults", "invalid_file"]


class SettingsIOError(OSError):
    """Raised when the settings file exists but cannot be read or written.

    The message names the operation and the operating-system reason only.
    """


class SettingsFileSystem(Protocol):
    """The file operations the settings store needs."""

    def exists(self, path: Path) -> bool:
        """Return whether ``path`` exists."""
        ...

    def read_text(self, path: Path) -> str:
        """Return the UTF-8 text of ``path``; raise ``SettingsIOError`` on failure."""
        ...

    def write_text_atomic(self, path: Path, text: str) -> None:
        """Replace ``path`` with ``text`` atomically; raise ``SettingsIOError`` on failure."""
        ...

    def make_dirs(self, path: Path) -> None:
        """Create directory ``path`` and its parents; raise ``SettingsIOError`` on failure."""
        ...


def _io_error(operation: str, error: OSError) -> SettingsIOError:
    """Return a ``SettingsIOError`` for a failed operation.

    Args:
        operation: What failed (for example ``"read"``).
        error: The underlying operating-system error.

    Returns:
        SettingsIOError: The mapped error (the caller chains the original).
    """
    reason = error.strerror or type(error).__name__
    return SettingsIOError(f"Cannot {operation} the settings file: {reason}")


class LocalSettingsFileSystem:
    """Production file system adapter for the settings file.

    ``write_text_atomic`` writes ``<name>.tmp`` in the target directory, flushes
    and fsyncs it, then ``os.replace``-s the target, so a failed write leaves
    the previous file intact. Every ``OSError`` becomes ``SettingsIOError``.
    """

    def exists(self, path: Path) -> bool:
        """Return whether ``path`` exists.

        Args:
            path: The file path.

        Returns:
            bool: ``True`` when the path exists.
        """
        return path.exists()

    def read_text(self, path: Path) -> str:
        """Return the UTF-8 text of ``path``.

        Args:
            path: The file path.

        Returns:
            str: The file text.

        Raises:
            SettingsIOError: When the file cannot be read.
        """
        try:
            return path.read_text(encoding="utf-8")
        except OSError as error:
            raise _io_error("read", error) from error

    def write_text_atomic(self, path: Path, text: str) -> None:
        """Write ``text`` to a temporary sibling file, then replace ``path``.

        Args:
            path: The target file path.
            text: The text to write (UTF-8, LF line endings).

        Raises:
            SettingsIOError: When the write or the replace fails.
        """
        temporary = path.with_name(path.name + ".tmp")
        try:
            # Write and fsync the sibling file first, so the replace is the only
            # step that changes the visible settings file.
            with temporary.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        except OSError as error:
            raise _io_error("write", error) from error

    def make_dirs(self, path: Path) -> None:
        """Create ``path`` and its parents when missing.

        Args:
            path: The directory path.

        Raises:
            SettingsIOError: When the directory cannot be created.
        """
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise _io_error("create the directory of", error) from error


@dataclass
class InMemorySettingsFileSystem:
    """In-memory fake of ``SettingsFileSystem`` for tests.

    Attributes:
        files: The file texts by path.
        directories: The directories created through ``make_dirs``.
        fail_reads: When true, ``read_text`` raises ``SettingsIOError``.
        fail_writes: When true, ``write_text_atomic`` raises ``SettingsIOError``
            and leaves ``files`` unchanged.
        writes: The paths written, in order.
        reads: The paths read, in order.
    """

    files: dict[Path, str] = field(default_factory=dict[Path, str])
    directories: set[Path] = field(default_factory=set[Path])
    fail_reads: bool = False
    fail_writes: bool = False
    writes: list[Path] = field(default_factory=list[Path])
    reads: list[Path] = field(default_factory=list[Path])

    def exists(self, path: Path) -> bool:
        """Return whether ``path`` holds a file.

        Args:
            path: The file path.

        Returns:
            bool: ``True`` when a file text is stored for the path.
        """
        return path in self.files

    def read_text(self, path: Path) -> str:
        """Return the stored text of ``path``.

        Args:
            path: The file path.

        Returns:
            str: The stored text.

        Raises:
            SettingsIOError: When ``fail_reads`` is set or the file is absent.
        """
        self.reads.append(path)
        if self.fail_reads or path not in self.files:
            raise SettingsIOError("Cannot read the settings file: simulated failure")
        return self.files[path]

    def write_text_atomic(self, path: Path, text: str) -> None:
        """Store ``text`` for ``path`` unless a write failure is injected.

        Args:
            path: The file path.
            text: The text to store.

        Raises:
            SettingsIOError: When ``fail_writes`` is set.
        """
        if self.fail_writes:
            raise SettingsIOError("Cannot write the settings file: simulated failure")
        self.files[path] = text
        self.writes.append(path)

    def make_dirs(self, path: Path) -> None:
        """Record ``path`` as created.

        Args:
            path: The directory path.
        """
        self.directories.add(path)


@dataclass(frozen=True)
class SettingsSnapshot:
    """The result of a load or an update.

    Attributes:
        settings: The effective settings (defaults when the file is invalid).
        source: ``"file"``, ``"defaults"`` (no file), or ``"invalid_file"``.
        errors: The validation errors of an invalid file; empty otherwise.
    """

    settings: Settings
    source: SettingsSource
    errors: tuple[FieldError, ...]


class SettingsStore:
    """Loads, validates, and atomically updates the settings file.

    Usage: build once per process with the settings path and a file system;
    call ``current()`` to read, ``source()`` to learn where the current
    settings came from, and ``update(changes)`` to apply a partial change set.
    A missing file yields the defaults without a write; an invalid file yields
    the defaults in memory with every error and is left unchanged until the
    next successful update. While ``source()`` is ``"invalid_file"`` the
    in-memory settings are defaults that the file does not hold, so callers
    such as the storage selector must not act on them.

    Attributes:
        path: The settings file path.
    """

    def __init__(self, *, path: Path, file_system: SettingsFileSystem) -> None:
        """Create a store; nothing is read until ``load``, ``current``, or ``source``.

        Args:
            path: The settings file path.
            file_system: The file system adapter (no default).
        """
        self.path = path
        self._file_system = file_system
        self._current: Settings | None = None
        self._source: SettingsSource | None = None

    def load(self) -> SettingsSnapshot:
        """Read and validate the settings file.

        Returns:
            SettingsSnapshot: The effective settings, their source, and any errors.

        Raises:
            SettingsIOError: When the file exists but cannot be read.
        """
        if not self._file_system.exists(self.path):
            snapshot = SettingsSnapshot(DEFAULT_SETTINGS, "defaults", ())
        else:
            snapshot = self._parse(self._file_system.read_text(self.path))
        self._current = snapshot.settings
        self._source = snapshot.source
        LOGGER.info("Settings loaded; source=%s", snapshot.source)
        return snapshot

    def _parse(self, text: str) -> SettingsSnapshot:
        """Parse file text into a snapshot, logging errors and preserved keys.

        Args:
            text: The settings file text.

        Returns:
            SettingsSnapshot: A ``file`` snapshot, or an ``invalid_file``
            snapshot with the defaults and every error.
        """
        try:
            settings = parse_settings(json.loads(text))
        except json.JSONDecodeError:
            errors: tuple[FieldError, ...] = (FieldError("$", "invalid JSON"),)
        except SettingsValidationError as error:
            errors = error.errors
        else:
            # Only key names are logged; values may be arbitrary user data.
            if settings.extra:
                LOGGER.info(
                    "Settings file holds preserved unknown top-level keys: %s",
                    ", ".join(sorted(settings.extra)),
                )
            return SettingsSnapshot(settings, "file", ())
        LOGGER.warning(
            "Settings file is invalid; using defaults. Invalid fields: %s",
            ", ".join(error.field for error in errors),
        )
        return SettingsSnapshot(DEFAULT_SETTINGS, "invalid_file", errors)

    def current(self) -> Settings:
        """Return the settings of the last load, loading on the first call.

        Returns:
            Settings: The effective settings.

        Raises:
            SettingsIOError: When the first load cannot read the file.
        """
        if self._current is None:
            return self.load().settings
        return self._current

    def source(self) -> SettingsSource:
        """Return the source of the last load, loading on the first call.

        The source is ``"file"`` after a successful ``update``; a rejected
        change or a failed write leaves it unchanged.

        Returns:
            SettingsSource: ``"file"``, ``"defaults"``, or ``"invalid_file"``.

        Raises:
            SettingsIOError: When the first load cannot read the file.
        """
        if self._source is None:
            return self.load().source
        return self._source

    def update(self, changes: Mapping[str, object]) -> SettingsSnapshot:
        """Merge a partial change set, validate it, and write the file atomically.

        Args:
            changes: The partial settings document.

        Returns:
            SettingsSnapshot: The new settings with source ``"file"``.

        Raises:
            SettingsValidationError: When the merged settings are invalid
                (nothing is written).
            SettingsIOError: When the write fails (the previous file is intact).
        """
        updated = apply_changes(self.current(), changes)
        text = json.dumps(settings_to_document(updated), indent=2) + "\n"
        self._file_system.make_dirs(self.path.parent)
        self._file_system.write_text_atomic(self.path, text)
        self._current = updated
        self._source = "file"
        return SettingsSnapshot(updated, "file", ())
