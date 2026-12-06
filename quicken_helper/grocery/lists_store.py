"""The working list file: first-use copy, validated load, and save (FR-17).

``FileGroceryListStore`` implements the ``GroceryListStore`` port over
injected read, write, and exists seams, so the module opens no file itself
except the shipped default list, which it reads as a package resource. The
last valid text of the working file is kept in a backup file beside it, so
that an invalid edit never replaces the user's lists with the shipped
default. Log records carry neither the list path nor any item description.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from importlib import resources

from quicken_helper.grocery.list_schema import (
    ListValidationError,
    lists_to_text,
    parse_lists_text,
)
from quicken_helper.grocery.model import GroceryLists, LoadedLists

__all__ = ["BACKUP_SUFFIX", "FileGroceryListStore", "read_default_text"]

_LOGGER = logging.getLogger(__name__)

# Suffix of the backup file that holds the last valid text of the working
# list file; the backup lies beside the working file.
BACKUP_SUFFIX = ".last-valid"

_DEFAULT_RESOURCE = ("data", "grocery-lists.default.json")


def read_default_text() -> str:
    """Return the text of the shipped default list file.

    Returns:
        str: The content of ``data/grocery-lists.default.json``, read as a
        package resource so that it is also found in the frozen sidecar.
    """
    resource = resources.files("quicken_helper.grocery").joinpath(*_DEFAULT_RESOURCE)
    return resource.read_text(encoding="utf-8")


class FileGroceryListStore:
    """List store over a user-data file reached through injected seams.

    Purpose: give the analysis the active lists and persist corrections.

    Usage: construct with a path accessor and the three file seams; call
    ``load`` before each use of the lists and ``save`` after a correction.
    Nothing is read or written at construction.

    Flow of ``load``: when no file exists at the path, the default resource
    is written there (first use). The file text is validated; the text of a
    valid file is kept in the backup file beside it (the path plus
    ``BACKUP_SUFFIX``). An invalid file is rejected: the lists of the backup
    stay active (the shipped default when no valid backup exists) and the
    validation error is returned for the result flags.

    Invariants: the store keeps no state between calls, so the last valid
    lists survive a new store instance and a new process; the backup always
    holds text that passed validation when it was written.

    Side effects: writes the working file on first use and on ``save``;
    writes the backup file after a valid load whose text differs from the
    backup and on ``save``; logs one ``warning`` per rejected file.
    """

    def __init__(
        self,
        path: Callable[[], str],
        *,
        read_text: Callable[[str], str],
        write_text: Callable[[str, str], None],
        exists: Callable[[str], bool],
        default_text: Callable[[], str] = read_default_text,
    ) -> None:
        """Store the seams.

        Args:
            path: Returns the configured location of the working list file.
            read_text: Returns the text of the file at a location.
            write_text: Writes text to a location, creating what it needs.
            exists: Returns whether a file exists at a location.
            default_text: Returns the text of the default list.

        Returns:
            None
        """
        self._path = path
        self._read_text = read_text
        self._write_text = write_text
        self._exists = exists
        self._default_text = default_text

    def load(self) -> LoadedLists:
        """Return the active lists, copying the default file on first use.

        Returns:
            LoadedLists: The lists of a valid file; for an invalid file, the
            last valid lists and the validation error.

        Side effects:
            Writes the default text when no working file exists; writes the
            backup when the valid text differs from it; logs a warning when
            the file is rejected.
        """
        path = self._path()
        if self._exists(path):
            text = self._read_text(path)
        else:
            text = self._default_text()
            self._write_text(path, text)
        try:
            lists = parse_lists_text(text)
        except ListValidationError as error:
            _LOGGER.warning(
                "Grocery list file failed validation; the previous valid "
                "copy stays active."
            )
            return LoadedLists(lists=self._last_valid(path), error=str(error))
        backup = path + BACKUP_SUFFIX
        # Keep the valid text as the backup; an unchanged backup is not
        # written again, so a load of an unchanged file writes nothing.
        if not self._exists(backup) or self._read_text(backup) != text:
            self._write_text(backup, text)
        return LoadedLists(lists=lists)

    def _last_valid(self, path: str) -> GroceryLists:
        """Return the lists that stay active when the working file is rejected.

        Args:
            path: The location of the working list file.

        Returns:
            GroceryLists: The lists of the backup file when it exists and is
            valid; otherwise the shipped default.

        Side effects:
            Logs a warning when the backup file is rejected.
        """
        backup = path + BACKUP_SUFFIX
        if self._exists(backup):
            try:
                return parse_lists_text(self._read_text(backup))
            except ListValidationError:
                # The backup was edited or damaged outside the application;
                # the shipped default is the only remaining valid copy.
                _LOGGER.warning(
                    "Grocery list backup failed validation; the default list "
                    "is used."
                )
        return parse_lists_text(self._default_text())

    def save(self, lists: GroceryLists) -> None:
        """Write ``lists`` as the working list file and as the backup.

        Args:
            lists: The lists to store.

        Returns:
            None

        Side effects:
            Writes both files through the write seam.
        """
        path = self._path()
        text = lists_to_text(lists)
        self._write_text(path, text)
        self._write_text(path + BACKUP_SUFFIX, text)
