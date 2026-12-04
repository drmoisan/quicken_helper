"""The byte-level file seam used for the working copy and the family profile.

``TextFileStore`` is the Protocol that ``CategoryConfiguration`` and
``FamilyProfileStore`` depend on; tests supply an in-memory implementation.
``LocalFileStore`` is the production implementation: it returns ``None`` for an
absent file and writes atomically by writing a sibling file in the same
directory and replacing the target with ``os.replace``.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol


class TextFileStore(Protocol):
    """Read and write whole files as bytes."""

    def read_bytes(self, path: Path) -> bytes | None:
        """Return the file content, or ``None`` when the file does not exist.

        Args:
            path: The file to read.

        Returns:
            The bytes, or ``None`` when absent.

        Raises:
            OSError: When the file exists but cannot be read.
        """
        ...

    def write_bytes(self, path: Path, data: bytes) -> None:
        """Replace the file content with ``data``.

        Args:
            path: The file to write.
            data: The new content.

        Raises:
            OSError: When the file cannot be written.
        """
        ...


class LocalFileStore:
    """The production ``TextFileStore`` over the local file system.

    Writes are atomic per file: the data goes to ``<name>.tmp`` in the same
    directory, which ``os.replace`` then moves over the target. The parent
    directory is created when missing.
    """

    def read_bytes(self, path: Path) -> bytes | None:
        """Return the file content, or ``None`` when the file does not exist.

        Args:
            path: The file to read.

        Returns:
            The bytes, or ``None`` when absent.

        Raises:
            OSError: When the file exists but cannot be read.
        """
        try:
            return path.read_bytes()
        except FileNotFoundError:
            return None

    def write_bytes(self, path: Path, data: bytes) -> None:
        """Write ``data`` to a sibling file and replace ``path`` with it.

        Args:
            path: The file to write.
            data: The new content.

        Raises:
            OSError: When the directory, the sibling file, or the replace fails.
        """
        path.parent.mkdir(parents=True, exist_ok=True)
        sibling = path.with_name(path.name + ".tmp")
        sibling.write_bytes(data)
        os.replace(sibling, path)
