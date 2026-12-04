"""Per-user settings of the desktop application.

- ``paths``: data-directory resolution and file names.
- ``model``: the frozen settings dataclasses and their defaults.
- ``validation``: parsing, serialization, and partial updates.
- ``store``: the settings file store with an injected file system.

Nothing is read or written at import time.
"""

from quicken_helper.settings.model import (
    DEFAULT_SETTINGS,
    RETAILER_IDS,
    CategorizationSettings,
    GrocerySettings,
    OrdersSettings,
    PostgresSettings,
    RetailerId,
    RetailerSettings,
    RetailersSettings,
    Settings,
    SplitsSettings,
    StorageSettings,
    retailer_settings,
)
from quicken_helper.settings.paths import (
    DATA_DIR_ENV,
    SETTINGS_FILE_NAME,
    SQLITE_FILE_NAME,
    SettingsPathError,
    resolve_data_dir,
)

__all__ = [
    "DATA_DIR_ENV",
    "DEFAULT_SETTINGS",
    "RETAILER_IDS",
    "SETTINGS_FILE_NAME",
    "SQLITE_FILE_NAME",
    "CategorizationSettings",
    "GrocerySettings",
    "OrdersSettings",
    "PostgresSettings",
    "RetailerId",
    "RetailerSettings",
    "RetailersSettings",
    "Settings",
    "SettingsPathError",
    "SplitsSettings",
    "StorageSettings",
    "resolve_data_dir",
    "retailer_settings",
]
