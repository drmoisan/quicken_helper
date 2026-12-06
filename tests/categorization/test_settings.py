"""Tests for ``quicken_helper.categorization.settings``."""

from __future__ import annotations

from decimal import Decimal
from typing import cast

import pytest

from quicken_helper.categorization.settings import (
    CATEGORIZATION_KEYS,
    CategorizationSettings,
    PriceEntry,
    categorization_to_document,
    default_price_table,
    parse_categorization,
)
from quicken_helper.settings.model import DEFAULT_SETTINGS
from quicken_helper.settings.validation import (
    SettingsValidationError,
    parse_settings,
    settings_to_document,
)

SYNTHETIC_ENTRY: dict[str, object] = {
    "input": "1.5",
    "cache_write_5m": "2",
    "cache_write_1h": "3",
    "cache_read": "0.15",
    "output": "7.5",
}


def parse(section: dict[str, object]) -> tuple[CategorizationSettings, list[str]]:
    """Parse ``section`` and return the settings with the reported field names."""
    fields: list[str] = []
    settings = parse_categorization(section, lambda field, reason: fields.append(field))
    return settings, fields


def test_default_model_is_claude_fable() -> None:
    """The default model ID is ``claude-fable-5-2``; the stored value is unset."""
    # Arrange / Act
    settings = CategorizationSettings()

    # Assert
    assert settings.model is None
    assert settings.model_id == "claude-fable-5-2"


def test_configured_model_overrides_the_default() -> None:
    """A configured model is the model ID."""
    # Arrange / Act
    settings = CategorizationSettings(model="synthetic-model")

    # Assert
    assert settings.model_id == "synthetic-model"


@pytest.mark.parametrize(
    ("model", "prices"),
    [
        ("claude-fable-5-2", ("8", "10", "16", "0.20", "40")),
        ("claude-opus-5-5", ("4", "5", "8", "0.20", "20")),
        ("claude-sonnet-5-5", ("2", "2.50", "4", "0.10", "10")),
        ("claude-haiku-5-5", ("0.10", "0.125", "0.20", "0.01", "0.50")),
    ],
)
def test_default_price_table_strings(model: str, prices: tuple[str, ...]) -> None:
    """Each seeded model serializes to its five default price strings."""
    # Arrange
    document = categorization_to_document(CategorizationSettings())

    # Act
    table = cast("dict[str, dict[str, str]]", document["price_table"])

    # Assert
    assert tuple(table[model].values()) == prices
    assert set(table) == set(default_price_table())
    assert len(table) == 4


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("confidence_threshold", Decimal("0.7")),
        ("items_per_request", 25),
        ("max_retries", 2),
        ("request_timeout_seconds", 300),
        ("max_tokens", 16000),
        ("effort", "high"),
        ("cache_ttl", "5m"),
    ],
)
def test_scalar_defaults(name: str, expected: object) -> None:
    """Each scalar key has the default of the specification."""
    # Arrange / Act
    settings, fields = parse({})

    # Assert
    assert getattr(settings, name) == expected
    assert fields == []
    assert getattr(DEFAULT_SETTINGS.categorization, name) == expected


def test_default_document_has_the_nine_keys() -> None:
    """The serialized default section holds exactly the nine keys."""
    # Arrange / Act
    document = cast(
        "dict[str, object]", settings_to_document(DEFAULT_SETTINGS)["categorization"]
    )

    # Assert
    assert tuple(document) == CATEGORIZATION_KEYS
    assert document["confidence_threshold"] == "0.7"
    assert document["model"] is None


@pytest.mark.parametrize(
    ("section", "field"),
    [
        ({"model": 5}, "categorization.model"),
        ({"model": " "}, "categorization.model"),
        ({"confidence_threshold": "1.01"}, "categorization.confidence_threshold"),
        ({"confidence_threshold": 0.7}, "categorization.confidence_threshold"),
        ({"items_per_request": 0}, "categorization.items_per_request"),
        ({"items_per_request": 101}, "categorization.items_per_request"),
        ({"items_per_request": True}, "categorization.items_per_request"),
        ({"max_retries": -1}, "categorization.max_retries"),
        ({"max_retries": 11}, "categorization.max_retries"),
        ({"request_timeout_seconds": 0}, "categorization.request_timeout_seconds"),
        ({"request_timeout_seconds": 601}, "categorization.request_timeout_seconds"),
        ({"max_tokens": 0}, "categorization.max_tokens"),
        ({"max_tokens": 128001}, "categorization.max_tokens"),
        ({"max_tokens": "16000"}, "categorization.max_tokens"),
        ({"effort": "maximum"}, "categorization.effort"),
        ({"effort": 1}, "categorization.effort"),
        ({"cache_ttl": "10m"}, "categorization.cache_ttl"),
        ({"price_table": []}, "categorization.price_table"),
        ({"price_table": {" ": SYNTHETIC_ENTRY}}, "categorization.price_table"),
        ({"price_table": {"m": "8"}}, "categorization.price_table.m"),
        (
            {"price_table": {"m": {**SYNTHETIC_ENTRY, "input": "-1"}}},
            "categorization.price_table.m.input",
        ),
        (
            {"price_table": {"m": {**SYNTHETIC_ENTRY, "output": 40}}},
            "categorization.price_table.m.output",
        ),
        (
            {"price_table": {"m": {**SYNTHETIC_ENTRY, "output": "4e1"}}},
            "categorization.price_table.m.output",
        ),
        (
            {"price_table": {"m": {**SYNTHETIC_ENTRY, "batch": "1"}}},
            "categorization.price_table.m.batch",
        ),
        (
            {"price_table": {"m": {"input": "1"}}},
            "categorization.price_table.m.cache_write_5m",
        ),
    ],
)
def test_invalid_value_is_rejected_on_load(
    section: dict[str, object], field: str
) -> None:
    """An invalid value of any key fails the load of the settings document."""
    # Arrange / Act
    with pytest.raises(SettingsValidationError) as caught:
        parse_settings({"categorization": section})

    # Assert
    assert caught.value.errors[0].field == field


def test_invalid_value_falls_back_to_the_default() -> None:
    """The parser reports an invalid value and keeps the default for that key."""
    # Arrange / Act
    settings, fields = parse({"effort": "maximum", "price_table": {"m": "8"}})

    # Assert
    assert fields == ["categorization.price_table.m", "categorization.effort"]
    assert settings.effort == "high"
    assert settings.price_table == default_price_table()


@pytest.mark.parametrize(
    "section",
    [
        {"confidence_threshold": "0"},
        {"confidence_threshold": "1"},
        {"items_per_request": 1},
        {"items_per_request": 100},
        {"max_retries": 0},
        {"max_retries": 10},
        {"request_timeout_seconds": 1},
        {"request_timeout_seconds": 600},
        {"max_tokens": 1},
        {"max_tokens": 128000},
    ],
)
def test_range_boundaries_are_accepted(section: dict[str, object]) -> None:
    """Both inclusive boundary values of each ranged key load."""
    # Arrange / Act
    settings, fields = parse(section)

    # Assert
    assert fields == []
    key, value = next(iter(section.items()))
    assert str(getattr(settings, key)) == str(value)


def test_unknown_key_is_rejected_on_load() -> None:
    """A key outside the nine is reported by the settings parser."""
    # Arrange / Act
    with pytest.raises(SettingsValidationError) as caught:
        parse_settings({"categorization": {"temperature": 1}})

    # Assert
    assert [error.field for error in caught.value.errors] == [
        "categorization.temperature"
    ]


def test_non_default_threshold_and_price_table_load_unchanged() -> None:
    """A non-default threshold and price table round-trip through the document."""
    # Arrange
    document: dict[str, object] = {
        "categorization": {
            "model": "synthetic-model",
            "confidence_threshold": "0.55",
            "price_table": {"synthetic-model": SYNTHETIC_ENTRY},
        }
    }

    # Act
    settings = parse_settings(document).categorization
    serialized = categorization_to_document(settings)

    # Assert
    assert settings.confidence_threshold == Decimal("0.55")
    assert settings.price_table == {
        "synthetic-model": PriceEntry(
            Decimal("1.5"), Decimal("2"), Decimal("3"), Decimal("0.15"), Decimal("7.5")
        )
    }
    assert serialized["price_table"] == {"synthetic-model": SYNTHETIC_ENTRY}
    assert serialized["confidence_threshold"] == "0.55"
    assert serialized["model"] == "synthetic-model"


def test_price_entry_rejects_a_negative_price() -> None:
    """Constructing an entry with a negative price raises."""
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="cache_read"):
        PriceEntry(Decimal(1), Decimal(1), Decimal(1), Decimal("-0.01"), Decimal(1))
