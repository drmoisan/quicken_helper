"""Tests for ``StorageSelector`` while the settings file is invalid.

An invalid settings file must never select or rewrite storage: the selector
reports ``unavailable``, calls no engine factory method, and writes nothing.
"""

from __future__ import annotations

import json

import pytest
from selection_fakes import SETTINGS_PATH, make_selector

from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.storage.selection import StorageStatus

INVALID_POSTGRES_DOCUMENT: dict[str, object] = {
    "storage": {"engine": "postgres", "postgres": {"port": 70000}}
}
INVALID_SQLITE_DOCUMENT: dict[str, object] = {
    "storage": {"engine": "sqlite"},
    "orders": {"sync_start_date": "not-a-date"},
}
INVALID_STATUS = StorageStatus(
    "sqlite", "unavailable", "settings file is invalid", (), "available"
)


@pytest.mark.parametrize(
    "document",
    [INVALID_POSTGRES_DOCUMENT, INVALID_SQLITE_DOCUMENT],
    ids=["names-postgres", "names-sqlite"],
)
def test_invalid_settings_file_reports_unavailable_without_engine(
    document: dict[str, object],
) -> None:
    """An invalid file yields ``unavailable`` with no engine call and no write."""
    # Arrange
    selector, factory, settings, file_system = make_selector(settings_document=document)
    original = file_system.files[SETTINGS_PATH]
    assert settings.load().source == "invalid_file"

    # Act
    status = selector.status()

    # Assert
    assert status == INVALID_STATUS
    assert factory.calls == []
    assert file_system.writes == []
    assert file_system.files[SETTINGS_PATH] == original


def test_invalid_settings_file_database_raises_without_engine() -> None:
    """``database()`` raises ``StorageUnavailableError`` for an invalid file."""
    # Arrange
    selector, factory, _, file_system = make_selector(
        settings_document=INVALID_POSTGRES_DOCUMENT
    )

    # Act / Assert
    with pytest.raises(StorageUnavailableError):
        selector.database()
    assert selector.cached_status() == INVALID_STATUS
    assert factory.calls == []
    assert file_system.writes == []


def test_refresh_after_corrected_file_reports_ready() -> None:
    """After the file is corrected and reloaded, a refresh probes SQLite once."""
    # Arrange
    selector, factory, settings, file_system = make_selector(
        settings_document=INVALID_POSTGRES_DOCUMENT
    )
    assert selector.status().state == "unavailable"
    file_system.files[SETTINGS_PATH] = json.dumps({"storage": {"engine": "sqlite"}})
    settings.load()

    # Act
    status = selector.status(refresh=True)

    # Assert
    assert status.state == "ready"
    assert [call[0] for call in factory.calls] == ["sqlite"]
