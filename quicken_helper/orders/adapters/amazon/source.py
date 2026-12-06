"""Readers of the CSV entries of an Amazon export (ZIP archive or folder).

The export is a set of CSV entries at any depth. A ZIP archive may hold one
further level of ZIP archives, which is read from memory; a deeper level is a
layout error. The entry count and the total uncompressed size are bounded by the
module constants ``MAX_ENTRIES`` and ``MAX_TOTAL_UNCOMPRESSED_BYTES`` to guard
against archive bombs. Entry names use ``/`` separators.

File-system access goes through the injected ``read_bytes`` and ``list_files``
callables, so the readers are tested with in-memory fakes.
"""

from __future__ import annotations

import io
import posixpath
import zipfile
import zlib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from os import walk
from os.path import join, relpath
from pathlib import Path
from typing import Protocol

from quicken_helper.orders.adapters.amazon.errors import ExportLayoutError

__all__ = [
    "MAX_ENTRIES",
    "MAX_TOTAL_UNCOMPRESSED_BYTES",
    "DirectoryExportSource",
    "ExportContents",
    "ExportEntry",
    "ExportSource",
    "ZipExportSource",
    "list_files",
    "read_file_bytes",
]

# Limits chosen for a personal order history, not derived quantities: at most
# 1,000 entries and 256 MiB of uncompressed data across the outer and inner
# archives (or the files of a folder).
MAX_ENTRIES = 1_000
MAX_TOTAL_UNCOMPRESSED_BYTES = 256 * 1024 * 1024

# Errors that the zipfile module raises for a damaged, truncated, encrypted, or
# unsupported archive; each is reported as a corrupt archive.
_ARCHIVE_ERRORS = (
    zipfile.BadZipFile,
    zlib.error,
    EOFError,
    NotImplementedError,
    RuntimeError,
)


@dataclass(frozen=True)
class ExportEntry:
    """One CSV entry of the export.

    Attributes:
        name: The entry path with ``/`` separators; an entry of a nested archive
            is prefixed with the nested archive's path.
        data: The raw bytes of the entry.
    """

    name: str
    data: bytes


@dataclass(frozen=True)
class ExportContents:
    """The entries of one export.

    Attributes:
        csv_entries: The CSV entries sorted by name; never empty.
        other_names: The names of the entries that are not CSV files.
    """

    csv_entries: tuple[ExportEntry, ...]
    other_names: tuple[str, ...]


class ExportSource(Protocol):
    """A readable Amazon export (a ZIP archive or an extracted folder)."""

    def read_entries(self) -> ExportContents:
        """Read the CSV entries of the export.

        Returns:
            The CSV entries and the names of the other entries.
        """
        ...


@dataclass
class _EntryCollector:
    """Accumulates entries while enforcing the entry-count and size bounds.

    Attributes:
        csv_entries: The CSV entries found so far.
        other_names: The names of the non-CSV entries found so far.
        entry_count: The number of entries counted so far.
        total_bytes: The uncompressed bytes counted so far.
    """

    csv_entries: list[ExportEntry] = field(default_factory=list[ExportEntry])
    other_names: list[str] = field(default_factory=list[str])
    entry_count: int = 0
    total_bytes: int = 0

    def count(self, size: int) -> None:
        """Count one entry of ``size`` uncompressed bytes against the bounds.

        Args:
            size: The uncompressed size of the entry.

        Returns:
            None.

        Raises:
            ExportLayoutError: When either bound is exceeded.
        """
        self.entry_count += 1
        self.total_bytes += size
        if self.entry_count > MAX_ENTRIES:
            raise ExportLayoutError(f"the export holds more than {MAX_ENTRIES} entries")
        if self.total_bytes > MAX_TOTAL_UNCOMPRESSED_BYTES:
            raise ExportLayoutError(
                f"the export exceeds {MAX_TOTAL_UNCOMPRESSED_BYTES} uncompressed bytes"
            )

    def contents(self) -> ExportContents:
        """Return the collected entries sorted by name.

        Returns:
            The export contents.

        Raises:
            ExportLayoutError: When no CSV entry was found.
        """
        if not self.csv_entries:
            raise ExportLayoutError("the export holds no CSV entry")
        return ExportContents(
            csv_entries=tuple(sorted(self.csv_entries, key=lambda entry: entry.name)),
            other_names=tuple(sorted(self.other_names)),
        )


def _normalize_name(name: str) -> str:
    """Return an entry name with ``/`` separators and no leading separator.

    Args:
        name: An archive member name or a relative folder path.

    Returns:
        The normalized name.
    """
    return name.replace("\\", "/").lstrip("/")


def _is_zip(name: str) -> bool:
    """Return whether an entry name denotes a ZIP archive.

    Args:
        name: A normalized entry name.

    Returns:
        ``True`` for a ``.zip`` name, compared case-insensitively.
    """
    return name.lower().endswith(".zip")


def _is_csv(name: str) -> bool:
    """Return whether an entry name denotes a CSV file.

    Args:
        name: A normalized entry name.

    Returns:
        ``True`` for a ``.csv`` name, compared case-insensitively.
    """
    return name.lower().endswith(".csv")


def _read_archive(
    data: bytes,
    *,
    prefix: str,
    allow_nested: bool,
    collector: _EntryCollector,
) -> None:
    """Collect the entries of one ZIP archive held in memory.

    Args:
        data: The archive bytes.
        prefix: Text prepended to every member name (empty for the outer
            archive, ``<archive path>/`` for a nested one).
        allow_nested: ``True`` when a member archive may be opened (one level).
        collector: Receives the entries and enforces the bounds.

    Returns:
        None.

    Raises:
        ExportLayoutError: For a corrupt archive, a nested archive beyond one
            level, or an exceeded bound.
    """
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = sorted(archive.infolist(), key=lambda info: info.filename)
            # Count every file member before reading it, so a bound is enforced
            # from the declared sizes; then route it by its kind: a member
            # archive is opened one level deep, a CSV is kept, any other file is
            # listed as ignored.
            for info in members:
                if info.is_dir():
                    continue
                name = prefix + _normalize_name(info.filename)
                collector.count(info.file_size)
                if _is_zip(name):
                    if not allow_nested:
                        raise ExportLayoutError(
                            "the export nests archives deeper than one level",
                            file_name=name,
                        )
                    _read_archive(
                        archive.read(info),
                        prefix=f"{name}/",
                        allow_nested=False,
                        collector=collector,
                    )
                elif _is_csv(name):
                    collector.csv_entries.append(ExportEntry(name, archive.read(info)))
                else:
                    collector.other_names.append(name)
    except _ARCHIVE_ERRORS as error:
        archive_name = prefix.rstrip("/") or "the archive"
        raise ExportLayoutError(
            f"{archive_name} is not a readable ZIP archive"
        ) from error


def read_file_bytes(path: str) -> bytes:
    """Read one file from disk; the production default of ``read_bytes``.

    Args:
        path: The file path.

    Returns:
        The file bytes.

    Raises:
        OSError: When the file cannot be read.
    """
    return Path(path).read_bytes()


def list_files(root: str) -> list[str]:
    """List every file below a folder; the production default of ``list_files``.

    Args:
        root: The folder path.

    Returns:
        The file paths relative to ``root`` with ``/`` separators, sorted.
    """
    names: list[str] = []
    # Walk the whole tree, because the export keeps its CSV files in nested
    # folders, and record each file relative to the root.
    for folder, _subfolders, files in walk(root):
        # Record every file of this folder as a normalized relative name.
        for file_name in files:
            names.append(_normalize_name(relpath(join(folder, file_name), root)))
    return sorted(names)


class ZipExportSource:
    """An export delivered as one ZIP archive.

    The archive is read into memory once per ``read_entries`` call; one nested
    archive level is opened from memory. The source holds no open file.

    Attributes:
        path: The archive path.
    """

    def __init__(
        self, path: str, *, read_bytes: Callable[[str], bytes] = read_file_bytes
    ) -> None:
        """Create the source.

        Args:
            path: The archive path.
            read_bytes: Reads a file's bytes; injected for tests.
        """
        self.path = path
        self._read_bytes = read_bytes

    def read_entries(self) -> ExportContents:
        """Read the CSV entries of the archive.

        Returns:
            The CSV entries and the names of the other entries.

        Raises:
            OSError: When the archive file cannot be read.
            ExportLayoutError: For a corrupt archive, a nested level beyond one,
                an exceeded bound, or no CSV entry.
        """
        collector = _EntryCollector()
        _read_archive(
            self._read_bytes(self.path),
            prefix="",
            allow_nested=True,
            collector=collector,
        )
        return collector.contents()


class DirectoryExportSource:
    """An export extracted into a folder.

    Every file below the folder is an entry; a ZIP file in the folder is opened
    from memory as the one permitted nested level.

    Attributes:
        root: The folder path.
    """

    def __init__(
        self,
        root: str,
        *,
        list_files: Callable[[str], Sequence[str]] = list_files,
        read_bytes: Callable[[str], bytes] = read_file_bytes,
    ) -> None:
        """Create the source.

        Args:
            root: The folder path.
            list_files: Lists the relative file paths below a folder.
            read_bytes: Reads a file's bytes; injected for tests.
        """
        self.root = root
        self._list_files = list_files
        self._read_bytes = read_bytes

    def read_entries(self) -> ExportContents:
        """Read the CSV entries of the folder.

        Returns:
            The CSV entries and the names of the other entries.

        Raises:
            OSError: When a file cannot be listed or read.
            ExportLayoutError: For a corrupt archive in the folder, a nested level
                beyond one, an exceeded bound, or no CSV entry.
        """
        collector = _EntryCollector()
        root = self.root.replace("\\", "/")
        # Route each file by its kind; only CSV and ZIP files are read, and each
        # read file is counted against the bounds with its actual size.
        for relative in sorted(self._list_files(self.root)):
            name = _normalize_name(relative)
            if _is_zip(name):
                data = self._read_bytes(posixpath.join(root, name))
                collector.count(len(data))
                _read_archive(
                    data, prefix=f"{name}/", allow_nested=False, collector=collector
                )
            elif _is_csv(name):
                data = self._read_bytes(posixpath.join(root, name))
                collector.count(len(data))
                collector.csv_entries.append(ExportEntry(name, data))
            else:
                collector.count(0)
                collector.other_names.append(name)
        return collector.contents()
