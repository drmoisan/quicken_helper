"""Reads of the grocery settings and of the optional BLS API key.

``GrocerySettingsReader`` gives the grocery adapters the six ``grocery``
settings as zero-argument operations, so that every adapter reads the current
value when it runs and nothing is read when the reader is built. A path
setting that is not stored resolves under the ``grocery`` folder of the user
data directory.

The BLS registration key is optional. It is read from the credential store
under ``BLS_API_KEY``; an absent key, a blank key, and an unreachable
credential store all read as no key, which selects BLS API v1. This module
never stores a key and never asks for one.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING

from quicken_helper.credentials.store import (
    CredentialKey,
    CredentialStoreUnavailableError,
)
from quicken_helper.grocery.bls import BlsConfig

if TYPE_CHECKING:
    from pathlib import Path

    from quicken_helper.credentials.store import CredentialStore
    from quicken_helper.settings.model import GrocerySettings
    from quicken_helper.settings.store import SettingsSnapshot

__all__ = [
    "BLS_API_KEY",
    "GROCERY_DIR_NAME",
    "LISTS_FILE_NAME",
    "OVERRIDES_FILE_NAME",
    "GrocerySettingsReader",
]

_LOGGER = logging.getLogger(__name__)

BLS_API_KEY = CredentialKey("quicken_helper/bls", "api_key")
GROCERY_DIR_NAME = "grocery"
LISTS_FILE_NAME = "grocery-lists.json"
OVERRIDES_FILE_NAME = "baseline-overrides.json"


class GrocerySettingsReader:
    """Reads the grocery settings and the BLS key when an operation asks.

    Purpose: one place that turns the stored ``grocery`` settings and the
    credential store into the values the grocery adapters need.

    Responsibilities: the six settings, the default location of the two
    grocery files, and the optional BLS key. It validates nothing; the
    settings store validates the settings file.

    Usage: construct with the three accessors and pass the bound methods to
    the adapters (``lists_path`` to the list store, ``overrides_path`` to the
    override table, ``bls_config`` to the BLS source, ``analysis_enabled`` to
    the service). No accessor is called at construction.

    Flow: each method calls the settings accessor once and returns one value;
    a path method also calls the data-directory accessor when no path is
    stored; ``bls_config`` also reads the credential store.

    Invariants: a returned path is never empty; a key is ``None`` or a
    non-blank string.

    Side effects: reads the settings file and the credential store through
    the accessors; one ``warning`` log record, without the key, when the
    credential store is unreachable.
    """

    def __init__(
        self,
        *,
        read_settings: Callable[[], SettingsSnapshot],
        credentials: Callable[[], CredentialStore],
        data_dir: Callable[[], Path],
    ) -> None:
        """Store the accessors without calling them.

        Args:
            read_settings: Returns the current settings snapshot.
            credentials: Returns the credential store.
            data_dir: Returns the user data directory.

        Returns:
            None
        """
        self._read_settings = read_settings
        self._credentials = credentials
        self._data_dir = data_dir

    def _grocery(self) -> GrocerySettings:
        """Return the ``grocery`` section of the current settings."""
        return self._read_settings().settings.grocery

    def _resolved(self, stored: str | None, file_name: str) -> str:
        """Return a stored path, or the default location of ``file_name``.

        Args:
            stored: The stored path setting, or ``None`` when not set.
            file_name: The default file name under the grocery folder.

        Returns:
            str: The stored path unchanged, or
            ``<data dir>/grocery/<file_name>``.
        """
        if stored is not None:
            return stored
        return str(self._data_dir() / GROCERY_DIR_NAME / file_name)

    def analysis_enabled(self) -> bool:
        """Return the ``grocery.analysis_enabled`` setting."""
        return self._grocery().analysis_enabled

    def lists_path(self) -> str:
        """Return the location of the working grocery list file."""
        return self._resolved(self._grocery().lists_path, LISTS_FILE_NAME)

    def overrides_path(self) -> str:
        """Return the location of the baseline override table."""
        return self._resolved(self._grocery().overrides_path, OVERRIDES_FILE_NAME)

    def bls_api_key(self) -> str | None:
        """Return the stored BLS registration key, or ``None``.

        Returns:
            str | None: The key; ``None`` when no key is stored, the stored
            key is blank, or the credential store cannot be reached.

        Side effects:
            Logs one warning, without the key, when the store is unreachable.
        """
        try:
            secret = self._credentials().get(BLS_API_KEY)
        except CredentialStoreUnavailableError:
            # The key is optional: an unreachable vault only means that the
            # keyless API v1 is used, so the lookup continues.
            _LOGGER.warning(
                "Credential store is unavailable; the BLS source uses API v1."
            )
            return None
        if secret is None or not secret.strip():
            return None
        return secret

    def bls_config(self) -> BlsConfig:
        """Return the settings of the BLS source with the optional key.

        Returns:
            BlsConfig: The enabled switch, area code, and refresh age of the
            settings, and the key of the credential store (``None`` selects
            API v1).
        """
        grocery = self._grocery()
        return BlsConfig(
            enabled=grocery.bls_enabled,
            area_code=grocery.bls_area_code,
            refresh_days=grocery.price_cache_refresh_days,
            api_key=self.bls_api_key(),
        )
