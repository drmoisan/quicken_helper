"""Locations of the per-user settings file and the default SQLite database.

The data directory is resolved from an explicit override, the
``QUICKEN_HELPER_DATA_DIR`` environment variable, ``%APPDATA%/quicken_helper`` on
Windows, and ``$XDG_DATA_HOME/quicken_helper`` or ``~/.local/share/quicken_helper``
on other hosts. The environment is passed in, so the function reads no process
state other than ``os.name`` when the host kind is not given.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

SETTINGS_FILE_NAME = "settings.json"
SQLITE_FILE_NAME = "quicken_helper.sqlite3"
DATA_DIR_ENV = "QUICKEN_HELPER_DATA_DIR"
APP_DIR_NAME = "quicken_helper"


class SettingsPathError(Exception):
    """Raised when no data directory can be resolved from the inputs.

    The message names the inputs that were tried; it never holds a secret.
    """


def _non_blank(environ: Mapping[str, str], name: str) -> str | None:
    """Return the environment value of ``name`` when it holds a non-blank value.

    Args:
        environ: The environment mapping to read.
        name: The variable name.

    Returns:
        str | None: The value, or ``None`` when it is missing, empty, or whitespace.
    """
    value = environ.get(name, "")
    return value if value.strip() else None


def resolve_data_dir(
    environ: Mapping[str, str],
    *,
    override: Path | None = None,
    home: Path | None = None,
    is_windows: bool | None = None,
) -> Path:
    """Return the per-user data directory following the documented precedence.

    Args:
        environ: The environment mapping (for example ``os.environ``).
        override: An explicit directory that takes precedence over everything.
        home: The user's home directory for the non-Windows fallback; ``None``
            uses ``Path.home()``.
        is_windows: The host kind; ``None`` detects it from ``os.name``.

    Returns:
        Path: The resolved data directory (not created).

    Raises:
        SettingsPathError: When no location resolves (for example a Windows host
            without ``APPDATA``, or a home directory that cannot be determined).
    """
    # The precedence is fixed: an explicit override, then the environment
    # variable, then the host-specific per-user location.
    if override is not None:
        return override
    configured = _non_blank(environ, DATA_DIR_ENV)
    if configured is not None:
        return Path(configured)
    windows = os.name == "nt" if is_windows is None else is_windows
    if windows:
        appdata = _non_blank(environ, "APPDATA")
        if appdata is None:
            raise SettingsPathError(
                f"No data directory: {DATA_DIR_ENV} and APPDATA are not set."
            )
        return Path(appdata) / APP_DIR_NAME
    # Non-Windows hosts follow the XDG base directory convention, falling back
    # to the conventional location under the home directory.
    xdg = _non_blank(environ, "XDG_DATA_HOME")
    if xdg is not None:
        return Path(xdg) / APP_DIR_NAME
    try:
        base = home if home is not None else Path.home()
    except RuntimeError as error:
        raise SettingsPathError(
            f"No data directory: {DATA_DIR_ENV} and XDG_DATA_HOME are not set and "
            "the home directory cannot be determined."
        ) from error
    return base / ".local" / "share" / APP_DIR_NAME
