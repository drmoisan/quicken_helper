"""Validation, serialization, and partial updates of the settings document.

- ``parse_settings`` turns a decoded JSON document into ``Settings``, collecting
  every error with its dotted field name. A missing section or field takes its
  default, so an older file stays valid; an unknown key inside a known section,
  a wrong type, an out-of-range value, or an unknown literal is an error.
  Unknown top-level keys are preserved in ``Settings.extra``.
- ``settings_to_document`` is the inverse: decimals and dates become strings.
- ``apply_changes`` deep-merges a partial change set and validates the result.

The module performs no I/O.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import cast

from quicken_helper.settings.model import (
    SCHEMA_VERSION,
    CategorizationSettings,
    GrocerySettings,
    OrdersSettings,
    PostgresSettings,
    RetailerSettings,
    RetailersSettings,
    Settings,
    SplitsMode,
    SplitsSettings,
    StorageEngineSetting,
    StorageSettings,
)

_DATE_PATTERN = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_DECIMAL_PATTERN = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
_SECTIONS = (
    "storage",
    "orders",
    "retailers",
    "categorization",
    "splits",
    "grocery",
)
_TOP_LEVEL_KEYS = ("schema_version", *_SECTIONS)
_MISSING = object()


@dataclass(frozen=True)
class FieldError:
    """One validation error.

    Attributes:
        field: The dotted key of the invalid field (for example ``storage.postgres.port``).
        reason: A human-readable reason; never holds a secret.
    """

    field: str
    reason: str


class SettingsValidationError(ValueError):
    """Raised when a settings document or a change set is invalid.

    Attributes:
        errors: Every error found, in document order.
    """

    def __init__(self, errors: tuple[FieldError, ...]) -> None:
        """Store the errors and build a message naming each invalid field.

        Args:
            errors: The collected field errors (at least one).
        """
        self.errors = errors
        # Summarize every invalid field in one message for logs and exceptions.
        names = ", ".join(error.field for error in errors)
        super().__init__(f"Invalid settings: {names}")


class _Reader:
    """Collects field errors while reading typed values out of nested mappings.

    Each ``read_*`` method returns the value when it is valid and the default
    otherwise, recording an error for the dotted field. Missing keys take the
    default without an error.

    Attributes:
        errors: The errors collected so far.
    """

    def __init__(self) -> None:
        """Start with no errors."""
        self.errors: list[FieldError] = []

    def fail(self, field: str, reason: str) -> None:
        """Record one error.

        Args:
            field: The dotted field name.
            reason: The reason text.
        """
        self.errors.append(FieldError(field, reason))

    def section(
        self,
        parent: Mapping[str, object],
        key: str,
        prefix: str,
        known: tuple[str, ...],
    ) -> Mapping[str, object]:
        """Return a nested object and report its unknown keys.

        Args:
            parent: The containing mapping.
            key: The section key.
            prefix: The dotted prefix of the parent (empty at top level).
            known: The keys the section may contain.

        Returns:
            Mapping[str, object]: The section, or an empty mapping when it is
            missing or not an object.
        """
        name = f"{prefix}{key}"
        value = parent.get(key, _MISSING)
        if value is _MISSING:
            return {}
        if not isinstance(value, dict):
            self.fail(name, "must be an object")
            return {}
        section = cast("dict[str, object]", value)
        # Every key outside the section's schema is an error, so typos surface.
        for extra_key in section:
            if extra_key not in known:
                self.fail(f"{name}.{extra_key}", "unknown key")
        return section

    def read(
        self,
        mapping: Mapping[str, object],
        key: str,
        field: str,
        default: object,
        check: Callable[[object], str | None],
    ) -> object:
        """Return a validated value, or the default when missing or invalid.

        Args:
            mapping: The section mapping.
            key: The key within the section.
            field: The dotted field name for errors.
            default: The value used when the key is missing or invalid.
            check: Returns an error reason, or ``None`` when the value is valid.

        Returns:
            object: The value or the default.
        """
        value = mapping.get(key, _MISSING)
        if value is _MISSING:
            return default
        reason = check(value)
        if reason is not None:
            self.fail(field, reason)
            return default
        return value


def _check_int(low: int, high: int) -> Callable[[object], str | None]:
    """Return a check for an integer in ``low``..``high`` (a ``bool`` is not an integer).

    Args:
        low: The inclusive minimum.
        high: The inclusive maximum.

    Returns:
        Callable[[object], str | None]: The check.
    """

    def check(value: object) -> str | None:
        """Return the reason the value is not an integer in range, or ``None``."""
        if isinstance(value, bool) or not isinstance(value, int):
            return "must be an integer"
        if not low <= value <= high:
            return f"must be between {low} and {high}"
        return None

    return check


def _check_bool(value: object) -> str | None:
    """Return the reason ``value`` is not a boolean, or ``None``."""
    return None if isinstance(value, bool) else "must be a boolean"


def _check_non_empty(value: object) -> str | None:
    """Return the reason ``value`` is not a non-empty string, or ``None``."""
    if not isinstance(value, str):
        return "must be a string"
    return None if value.strip() else "must not be empty"


def _check_non_empty_or_null(value: object) -> str | None:
    """Return the reason ``value`` is neither ``None`` nor a non-empty string."""
    return None if value is None else _check_non_empty(value)


def _check_literal(*allowed: str) -> Callable[[object], str | None]:
    """Return a check that accepts exactly the ``allowed`` strings.

    Args:
        *allowed: The accepted literals.

    Returns:
        Callable[[object], str | None]: The check.
    """

    def check(value: object) -> str | None:
        """Return the reason the value is not an allowed literal, or ``None``."""
        if isinstance(value, str) and value in allowed:
            return None
        return "must be one of " + ", ".join(allowed)

    return check


def _check_date(value: object) -> str | None:
    """Return the reason ``value`` is not a valid ``YYYY-MM-DD`` date string."""
    if not isinstance(value, str) or not _DATE_PATTERN.match(value):
        return "must be a YYYY-MM-DD date"
    try:
        date.fromisoformat(value)
    except ValueError:
        return "must be a valid calendar date"
    return None


def _check_threshold(value: object) -> str | None:
    """Return the reason ``value`` is not a decimal string in 0..1."""
    if not isinstance(value, str) or not _DECIMAL_PATTERN.match(value):
        return "must be a decimal string"
    # The pattern admits only plain decimal literals, so the conversion is exact.
    number = Decimal(value)
    return None if Decimal(0) <= number <= Decimal(1) else "must be between 0 and 1"


def _parse_storage(reader: _Reader, root: Mapping[str, object]) -> StorageSettings:
    """Read the ``storage`` section, including its ``postgres`` subsection.

    Args:
        reader: The error collector.
        root: The top-level document.

    Returns:
        StorageSettings: The parsed section (defaults for missing or invalid fields).
    """
    defaults = StorageSettings()
    pg_defaults = defaults.postgres
    section = reader.section(
        root, "storage", "", ("engine", "sqlite_path", "postgres", "database_id")
    )
    pg = reader.section(
        section,
        "postgres",
        "storage.",
        ("host", "port", "database", "user", "connect_timeout_seconds"),
    )
    postgres = PostgresSettings(
        host=cast(
            "str",
            reader.read(
                pg, "host", "storage.postgres.host", pg_defaults.host, _check_non_empty
            ),
        ),
        port=cast(
            "int",
            reader.read(
                pg,
                "port",
                "storage.postgres.port",
                pg_defaults.port,
                _check_int(1, 65535),
            ),
        ),
        database=cast(
            "str",
            reader.read(
                pg,
                "database",
                "storage.postgres.database",
                pg_defaults.database,
                _check_non_empty,
            ),
        ),
        user=cast(
            "str",
            reader.read(
                pg, "user", "storage.postgres.user", pg_defaults.user, _check_non_empty
            ),
        ),
        connect_timeout_seconds=cast(
            "int",
            reader.read(
                pg,
                "connect_timeout_seconds",
                "storage.postgres.connect_timeout_seconds",
                pg_defaults.connect_timeout_seconds,
                _check_int(1, 60),
            ),
        ),
    )
    return StorageSettings(
        engine=cast(
            "StorageEngineSetting",
            reader.read(
                section,
                "engine",
                "storage.engine",
                defaults.engine,
                _check_literal("sqlite", "postgres"),
            ),
        ),
        sqlite_path=cast(
            "str | None",
            reader.read(
                section,
                "sqlite_path",
                "storage.sqlite_path",
                defaults.sqlite_path,
                _check_non_empty_or_null,
            ),
        ),
        postgres=postgres,
        database_id=cast(
            "str | None",
            reader.read(
                section,
                "database_id",
                "storage.database_id",
                defaults.database_id,
                _check_non_empty_or_null,
            ),
        ),
    )


def _parse_retailers(reader: _Reader, root: Mapping[str, object]) -> RetailersSettings:
    """Read the ``retailers`` section and each retailer subsection.

    Args:
        reader: The error collector.
        root: The top-level document.

    Returns:
        RetailersSettings: The parsed section.
    """
    section = reader.section(root, "retailers", "", ("amazon", "target", "walmart"))
    parsed: dict[str, RetailerSettings] = {}
    # Each retailer has the same one-field subsection.
    for retailer in ("amazon", "target", "walmart"):
        sub = reader.section(section, retailer, "retailers.", ("store_password",))
        flag = reader.read(
            sub,
            "store_password",
            f"retailers.{retailer}.store_password",
            False,
            _check_bool,
        )
        parsed[retailer] = RetailerSettings(store_password=cast("bool", flag))
    return RetailersSettings(
        amazon=parsed["amazon"], target=parsed["target"], walmart=parsed["walmart"]
    )


def _parse_small_sections(
    reader: _Reader, root: Mapping[str, object]
) -> tuple[OrdersSettings, CategorizationSettings, SplitsSettings, GrocerySettings]:
    """Read the ``orders``, ``categorization``, ``splits``, and ``grocery`` sections.

    Args:
        reader: The error collector.
        root: The top-level document.

    Returns:
        tuple: The four parsed sections, in that order.
    """
    orders = reader.section(root, "orders", "", ("sync_start_date",))
    start = reader.read(
        orders, "sync_start_date", "orders.sync_start_date", None, _check_date
    )
    categorization = reader.section(
        root, "categorization", "", ("model", "confidence_threshold")
    )
    model = reader.read(
        categorization,
        "model",
        "categorization.model",
        None,
        _check_non_empty_or_null,
    )
    threshold = reader.read(
        categorization,
        "confidence_threshold",
        "categorization.confidence_threshold",
        None,
        _check_threshold,
    )
    splits = reader.section(root, "splits", "", ("mode",))
    mode = reader.read(
        splits,
        "mode",
        "splits.mode",
        SplitsSettings().mode,
        _check_literal("per_category_tag", "per_item"),
    )
    grocery = reader.section(root, "grocery", "", ("analysis_enabled",))
    enabled = reader.read(
        grocery, "analysis_enabled", "grocery.analysis_enabled", True, _check_bool
    )
    # A valid string becomes its typed value; a missing or invalid one keeps the default.
    orders_settings = (
        OrdersSettings(sync_start_date=date.fromisoformat(cast("str", start)))
        if start is not None
        else OrdersSettings()
    )
    categorization_settings = CategorizationSettings(
        model=cast("str | None", model),
        confidence_threshold=(
            Decimal(cast("str", threshold))
            if threshold is not None
            else CategorizationSettings().confidence_threshold
        ),
    )
    return (
        orders_settings,
        categorization_settings,
        SplitsSettings(mode=cast("SplitsMode", mode)),
        GrocerySettings(analysis_enabled=cast("bool", enabled)),
    )


def parse_settings(document: object) -> Settings:
    """Validate a decoded settings document and return typed settings.

    Args:
        document: The decoded JSON value.

    Returns:
        Settings: The settings, with unknown top-level keys in ``extra``.

    Raises:
        SettingsValidationError: With every error found when the document is invalid.
    """
    reader = _Reader()
    if not isinstance(document, dict):
        raise SettingsValidationError((FieldError("$", "must be a JSON object"),))
    root = cast("dict[str, object]", document)
    version = reader.read(
        root,
        "schema_version",
        "schema_version",
        SCHEMA_VERSION,
        _check_int(SCHEMA_VERSION, SCHEMA_VERSION),
    )
    storage = _parse_storage(reader, root)
    retailers = _parse_retailers(reader, root)
    orders, categorization, splits, grocery = _parse_small_sections(reader, root)
    if reader.errors:
        raise SettingsValidationError(tuple(reader.errors))
    # Keys outside the schema are kept so a newer build's settings survive.
    extra = {key: value for key, value in root.items() if key not in _TOP_LEVEL_KEYS}
    return Settings(
        schema_version=cast("int", version),
        storage=storage,
        orders=orders,
        retailers=retailers,
        categorization=categorization,
        splits=splits,
        grocery=grocery,
        extra=extra,
    )


def settings_to_document(settings: Settings) -> dict[str, object]:
    """Return the JSON document of ``settings`` (decimals and dates as strings).

    Args:
        settings: The settings to serialize.

    Returns:
        dict[str, object]: The document, including the preserved ``extra`` keys.
    """
    storage = settings.storage
    pg = storage.postgres
    retailers = settings.retailers
    document: dict[str, object] = {
        "schema_version": settings.schema_version,
        "storage": {
            "engine": storage.engine,
            "sqlite_path": storage.sqlite_path,
            "postgres": {
                "host": pg.host,
                "port": pg.port,
                "database": pg.database,
                "user": pg.user,
                "connect_timeout_seconds": pg.connect_timeout_seconds,
            },
            "database_id": storage.database_id,
        },
        "orders": {"sync_start_date": settings.orders.sync_start_date.isoformat()},
        "retailers": {
            "amazon": {"store_password": retailers.amazon.store_password},
            "target": {"store_password": retailers.target.store_password},
            "walmart": {"store_password": retailers.walmart.store_password},
        },
        "categorization": {
            "model": settings.categorization.model,
            "confidence_threshold": str(settings.categorization.confidence_threshold),
        },
        "splits": {"mode": settings.splits.mode},
        "grocery": {"analysis_enabled": settings.grocery.analysis_enabled},
    }
    # Preserved unknown keys follow the known sections without overriding them.
    for key, value in settings.extra.items():
        document.setdefault(key, value)
    return document


def _deep_merge(base: dict[str, object], changes: Mapping[str, object]) -> None:
    """Merge ``changes`` into ``base`` in place, recursing into nested objects.

    Args:
        base: The document to update (mutated).
        changes: The partial change set; a nested object merges into an
            existing nested object, any other value replaces the current one.
    """
    # Walk every changed key; objects merge, scalars and null replace.
    for key, value in changes.items():
        current = base.get(key)
        if isinstance(value, dict) and isinstance(current, dict):
            nested = cast("dict[str, object]", current).copy()
            _deep_merge(nested, cast("dict[str, object]", value))
            base[key] = nested
        else:
            base[key] = value


def apply_changes(settings: Settings, changes: Mapping[str, object]) -> Settings:
    """Return ``settings`` with a partial change set applied and fully validated.

    Args:
        settings: The current settings.
        changes: A partial document; only known top-level sections may appear.

    Returns:
        Settings: The merged, validated settings (``extra`` preserved).

    Raises:
        SettingsValidationError: When a change key is unknown or the merged
            document is invalid.
    """
    # A change set may not introduce unknown top-level keys: they would bypass
    # validation by landing in ``extra``.
    unknown = tuple(
        FieldError(key, "unknown setting")
        for key in changes
        if key not in _TOP_LEVEL_KEYS
    )
    if unknown:
        raise SettingsValidationError(unknown)
    merged = settings_to_document(settings)
    _deep_merge(merged, changes)
    return parse_settings(merged)
