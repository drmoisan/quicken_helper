"""Tests for ``quicken_helper.settings.paths.resolve_data_dir``."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quicken_helper.settings import paths
from quicken_helper.settings.paths import (
    DATA_DIR_ENV,
    SETTINGS_FILE_NAME,
    SQLITE_FILE_NAME,
    SettingsPathError,
    resolve_data_dir,
)


def test_resolve_data_dir_prefers_override() -> None:
    """An explicit override wins over every environment variable."""
    # Arrange
    environ = {DATA_DIR_ENV: "/synthetic/env", "APPDATA": "/synthetic/appdata"}

    # Act
    result = resolve_data_dir(environ, override=Path("/synthetic/override"))

    # Assert
    assert result == Path("/synthetic/override")
    assert SETTINGS_FILE_NAME == "settings.json"
    assert SQLITE_FILE_NAME == "quicken_helper.sqlite3"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("/synthetic/env", Path("/synthetic/env")),
        ("", Path("/synthetic/appdata") / "quicken_helper"),
        ("   ", Path("/synthetic/appdata") / "quicken_helper"),
    ],
)
def test_resolve_data_dir_uses_env_value_when_not_blank(
    value: str, expected: Path
) -> None:
    """A non-blank environment value wins; a blank one falls through to APPDATA."""
    # Arrange
    environ = {DATA_DIR_ENV: value, "APPDATA": "/synthetic/appdata"}

    # Act
    result = resolve_data_dir(environ, is_windows=True)

    # Assert
    assert result == expected


def test_resolve_data_dir_uses_appdata_on_windows() -> None:
    """Windows hosts use ``%APPDATA%/quicken_helper``."""
    # Arrange
    environ = {"APPDATA": "/synthetic/appdata", "XDG_DATA_HOME": "/synthetic/xdg"}

    # Act
    result = resolve_data_dir(environ, is_windows=True)

    # Assert
    assert result == Path("/synthetic/appdata") / "quicken_helper"


def test_resolve_data_dir_uses_xdg_then_home_on_other_hosts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Other hosts use XDG_DATA_HOME, then the home fallback (given or detected)."""
    # Arrange
    home = Path("/synthetic/home")
    monkeypatch.setattr(paths.Path, "home", staticmethod(lambda: home))

    # Act
    with_xdg = resolve_data_dir({"XDG_DATA_HOME": "/synthetic/xdg"}, is_windows=False)
    with_home = resolve_data_dir({}, home=Path("/synthetic/given"), is_windows=False)
    detected_home = resolve_data_dir({"XDG_DATA_HOME": " "}, is_windows=False)

    # Assert
    assert with_xdg == Path("/synthetic/xdg") / "quicken_helper"
    assert with_home == Path("/synthetic/given") / ".local" / "share" / "quicken_helper"
    assert detected_home == home / ".local" / "share" / "quicken_helper"


def test_resolve_data_dir_raises_when_nothing_resolves(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A Windows host without APPDATA, or an unknown home, raises SettingsPathError."""

    # Arrange
    def no_home() -> Path:
        """Simulate a host whose home directory cannot be determined."""
        raise RuntimeError("no home")

    monkeypatch.setattr(paths.Path, "home", staticmethod(no_home))

    # Act / Assert
    with pytest.raises(SettingsPathError, match="APPDATA"):
        resolve_data_dir({}, is_windows=True)
    with pytest.raises(SettingsPathError, match="home directory"):
        resolve_data_dir({}, is_windows=False)


@pytest.mark.parametrize(
    ("os_name", "expected"),
    [
        ("nt", Path("/synthetic/appdata") / "quicken_helper"),
        ("posix", Path("/synthetic/xdg") / "quicken_helper"),
    ],
)
def test_resolve_data_dir_detects_host_from_os_name_by_default(
    monkeypatch: pytest.MonkeyPatch, os_name: str, expected: Path
) -> None:
    """With ``is_windows`` omitted, the host kind comes from ``os.name``."""
    # Arrange
    monkeypatch.setattr(paths, "os", SimpleNamespace(name=os_name))
    environ = {"APPDATA": "/synthetic/appdata", "XDG_DATA_HOME": "/synthetic/xdg"}

    # Act
    result = resolve_data_dir(environ)

    # Assert
    assert result == expected
