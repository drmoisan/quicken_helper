"""Tests for the settings dataclasses and defaults in ``quicken_helper.settings.model``."""

from __future__ import annotations

import dataclasses
from datetime import date
from decimal import Decimal
from typing import cast

import pytest

from quicken_helper.settings.model import (
    DEFAULT_SETTINGS,
    RETAILER_IDS,
    GrocerySettings,
    PostgresSettings,
    RetailerId,
    RetailerSettings,
    RetailersSettings,
    Settings,
    retailer_settings,
)


def test_default_settings_match_config_table() -> None:
    """Every default equals the value of the spec Config keys table."""
    # Arrange
    settings = DEFAULT_SETTINGS

    # Act
    storage = settings.storage

    # Assert
    assert settings.schema_version == 1
    assert storage.engine == "sqlite"
    assert storage.sqlite_path is None
    assert storage.postgres == PostgresSettings(
        host="127.0.0.1",
        port=55432,
        database="quicken_helper",
        user="quicken_helper",
        connect_timeout_seconds=5,
    )
    assert storage.database_id is None
    assert settings.orders.sync_start_date == date(2025, 1, 1)
    assert settings.retailers.amazon.store_password is False
    assert settings.retailers.target.store_password is False
    assert settings.retailers.walmart.store_password is False
    assert settings.categorization.model is None
    assert settings.categorization.confidence_threshold == Decimal("0.7")
    assert settings.splits.mode == "per_category_tag"
    assert settings.grocery.analysis_enabled is True
    assert dict(settings.extra) == {}


def test_grocery_settings_defaults() -> None:
    """The five further grocery settings have the defaults of the spec."""
    # Arrange / Act
    grocery = GrocerySettings()

    # Assert
    assert grocery.lists_path is None
    assert grocery.overrides_path is None
    assert grocery.bls_enabled is True
    assert grocery.bls_area_code == "0000"
    assert grocery.price_cache_refresh_days == 7
    assert DEFAULT_SETTINGS.grocery == grocery


def test_retailer_settings_returns_each_retailer() -> None:
    """``retailer_settings`` returns the section of each retailer and rejects others."""
    # Arrange
    settings = Settings(
        retailers=RetailersSettings(
            amazon=RetailerSettings(store_password=True),
            target=RetailerSettings(store_password=False),
            walmart=RetailerSettings(store_password=True),
        )
    )
    expected: dict[RetailerId, bool] = {
        "amazon": True,
        "target": False,
        "walmart": True,
    }

    # Act
    # Read the flag of every supported retailer through the accessor.
    actual = {
        rid: retailer_settings(settings, rid).store_password for rid in RETAILER_IDS
    }

    # Assert
    assert actual == expected
    with pytest.raises(ValueError, match="Unknown retailer"):
        retailer_settings(settings, cast("RetailerId", "synthetic-store"))


@pytest.mark.parametrize(
    ("target", "field_name"),
    [
        ("settings", "schema_version"),
        ("postgres", "port"),
        ("retailer", "store_password"),
    ],
)
def test_settings_dataclasses_are_frozen(target: str, field_name: str) -> None:
    """Assigning a field of a settings dataclass raises ``FrozenInstanceError``."""
    # Arrange
    settings = Settings()
    instances: dict[str, object] = {
        "settings": settings,
        "postgres": settings.storage.postgres,
        "retailer": settings.retailers.amazon,
    }

    # Act / Assert
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instances[target], field_name, 1)
