"""Tests for ``quicken_helper.settings.validation``."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.settings.model import DEFAULT_SETTINGS, Settings
from quicken_helper.settings.validation import (
    FieldError,
    SettingsValidationError,
    apply_changes,
    parse_settings,
    settings_to_document,
)


def _full_document() -> dict[str, object]:
    """Return a complete, valid, non-default synthetic settings document."""
    return {
        "schema_version": 1,
        "storage": {
            "engine": "postgres",
            "sqlite_path": "/synthetic/data/db.sqlite3",
            "postgres": {
                "host": "db.example.invalid",
                "port": 5433,
                "database": "synthetic_db",
                "user": "synthetic_user",
                "connect_timeout_seconds": 10,
            },
            "database_id": "synthetic-id-1",
        },
        "orders": {"sync_start_date": "2024-06-30"},
        "retailers": {
            "amazon": {"store_password": True},
            "target": {"store_password": False},
            "walmart": {"store_password": True},
        },
        "categorization": {
            "model": "synthetic-model",
            "price_table": {
                "synthetic-model": {
                    "input": "1.5",
                    "cache_write_5m": "2",
                    "cache_write_1h": "3",
                    "cache_read": "0.15",
                    "output": "7.5",
                }
            },
            "confidence_threshold": "0.95",
            "items_per_request": 10,
            "max_retries": 0,
            "request_timeout_seconds": 60,
            "max_tokens": 4000,
            "effort": "low",
            "cache_ttl": "1h",
        },
        "splits": {"mode": "per_item"},
        "grocery": {
            "analysis_enabled": False,
            "lists_path": "/synthetic/data/lists.json",
            "overrides_path": "/synthetic/data/overrides.json",
            "price_sources": {"bls": {"enabled": False, "area_code": "S100"}},
            "price_cache_refresh_days": 30,
        },
    }


def test_parse_settings_accepts_full_document() -> None:
    """A complete valid document parses into the matching typed settings."""
    # Arrange
    document = _full_document()

    # Act
    settings = parse_settings(document)

    # Assert
    assert settings.storage.engine == "postgres"
    assert settings.storage.sqlite_path == "/synthetic/data/db.sqlite3"
    assert settings.storage.postgres.host == "db.example.invalid"
    assert settings.storage.postgres.port == 5433
    assert settings.storage.postgres.connect_timeout_seconds == 10
    assert settings.storage.database_id == "synthetic-id-1"
    assert settings.orders.sync_start_date == date(2024, 6, 30)
    assert settings.retailers.amazon.store_password is True
    assert settings.retailers.walmart.store_password is True
    assert settings.categorization.model == "synthetic-model"
    assert settings.categorization.confidence_threshold == Decimal("0.95")
    assert settings.splits.mode == "per_item"
    assert settings.grocery.analysis_enabled is False
    assert settings.grocery.lists_path == "/synthetic/data/lists.json"
    assert settings.grocery.overrides_path == "/synthetic/data/overrides.json"
    assert settings.grocery.bls_enabled is False
    assert settings.grocery.bls_area_code == "S100"
    assert settings.grocery.price_cache_refresh_days == 30


def test_parse_settings_fills_missing_fields_with_defaults() -> None:
    """A missing section or field takes its default without an error."""
    # Arrange
    document: dict[str, object] = {"storage": {"postgres": {"port": 6000}}}

    # Act
    settings = parse_settings(document)

    # Assert
    assert settings.storage.postgres.port == 6000
    assert settings.storage.postgres.host == "127.0.0.1"
    assert settings.storage.engine == "sqlite"
    assert settings.orders == DEFAULT_SETTINGS.orders
    assert settings.categorization == DEFAULT_SETTINGS.categorization
    assert parse_settings({}) == DEFAULT_SETTINGS


@pytest.mark.parametrize(
    ("document", "field"),
    [
        ({"storage": []}, "storage"),
        ({"orders": {"unknown_key": 1}}, "orders.unknown_key"),
        ({"storage": {"engine": 5}}, "storage.engine"),
        ({"storage": {"engine": "mysql"}}, "storage.engine"),
        ({"storage": {"sqlite_path": ""}}, "storage.sqlite_path"),
        ({"storage": {"database_id": 7}}, "storage.database_id"),
        ({"storage": {"postgres": {"port": True}}}, "storage.postgres.port"),
        ({"storage": {"postgres": {"port": "5432"}}}, "storage.postgres.port"),
        ({"storage": {"postgres": {"port": 0}}}, "storage.postgres.port"),
        ({"storage": {"postgres": {"port": 65536}}}, "storage.postgres.port"),
        (
            {"storage": {"postgres": {"connect_timeout_seconds": 0}}},
            "storage.postgres.connect_timeout_seconds",
        ),
        (
            {"storage": {"postgres": {"connect_timeout_seconds": 61}}},
            "storage.postgres.connect_timeout_seconds",
        ),
        ({"storage": {"postgres": {"host": ""}}}, "storage.postgres.host"),
        ({"storage": {"postgres": {"database": " "}}}, "storage.postgres.database"),
        ({"storage": {"postgres": {"user": ""}}}, "storage.postgres.user"),
        ({"storage": {"postgres": {"host": 1}}}, "storage.postgres.host"),
        ({"categorization": {"model": ""}}, "categorization.model"),
        ({"orders": {"sync_start_date": "2025/01/01"}}, "orders.sync_start_date"),
        ({"orders": {"sync_start_date": "2025-02-30"}}, "orders.sync_start_date"),
        (
            {"categorization": {"confidence_threshold": "high"}},
            "categorization.confidence_threshold",
        ),
        (
            {"categorization": {"confidence_threshold": "1.5"}},
            "categorization.confidence_threshold",
        ),
        (
            {"categorization": {"confidence_threshold": 0.5}},
            "categorization.confidence_threshold",
        ),
        ({"splits": {"mode": "per_order"}}, "splits.mode"),
        (
            {"retailers": {"amazon": {"store_password": "yes"}}},
            "retailers.amazon.store_password",
        ),
        ({"retailers": {"target": []}}, "retailers.target"),
        ({"grocery": {"analysis_enabled": 1}}, "grocery.analysis_enabled"),
        ({"grocery": {"unknown_key": 1}}, "grocery.unknown_key"),
        ({"grocery": {"lists_path": ""}}, "grocery.lists_path"),
        ({"grocery": {"overrides_path": 5}}, "grocery.overrides_path"),
        ({"grocery": {"price_sources": []}}, "grocery.price_sources"),
        (
            {"grocery": {"price_sources": {"bls": {"other": 1}}}},
            "grocery.price_sources.bls.other",
        ),
        (
            {"grocery": {"price_sources": {"bls": {"enabled": "yes"}}}},
            "grocery.price_sources.bls.enabled",
        ),
        (
            {"grocery": {"price_sources": {"bls": {"area_code": ""}}}},
            "grocery.price_sources.bls.area_code",
        ),
        (
            {"grocery": {"price_cache_refresh_days": 0}},
            "grocery.price_cache_refresh_days",
        ),
        (
            {"grocery": {"price_cache_refresh_days": 366}},
            "grocery.price_cache_refresh_days",
        ),
        (
            {"grocery": {"price_cache_refresh_days": "7"}},
            "grocery.price_cache_refresh_days",
        ),
        (
            {"grocery": {"price_cache_refresh_days": True}},
            "grocery.price_cache_refresh_days",
        ),
        ({"schema_version": 2}, "schema_version"),
        ({"schema_version": True}, "schema_version"),
    ],
)
def test_parse_settings_reports_every_field_error(
    document: dict[str, object], field: str
) -> None:
    """Each invalid value is reported with its dotted field name."""
    # Arrange / Act
    with pytest.raises(SettingsValidationError) as caught:
        parse_settings(document)

    # Assert
    assert [error.field for error in caught.value.errors] == [field]
    assert field in str(caught.value)


def test_parse_settings_rejects_non_object_document() -> None:
    """A document that is not a JSON object is reported at the root field ``$``."""
    # Arrange / Act
    with pytest.raises(SettingsValidationError) as caught:
        parse_settings(["not", "an", "object"])

    # Assert
    assert caught.value.errors == (FieldError("$", "must be a JSON object"),)


@pytest.mark.parametrize(
    "document",
    [
        {"storage": {"postgres": {"port": 1}}},
        {"storage": {"postgres": {"port": 65535}}},
        {"storage": {"postgres": {"connect_timeout_seconds": 1}}},
        {"storage": {"postgres": {"connect_timeout_seconds": 60}}},
        {"categorization": {"confidence_threshold": "0"}},
        {"categorization": {"confidence_threshold": "1"}},
        {"grocery": {"price_cache_refresh_days": 1}},
        {"grocery": {"price_cache_refresh_days": 365}},
    ],
)
def test_parse_settings_accepts_range_boundaries(document: dict[str, object]) -> None:
    """Values at the inclusive range boundaries are valid."""
    # Arrange / Act
    settings = parse_settings(document)

    # Assert
    assert isinstance(settings, Settings)


def test_parse_settings_collects_multiple_errors() -> None:
    """Every error of a document is reported, not only the first."""
    # Arrange
    document: dict[str, object] = {
        "storage": {"postgres": {"port": 0, "host": ""}},
        "splits": {"mode": "x"},
    }

    # Act
    with pytest.raises(SettingsValidationError) as caught:
        parse_settings(document)

    # Assert
    assert {error.field for error in caught.value.errors} == {
        "storage.postgres.port",
        "storage.postgres.host",
        "splits.mode",
    }


def test_parse_settings_preserves_unknown_top_level_keys() -> None:
    """Unknown top-level keys are kept in ``extra`` rather than rejected."""
    # Arrange
    document: dict[str, object] = {"future_section": {"flag": True}, "note": "x"}

    # Act
    settings = parse_settings(document)

    # Assert
    assert dict(settings.extra) == {"future_section": {"flag": True}, "note": "x"}


def test_settings_to_document_round_trips() -> None:
    """Serializing and parsing returns equal settings; values become JSON types."""
    # Arrange
    document = _full_document()
    document["future_section"] = {"flag": True}
    settings = parse_settings(document)

    # Act
    serialized = settings_to_document(settings)

    # Assert
    assert serialized == document
    assert parse_settings(serialized) == settings


def test_apply_changes_merges_partial_change_set() -> None:
    """A partial change set changes only the named fields."""
    # Arrange
    current = parse_settings({"future_section": 1})

    # Act
    updated = apply_changes(
        current,
        {
            "storage": {"postgres": {"port": 6543}, "database_id": None},
            "retailers": {"amazon": {"store_password": True}},
        },
    )

    # Assert
    assert updated.storage.postgres.port == 6543
    assert updated.storage.postgres.host == current.storage.postgres.host
    assert updated.retailers.amazon.store_password is True
    assert updated.retailers.target.store_password is False
    assert dict(updated.extra) == {"future_section": 1}


def test_grocery_settings_document_shape() -> None:
    """The default document serializes the six grocery settings in their shape."""
    # Arrange / Act
    document = settings_to_document(DEFAULT_SETTINGS)

    # Assert
    assert document["grocery"] == {
        "analysis_enabled": True,
        "lists_path": None,
        "overrides_path": None,
        "price_sources": {"bls": {"enabled": True, "area_code": "0000"}},
        "price_cache_refresh_days": 7,
    }


def test_apply_changes_merges_nested_grocery_change() -> None:
    """A change of only the BLS area code keeps every other grocery value."""
    # Arrange
    current = parse_settings(_full_document())

    # Act
    updated = apply_changes(
        current, {"grocery": {"price_sources": {"bls": {"area_code": "A421"}}}}
    )

    # Assert
    assert updated.grocery.bls_area_code == "A421"
    assert updated.grocery.bls_enabled is False
    assert updated.grocery.analysis_enabled is False
    assert updated.grocery.lists_path == "/synthetic/data/lists.json"
    assert updated.grocery.overrides_path == "/synthetic/data/overrides.json"
    assert updated.grocery.price_cache_refresh_days == 30


def test_apply_changes_rejects_invalid_merged_result() -> None:
    """An invalid merged value raises with the dotted field name."""
    # Arrange / Act
    with pytest.raises(SettingsValidationError) as caught:
        apply_changes(DEFAULT_SETTINGS, {"storage": {"postgres": {"port": 70000}}})

    # Assert
    assert [error.field for error in caught.value.errors] == ["storage.postgres.port"]


def test_apply_changes_rejects_unknown_change_key() -> None:
    """A change set naming an unknown top-level key is rejected."""
    # Arrange / Act
    with pytest.raises(SettingsValidationError) as caught:
        apply_changes(DEFAULT_SETTINGS, {"unknown_section": {"x": 1}})

    # Assert
    assert caught.value.errors == (FieldError("unknown_section", "unknown setting"),)
