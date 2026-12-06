"""Tests of the working list file store in ``grocery.lists_store``.

Every file operation goes through in-memory seams; no test touches the
filesystem except the read of the shipped default resource.
"""

from __future__ import annotations

import json
import logging

import pytest

from quicken_helper.grocery.lists import apply_correction, parse_lists_text
from quicken_helper.grocery.lists_store import (
    BACKUP_SUFFIX,
    FileGroceryListStore,
    read_default_text,
)
from quicken_helper.grocery.model import GroceryClass
from tests.grocery.grocery_lists_support import default_lists, document

_PATH = "synthetic-data/grocery/grocery-lists.json"
_BACKUP = _PATH + BACKUP_SUFFIX


class _MemoryFiles:
    """In-memory read, write, and exists seams that record each write."""

    def __init__(self, files: dict[str, str] | None = None) -> None:
        """Hold the files by path."""
        self.files: dict[str, str] = dict(files or {})
        self.writes: list[tuple[str, str]] = []

    def read(self, path: str) -> str:
        """Return the text at ``path``."""
        return self.files[path]

    def write(self, path: str, text: str) -> None:
        """Record the write and store the text."""
        self.writes.append((path, text))
        self.files[path] = text

    def exists(self, path: str) -> bool:
        """Return whether ``path`` holds a file."""
        return path in self.files


def _store(files: _MemoryFiles) -> FileGroceryListStore:
    """Return a store over the in-memory seams."""
    return FileGroceryListStore(
        lambda: _PATH,
        read_text=files.read,
        write_text=files.write,
        exists=files.exists,
    )


def _invalid_documents() -> list[str]:
    """Return the text of two invalid edits of the synthetic document."""
    wrong_version = document()
    wrong_version["schema_version"] = 2
    missing_list = document()
    del missing_list["necessary"]
    return [json.dumps(wrong_version), json.dumps(missing_list)]


def test_construction_touches_no_seam() -> None:
    """Constructing the store reads and writes nothing."""
    # Arrange
    files = _MemoryFiles()

    # Act
    _store(files)

    # Assert
    assert files.writes == []
    assert files.files == {}


def test_first_use_copies_default_resource() -> None:
    """With no working file, the default text is written to the path."""
    # Arrange
    files = _MemoryFiles()
    store = _store(files)

    # Act
    loaded = store.load()

    # Assert: the working file is written once, then its backup.
    assert files.writes == [
        (_PATH, read_default_text()),
        (_BACKUP, read_default_text()),
    ]
    assert loaded.lists == default_lists()
    assert loaded.error is None


def test_valid_load_returns_list() -> None:
    """An existing valid file is loaded and not rewritten."""
    # Arrange
    text = json.dumps(document())
    files = _MemoryFiles({_PATH: text})
    store = _store(files)

    # Act
    loaded = store.load()

    # Assert
    assert loaded.lists == parse_lists_text(text)
    assert loaded.error is None
    # Only the backup is written; the working file is not rewritten.
    assert files.writes == [(_BACKUP, text)]
    assert files.files[_PATH] == text


@pytest.mark.parametrize("invalid_text", _invalid_documents())
def test_invalid_edit_keeps_previous_copy_and_reports_error(invalid_text: str) -> None:
    """An invalid edit is rejected; the previous valid copy stays active."""
    # Arrange
    valid_text = json.dumps(document())
    files = _MemoryFiles({_PATH: valid_text})
    store = _store(files)
    previous = store.load().lists

    # Act
    files.files[_PATH] = invalid_text
    loaded = store.load()

    # Assert
    assert loaded.lists == previous
    assert loaded.error is not None
    assert "schema_version" in loaded.error or "necessary" in loaded.error
    assert files.files[_PATH] == invalid_text
    # The only write is the backup of the first, valid load.
    assert files.writes == [(_BACKUP, valid_text)]


def test_invalid_file_without_previous_copy_uses_default() -> None:
    """An invalid file with no earlier valid load falls back to the default."""
    # Arrange
    files = _MemoryFiles({_PATH: "{not json"})
    store = _store(files)

    # Act
    loaded = store.load()
    again = store.load()

    # Assert
    assert loaded.lists == default_lists()
    assert loaded.error == "list file is not valid JSON"
    assert again.lists == default_lists()


def test_invalid_edit_logs_warning_without_path_or_description(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A rejected file logs one warning with no path and no item text."""
    # Arrange
    edited = document()
    edited["necessary"] = [{"canonical": "synthetic sparkle fruit", "aliases": 5}]
    files = _MemoryFiles({_PATH: json.dumps(edited)})
    store = _store(files)

    # Act
    with caplog.at_level(logging.DEBUG, logger="quicken_helper.grocery.lists_store"):
        loaded = store.load()

    # Assert
    assert loaded.error is not None
    assert "synthetic sparkle fruit" not in loaded.error
    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert _PATH not in message
    assert "synthetic sparkle fruit" not in message
    assert "lettuce" not in message


def test_save_writes_through_write_seam() -> None:
    """Saving writes the serialized lists and makes them the active copy."""
    # Arrange
    files = _MemoryFiles({_PATH: json.dumps(document())})
    store = _store(files)
    corrected = apply_correction(
        store.load().lists, "green leaf head", GroceryClass.NECESSARY, "lettuce"
    )

    # Act
    store.save(corrected)
    reloaded = store.load()
    files.files[_PATH] = "{not json"
    after_invalid = store.load()

    # Assert: the backup of the first load, then the save to both files.
    # Collect the written paths in write order.
    assert [path for path, _ in files.writes] == [_BACKUP, _PATH, _BACKUP]
    assert parse_lists_text(files.writes[1][1]) == corrected
    assert files.writes[2][1] == files.writes[1][1]
    assert reloaded.lists == corrected
    assert after_invalid.lists == corrected
    assert after_invalid.error is not None


def test_invalid_file_uses_the_backup_across_store_instances() -> None:
    """A new store instance returns the user's last valid lists, not the default."""
    # Arrange
    user_text = json.dumps(document())
    files = _MemoryFiles({_PATH: user_text})
    _store(files).load()
    files.files[_PATH] = "{not json"

    # Act
    loaded = _store(files).load()

    # Assert
    assert loaded.error == "list file is not valid JSON"
    assert loaded.lists == parse_lists_text(user_text)
    assert loaded.lists != default_lists()


def test_valid_load_writes_the_backup_once() -> None:
    """Two loads of an unchanged valid file write the backup one time."""
    # Arrange
    text = json.dumps(document())
    files = _MemoryFiles({_PATH: text})

    # Act
    _store(files).load()
    _store(files).load()

    # Assert
    assert files.writes == [(_BACKUP, text)]


def test_invalid_backup_falls_back_to_default(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An invalid working file with an invalid backup uses the shipped default."""
    # Arrange
    files = _MemoryFiles({_PATH: "{not json", _BACKUP: "{also not json"})
    store = _store(files)

    # Act
    with caplog.at_level(logging.DEBUG, logger="quicken_helper.grocery.lists_store"):
        loaded = store.load()

    # Assert
    assert loaded.lists == default_lists()
    assert loaded.error == "list file is not valid JSON"
    assert files.writes == []
    # One warning per rejected file, neither with the path.
    messages = [record.getMessage() for record in caplog.records]
    assert len(messages) == 2
    assert all(_PATH not in message for message in messages)
