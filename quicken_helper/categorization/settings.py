"""The ``categorization`` settings section: defaults, validation, serialization.

This module is the only place that holds a model ID or a price (D1). The
section has nine keys; ``quicken_helper.settings.model`` uses
``CategorizationSettings`` as the section type of the settings document, and
``quicken_helper.settings.validation`` parses and serializes the section with
``parse_categorization`` and ``categorization_to_document``.

The module imports the standard library only, because the settings package
imports it. For the same reason the credential key of the Claude API key is
not re-exported here: it is ``quicken_helper.credentials.store.CLAUDE_API_KEY``,
and the credentials package imports the settings model.

Prices are decimal strings in the document and ``Decimal`` in memory, in USD
per million tokens. The module performs no I/O.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal, cast

__all__ = [
    "CATEGORIZATION_KEYS",
    "DEFAULT_MODEL_ID",
    "PRICE_FIELDS",
    "CacheTtl",
    "CategorizationSettings",
    "Effort",
    "PriceEntry",
    "categorization_to_document",
    "default_price_table",
    "parse_categorization",
]

Effort = Literal["low", "medium", "high"]
CacheTtl = Literal["5m", "1h"]

DEFAULT_MODEL_ID = "claude-fable-5-2"
PRICE_FIELDS = ("input", "cache_write_5m", "cache_write_1h", "cache_read", "output")
CATEGORIZATION_KEYS = (
    "model",
    "price_table",
    "confidence_threshold",
    "items_per_request",
    "max_retries",
    "request_timeout_seconds",
    "max_tokens",
    "effort",
    "cache_ttl",
)

_EFFORTS = ("low", "medium", "high")
_CACHE_TTLS = ("5m", "1h")
_DECIMAL_PATTERN = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
_PREFIX = "categorization"
# Provider price list read on 2026-12-03 (USD per million tokens), in the
# order of ``PRICE_FIELDS``.
_DEFAULT_PRICES: tuple[tuple[str, tuple[str, str, str, str, str]], ...] = (
    (DEFAULT_MODEL_ID, ("8", "10", "16", "0.20", "40")),
    ("claude-opus-5-5", ("4", "5", "8", "0.20", "20")),
    ("claude-sonnet-5-5", ("2", "2.50", "4", "0.10", "10")),
    ("claude-haiku-5-5", ("0.10", "0.125", "0.20", "0.01", "0.50")),
)
# Inclusive ranges of the integer keys.
_INT_RANGES: tuple[tuple[str, int, int], ...] = (
    ("items_per_request", 1, 100),
    ("max_retries", 0, 10),
    ("request_timeout_seconds", 1, 600),
    ("max_tokens", 1, 128000),
)

FailCallback = Callable[[str, str], None]


@dataclass(frozen=True)
class PriceEntry:
    """The prices of one model in USD per million tokens.

    Attributes:
        input: Price of uncached input tokens.
        cache_write_5m: Price of 5-minute cache-write tokens.
        cache_write_1h: Price of 1-hour cache-write tokens.
        cache_read: Price of cache-read tokens.
        output: Price of output tokens.
    """

    input: Decimal
    cache_write_5m: Decimal
    cache_write_1h: Decimal
    cache_read: Decimal
    output: Decimal

    def __post_init__(self) -> None:
        """Reject a negative price.

        Raises:
            ValueError: When any price is below zero.
        """
        # Every price is a non-negative amount.
        for name in PRICE_FIELDS:
            if getattr(self, name) < 0:
                raise ValueError(f"price {name} must not be negative")


def default_price_table() -> dict[str, PriceEntry]:
    """Return the default price table of the four seeded models.

    Returns:
        dict[str, PriceEntry]: A new table keyed by model ID.
    """
    # Build one entry per seeded model from its five decimal strings.
    return {
        model: PriceEntry(*(Decimal(price) for price in prices))
        for model, prices in _DEFAULT_PRICES
    }


@dataclass(frozen=True)
class CategorizationSettings:
    """The ``categorization`` section of the settings document.

    Attributes:
        model: The model ID, or ``None`` for the default model.
        price_table: Prices per model ID.
        confidence_threshold: Results below this confidence are flagged (0 to 1).
        items_per_request: Items sent in one model request (1 to 100).
        max_retries: Transport retries of the SDK (0 to 10).
        request_timeout_seconds: Request timeout in seconds (1 to 600).
        max_tokens: Output token limit of one request (1 to 128000).
        effort: The model effort level.
        cache_ttl: The prompt-cache TTL.
    """

    model: str | None = None
    price_table: Mapping[str, PriceEntry] = field(default_factory=default_price_table)
    confidence_threshold: Decimal = Decimal("0.7")
    items_per_request: int = 25
    max_retries: int = 2
    request_timeout_seconds: int = 300
    max_tokens: int = 16000
    effort: Effort = "high"
    cache_ttl: CacheTtl = "5m"

    @property
    def model_id(self) -> str:
        """Return the configured model ID, or the default when none is set."""
        return DEFAULT_MODEL_ID if self.model is None else self.model


def _decimal_reason(value: object) -> str | None:
    """Return the reason ``value`` is not a plain decimal string, or ``None``."""
    if not isinstance(value, str) or not _DECIMAL_PATTERN.match(value):
        return "must be a decimal string"
    return None


def _parse_model(section: Mapping[str, object], fail: FailCallback) -> str | None:
    """Return the ``model`` value; ``None`` when missing, null, or invalid."""
    value = section.get("model")
    if value is None:
        return None
    # A model ID is a non-empty string.
    if not isinstance(value, str):
        fail(f"{_PREFIX}.model", "must be a string")
        return None
    if not value.strip():
        fail(f"{_PREFIX}.model", "must not be empty")
        return None
    return value


def _parse_threshold(section: Mapping[str, object], fail: FailCallback) -> Decimal:
    """Return the confidence threshold, or the default when missing or invalid."""
    default = CategorizationSettings.confidence_threshold
    if "confidence_threshold" not in section:
        return default
    value = section["confidence_threshold"]
    reason = _decimal_reason(value)
    # The pattern admits only plain decimal literals, so the conversion is exact.
    if reason is None and not Decimal(0) <= Decimal(cast("str", value)) <= Decimal(1):
        reason = "must be between 0 and 1"
    if reason is not None:
        fail(f"{_PREFIX}.confidence_threshold", reason)
        return default
    return Decimal(cast("str", value))


def _parse_int(
    section: Mapping[str, object],
    key: str,
    low: int,
    high: int,
    default: int,
    fail: FailCallback,
) -> int:
    """Return the integer ``key`` in ``low``..``high``, or ``default``."""
    if key not in section:
        return default
    value = section[key]
    # A JSON boolean is not an integer.
    if isinstance(value, bool) or not isinstance(value, int):
        fail(f"{_PREFIX}.{key}", "must be an integer")
        return default
    if not low <= value <= high:
        fail(f"{_PREFIX}.{key}", f"must be between {low} and {high}")
        return default
    return value


def _parse_literal(
    section: Mapping[str, object],
    key: str,
    allowed: tuple[str, ...],
    default: str,
    fail: FailCallback,
) -> str:
    """Return the string ``key`` when it is one of ``allowed``, or ``default``."""
    if key not in section:
        return default
    value = section[key]
    if isinstance(value, str) and value in allowed:
        return value
    fail(f"{_PREFIX}.{key}", "must be one of " + ", ".join(allowed))
    return default


def _parse_price_entry(name: str, raw: object, fail: FailCallback) -> PriceEntry | None:
    """Return the price entry of one model, or ``None`` after reporting errors.

    Args:
        name: The dotted field name of the entry.
        raw: The decoded entry.
        fail: Records one error.

    Returns:
        PriceEntry | None: The entry when all five prices are valid.
    """
    if not isinstance(raw, dict):
        fail(name, "must be an object")
        return None
    entry = cast("dict[str, object]", raw)
    valid = True
    # A key outside the five price fields is an error, so typos surface.
    for key in entry:
        if key not in PRICE_FIELDS:
            fail(f"{name}.{key}", "unknown key")
            valid = False
    prices: list[Decimal] = []
    # Each of the five prices is required and is a non-negative decimal string.
    for price_field in PRICE_FIELDS:
        if price_field not in entry:
            fail(f"{name}.{price_field}", "is required")
            valid = False
            continue
        value = entry[price_field]
        reason = _decimal_reason(value)
        if reason is None and Decimal(cast("str", value)) < 0:
            reason = "must not be negative"
        if reason is not None:
            fail(f"{name}.{price_field}", reason)
            valid = False
            continue
        prices.append(Decimal(cast("str", value)))
    return PriceEntry(*prices) if valid else None


def _parse_price_table(
    section: Mapping[str, object], fail: FailCallback
) -> Mapping[str, PriceEntry]:
    """Return the price table, or the default table when missing or invalid."""
    name = f"{_PREFIX}.price_table"
    if "price_table" not in section:
        return default_price_table()
    raw = section["price_table"]
    if not isinstance(raw, dict):
        fail(name, "must be an object")
        return default_price_table()
    table: dict[str, PriceEntry] = {}
    valid = True
    # Parse every model entry so that each invalid price is reported.
    for model, entry in cast("dict[str, object]", raw).items():
        if not model.strip():
            fail(name, "model ID must not be empty")
            valid = False
            continue
        parsed = _parse_price_entry(f"{name}.{model}", entry, fail)
        if parsed is None:
            valid = False
        else:
            table[model] = parsed
    return table if valid else default_price_table()


def parse_categorization(
    section: Mapping[str, object], fail: FailCallback
) -> CategorizationSettings:
    """Validate the decoded ``categorization`` section.

    A missing key takes its default without an error. An invalid value is
    reported through ``fail`` with its dotted field name and replaced by the
    default, so the caller can collect every error of a document.

    Args:
        section: The decoded section (empty when the document has none).
        fail: Called with ``(field, reason)`` for each invalid value.

    Returns:
        CategorizationSettings: The parsed section.
    """
    defaults = CategorizationSettings()
    # Read the four ranged integers by name; each keeps its default when absent.
    integers = {
        key: _parse_int(section, key, low, high, getattr(defaults, key), fail)
        for key, low, high in _INT_RANGES
    }
    return CategorizationSettings(
        model=_parse_model(section, fail),
        price_table=_parse_price_table(section, fail),
        confidence_threshold=_parse_threshold(section, fail),
        items_per_request=integers["items_per_request"],
        max_retries=integers["max_retries"],
        request_timeout_seconds=integers["request_timeout_seconds"],
        max_tokens=integers["max_tokens"],
        effort=cast(
            "Effort", _parse_literal(section, "effort", _EFFORTS, defaults.effort, fail)
        ),
        cache_ttl=cast(
            "CacheTtl",
            _parse_literal(section, "cache_ttl", _CACHE_TTLS, defaults.cache_ttl, fail),
        ),
    )


def categorization_to_document(settings: CategorizationSettings) -> dict[str, object]:
    """Return the JSON form of the section (decimals as plain strings).

    Args:
        settings: The section to serialize.

    Returns:
        dict[str, object]: The nine keys in ``CATEGORIZATION_KEYS`` order.
    """
    # Serialize each model's five prices as plain decimal strings.
    price_table = {
        model: {name: format(getattr(entry, name), "f") for name in PRICE_FIELDS}
        for model, entry in settings.price_table.items()
    }
    return {
        "model": settings.model,
        "price_table": price_table,
        "confidence_threshold": format(settings.confidence_threshold, "f"),
        "items_per_request": settings.items_per_request,
        "max_retries": settings.max_retries,
        "request_timeout_seconds": settings.request_timeout_seconds,
        "max_tokens": settings.max_tokens,
        "effort": settings.effort,
        "cache_ttl": settings.cache_ttl,
    }
