"""Unit tests for quicken_helper.categories.file_store.LocalFileStore.

Every file-system call is replaced at the module's import location, so no test
touches the disk.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import quicken_helper.categories.file_store as file_store
from quicken_helper.categories.file_store import LocalFileStore

TARGET = Path("data") / "categories-definition.xml"


def test_read_returns_none_for_absent_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """An absent file reads as None."""

    # Arrange
    def missing(self: Path) -> bytes:
        """Raise FileNotFoundError like an absent file."""
        raise FileNotFoundError(str(self))

    monkeypatch.setattr(file_store.Path, "read_bytes", missing)

    # Act
    result = LocalFileStore().read_bytes(TARGET)

    # Assert
    assert result is None


def test_read_returns_file_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    """An existing file returns its bytes."""
    # Arrange
    seen: list[Path] = []

    def present(self: Path) -> bytes:
        """Return fixed content and record the path."""
        seen.append(self)
        return b"<MECECategories/>"

    monkeypatch.setattr(file_store.Path, "read_bytes", present)

    # Act
    result = LocalFileStore().read_bytes(TARGET)

    # Assert
    assert result == b"<MECECategories/>"
    assert seen == [TARGET]


def test_read_propagates_other_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    """A read failure other than absence raises OSError."""

    # Arrange
    def denied(self: Path) -> bytes:
        """Raise PermissionError like a locked file."""
        raise PermissionError(str(self))

    monkeypatch.setattr(file_store.Path, "read_bytes", denied)

    # Act / Assert
    with pytest.raises(PermissionError):
        LocalFileStore().read_bytes(TARGET)


def test_write_creates_directory_writes_sibling_then_replaces(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A write creates the directory, writes the sibling, then replaces the target."""
    # Arrange
    calls: list[tuple[str, object, object]] = []

    def fake_mkdir(self: Path, parents: bool = False, exist_ok: bool = False) -> None:
        """Record the directory creation."""
        calls.append(("mkdir", self, (parents, exist_ok)))

    def fake_write(self: Path, data: bytes) -> int:
        """Record the sibling write."""
        calls.append(("write", self, data))
        return len(data)

    def fake_replace(source: Path, destination: Path) -> None:
        """Record the replace."""
        calls.append(("replace", source, destination))

    monkeypatch.setattr(file_store.Path, "mkdir", fake_mkdir)
    monkeypatch.setattr(file_store.Path, "write_bytes", fake_write)
    monkeypatch.setattr(file_store.os, "replace", fake_replace)
    sibling = Path("data") / "categories-definition.xml.tmp"

    # Act
    LocalFileStore().write_bytes(TARGET, b"new")

    # Assert
    assert calls == [
        ("mkdir", Path("data"), (True, True)),
        ("write", sibling, b"new"),
        ("replace", sibling, TARGET),
    ]
