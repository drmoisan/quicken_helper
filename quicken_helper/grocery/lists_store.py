"""The working list file: first-use copy, validated load, and save (FR-17).

``FileGroceryListStore`` implements the ``GroceryListStore`` port over
injected read, write, and exists seams, so the module opens no file itself
except the shipped default list, which it reads as a package resource. Log
records carry neither the list path nor any item description.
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

__all__ = ["FileGroceryListStore", "read_default_text"]

_LOGGER = logging.getLogger(__name__)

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
    is written there (first use). The file text is validated; a valid file
    becomes the active copy. An invalid file is rejected: the previous valid
    copy stays active (the shipped default when no file was valid yet in this
    process) and the validation error is returned for the result flags.

    Side effects: writes the working file on first use and on ``save``; logs
    one ``warning`` per rejected load.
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
        self._active: GroceryLists | None = None

    def load(self) -> LoadedLists:
        """Return the active lists, copying the default file on first use.

        Returns:
            LoadedLists: The lists of a valid file; for an invalid file, the
            previous valid copy and the validation error.

        Side effects:
            Writes the default text when no working file exists; logs a
            warning when the file is rejected.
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
            return LoadedLists(lists=self._previous_valid(), error=str(error))
        self._active = lists
        return LoadedLists(lists=lists)

    def _previous_valid(self) -> GroceryLists:
        """Return the copy that stays active when the file is rejected.

        Returns:
            GroceryLists: The last lists that loaded or were saved in this
            process, or the shipped default when there is none.
        """
        if self._active is None:
            self._active = parse_lists_text(self._default_text())
        return self._active

    def save(self, lists: GroceryLists) -> None:
        """Write ``lists`` as the working list file and make them active.

        Args:
            lists: The lists to store.

        Returns:
            None

        Side effects:
            Writes the file through the write seam.
        """
        self._write_text(self._path(), lists_to_text(lists))
        self._active = lists
