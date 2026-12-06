"""Tests of ``quicken_helper.grocery.grocery_settings``.

The settings come from a ``SettingsStore`` over an in-memory file system and
the key from an in-memory credential store. Every value is synthetic; no test
reads a file or opens a connection.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from quicken_helper.credentials.store import CredentialKey, InMemoryCredentialStore
from quicken_helper.grocery.bls import V1_URL, V2_URL, BlsConfig, BlsPriceSource
from quicken_helper.grocery.grocery_settings import (
    BLS_API_KEY,
    GrocerySettingsReader,
)
from quicken_helper.grocery.model import BaselineQuery
from quicken_helper.settings.model import DEFAULT_SETTINGS, GrocerySettings
from quicken_helper.settings.store import (
    InMemorySettingsFileSystem,
    SettingsSnapshot,
    SettingsStore,
)
from quicken_helper.settings.validation import settings_to_document
from tests.grocery.grocery_fakes import FakeRepository

DATA_DIR = Path("/synthetic/data")
SETTINGS_PATH = DATA_DIR / "settings.json"
SYNTHETIC_KEY = "synthetic-registration-key"
NOW = datetime(2026, 2, 10, 12, 0, tzinfo=UTC)
EGGS = BaselineQuery(
    name="eggs", bls_item="708111", unit="dozen", purchase_date=date(2026, 1, 15)
)
REPLY = json.dumps(
    {
        "status": "REQUEST_SUCCEEDED",
        "Results": {
            "series": [
                {
                    "seriesID": "APU0000708111",
                    "data": [{"year": "2026", "period": "M01", "value": "3.989"}],
                }
            ]
        },
    }
).encode("utf-8")
STORED = GrocerySettings(
    analysis_enabled=False,
    lists_path="/synthetic/custom/lists.json",
    overrides_path="/synthetic/custom/overrides.json",
    bls_enabled=False,
    bls_area_code="S100",
    price_cache_refresh_days=30,
)


@dataclass
class Accessors:
    """Recording accessors over in-memory stores.

    Attributes:
        store: The settings store over the in-memory file system.
        credentials: The in-memory credential store.
        calls: The name of every accessor call, in order.
    """

    store: SettingsStore
    credentials: InMemoryCredentialStore
    calls: list[str] = field(default_factory=list[str])

    def read_settings(self) -> SettingsSnapshot:
        """Record the call and load the settings."""
        self.calls.append("read_settings")
        return self.store.load()

    def credential_store(self) -> InMemoryCredentialStore:
        """Record the call and return the credential store."""
        self.calls.append("credentials")
        return self.credentials

    def data_dir(self) -> Path:
        """Record the call and return the synthetic data directory."""
        self.calls.append("data_dir")
        return DATA_DIR

    def reader(self) -> GrocerySettingsReader:
        """Return a reader over the recording accessors."""
        return GrocerySettingsReader(
            read_settings=self.read_settings,
            credentials=self.credential_store,
            data_dir=self.data_dir,
        )


def make_accessors(
    grocery: GrocerySettings | None = None,
    *,
    key: str | None = None,
    unavailable: bool = False,
) -> Accessors:
    """Return accessors over a settings file and a credential store.

    Args:
        grocery: The stored ``grocery`` section; ``None`` stores no file.
        key: The stored BLS key; ``None`` stores no key.
        unavailable: Makes every credential operation raise.

    Returns:
        Accessors: The recording accessors.
    """
    file_system = InMemorySettingsFileSystem()
    if grocery is not None:
        document = settings_to_document(replace(DEFAULT_SETTINGS, grocery=grocery))
        file_system.files[SETTINGS_PATH] = json.dumps(document)
    credentials = InMemoryCredentialStore()
    if key is not None:
        credentials.set(BLS_API_KEY, key)
    credentials.unavailable = unavailable
    return Accessors(
        store=SettingsStore(path=SETTINGS_PATH, file_system=file_system),
        credentials=credentials,
    )


def requested_url(reader: GrocerySettingsReader) -> str:
    """Return the endpoint a BLS source over ``reader.bls_config`` requests.

    Args:
        reader: The settings reader under test.

    Returns:
        str: The URL of the single request of one lookup.
    """
    urls: list[str] = []

    def opener(url: str, body: bytes, timeout: float) -> bytes:
        """Record the URL and return the synthetic reply."""
        assert body
        assert timeout > 0
        urls.append(url)
        return REPLY

    source = BlsPriceSource(
        repository=FakeRepository(),
        config=reader.bls_config,
        opener=opener,
        clock=lambda: NOW,
    )
    source.lookup(EGGS)
    assert len(urls) == 1
    return urls[0]


def test_reader_calls_no_accessor_on_construction() -> None:
    """Building the reader reads no settings, credential, or data directory."""
    # Arrange
    accessors = make_accessors()

    # Act
    accessors.reader()

    # Assert
    assert accessors.calls == []


def test_defaults_without_settings_file() -> None:
    """Without a settings file every grocery setting has its spec default."""
    # Arrange
    reader = make_accessors().reader()

    # Act
    config = reader.bls_config()

    # Assert
    assert reader.analysis_enabled() is True
    assert Path(reader.lists_path()) == DATA_DIR / "grocery" / "grocery-lists.json"
    assert (
        Path(reader.overrides_path())
        == DATA_DIR / "grocery" / "baseline-overrides.json"
    )
    assert config == BlsConfig(
        enabled=True, area_code="0000", refresh_days=7, api_key=None
    )


def test_stored_non_default_values_are_returned() -> None:
    """A stored non-default value of each setting is returned unchanged."""
    # Arrange
    accessors = make_accessors(STORED)
    reader = accessors.reader()

    # Act
    config = reader.bls_config()

    # Assert
    assert reader.analysis_enabled() is False
    assert reader.lists_path() == "/synthetic/custom/lists.json"
    assert reader.overrides_path() == "/synthetic/custom/overrides.json"
    assert config.enabled is False
    assert config.area_code == "S100"
    assert config.refresh_days == 30
    assert "data_dir" not in accessors.calls


def test_bls_api_key_constant() -> None:
    """The key is stored under service ``quicken_helper/bls``, user ``api_key``."""
    # Arrange / Act
    key = BLS_API_KEY

    # Assert
    assert key == CredentialKey("quicken_helper/bls", "api_key")
    assert key.service == "quicken_helper/bls"
    assert key.username == "api_key"


def test_absent_key_selects_v1() -> None:
    """Without a stored key the BLS source requests API v1."""
    # Arrange
    reader = make_accessors().reader()

    # Act
    url = requested_url(reader)

    # Assert
    assert reader.bls_api_key() is None
    assert url == V1_URL


def test_stored_key_selects_v2() -> None:
    """A stored key is passed to the BLS source, which requests API v2."""
    # Arrange
    reader = make_accessors(key=SYNTHETIC_KEY).reader()

    # Act
    url = requested_url(reader)

    # Assert
    assert reader.bls_api_key() == SYNTHETIC_KEY
    assert url == V2_URL


@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_key_reads_as_no_key(blank: str) -> None:
    """A blank stored key reads as no key."""
    # Arrange
    reader = make_accessors(key=blank).reader()

    # Act
    key = reader.bls_api_key()

    # Assert
    assert key is None


def test_unavailable_credential_store_reads_as_no_key(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An unreachable credential store gives no key and API v1, without raising."""
    # Arrange
    accessors = make_accessors(key=SYNTHETIC_KEY, unavailable=True)
    reader = accessors.reader()
    caplog.set_level(logging.WARNING, logger="quicken_helper.grocery.grocery_settings")

    # Act
    url = requested_url(reader)

    # Assert
    assert reader.bls_api_key() is None
    assert url == V1_URL
    assert caplog.records
    assert SYNTHETIC_KEY not in caplog.text
