"""Validation, serialization, and partial updates of the settings document.

- ``parse_settings`` turns a decoded JSON document into ``Settings``, collecting
  every error with its dotted field name. A missing section or field takes its
  default, so an older file stays valid; an unknown key inside a known section,
  a wrong type, an out-of-range value, or an unknown literal is an error.
  Unknown top-level keys are preserved in ``Settings.extra``.
- ``settings_to_document`` is the inverse: decimals and dates become strings.
- ``apply_changes`` deep-merges a partial change set and validates the result.

The field reader and the value checks live in
``quicken_helper.settings.field_checks``; ``FieldError`` is imported from there
and stays importable from this module. The module performs no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from typing import cast

from quicken_helper.categorization.settings import (
    CATEGORIZATION_KEYS,
    categorization_to_document,
    parse_categorization,
)
from quicken_helper.settings.field_checks import (
    FieldError,
    FieldReader,
    check_bool,
    check_date,
    check_int,
    check_literal,
    check_non_empty,
    check_non_empty_or_null,
)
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

_SECTIONS = (
    "storage",
    "orders",
    "retailers",
    "categorization",
    "splits",
    "grocery",
)
_TOP_LEVEL_KEYS = ("schema_version", *_SECTIONS)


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


def _parse_storage(reader: FieldReader, root: Mapping[str, object]) -> StorageSettings:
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
                pg, "host", "storage.postgres.host", pg_defaults.host, check_non_empty
            ),
        ),
        port=cast(
            "int",
            reader.read(
                pg,
                "port",
                "storage.postgres.port",
                pg_defaults.port,
                check_int(1, 65535),
            ),
        ),
        database=cast(
            "str",
            reader.read(
                pg,
                "database",
                "storage.postgres.database",
                pg_defaults.database,
                check_non_empty,
            ),
        ),
        user=cast(
            "str",
            reader.read(
                pg, "user", "storage.postgres.user", pg_defaults.user, check_non_empty
            ),
        ),
        connect_timeout_seconds=cast(
            "int",
            reader.read(
                pg,
                "connect_timeout_seconds",
                "storage.postgres.connect_timeout_seconds",
                pg_defaults.connect_timeout_seconds,
                check_int(1, 60),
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
                check_literal("sqlite", "postgres"),
            ),
        ),
        sqlite_path=cast(
            "str | None",
            reader.read(
                section,
                "sqlite_path",
                "storage.sqlite_path",
                defaults.sqlite_path,
                check_non_empty_or_null,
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
                check_non_empty_or_null,
            ),
        ),
    )


def _parse_retailers(
    reader: FieldReader, root: Mapping[str, object]
) -> RetailersSettings:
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
            check_bool,
        )
        parsed[retailer] = RetailerSettings(store_password=cast("bool", flag))
    return RetailersSettings(
        amazon=parsed["amazon"], target=parsed["target"], walmart=parsed["walmart"]
    )


def _parse_grocery(reader: FieldReader, root: Mapping[str, object]) -> GrocerySettings:
    """Read the ``grocery`` section with its ``price_sources.bls`` subsection.

    Args:
        reader: The error collector.
        root: The top-level document.

    Returns:
        GrocerySettings: The parsed section (defaults for missing or invalid fields).
    """
    defaults = GrocerySettings()
    section = reader.section(
        root,
        "grocery",
        "",
        (
            "analysis_enabled",
            "lists_path",
            "overrides_path",
            "price_sources",
            "price_cache_refresh_days",
        ),
    )
    sources = reader.section(section, "price_sources", "grocery.", ("bls",))
    bls = reader.section(
        sources, "bls", "grocery.price_sources.", ("enabled", "area_code")
    )
    return GrocerySettings(
        analysis_enabled=cast(
            "bool",
            reader.read(
                section,
                "analysis_enabled",
                "grocery.analysis_enabled",
                defaults.analysis_enabled,
                check_bool,
            ),
        ),
        lists_path=cast(
            "str | None",
            reader.read(
                section,
                "lists_path",
                "grocery.lists_path",
                defaults.lists_path,
                check_non_empty_or_null,
            ),
        ),
        overrides_path=cast(
            "str | None",
            reader.read(
                section,
                "overrides_path",
                "grocery.overrides_path",
                defaults.overrides_path,
                check_non_empty_or_null,
            ),
        ),
        bls_enabled=cast(
            "bool",
            reader.read(
                bls,
                "enabled",
                "grocery.price_sources.bls.enabled",
                defaults.bls_enabled,
                check_bool,
            ),
        ),
        bls_area_code=cast(
            "str",
            reader.read(
                bls,
                "area_code",
                "grocery.price_sources.bls.area_code",
                defaults.bls_area_code,
                check_non_empty,
            ),
        ),
        price_cache_refresh_days=cast(
            "int",
            reader.read(
                section,
                "price_cache_refresh_days",
                "grocery.price_cache_refresh_days",
                defaults.price_cache_refresh_days,
                check_int(1, 365),
            ),
        ),
    )


def _parse_small_sections(
    reader: FieldReader, root: Mapping[str, object]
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
        orders, "sync_start_date", "orders.sync_start_date", None, check_date
    )
    # The categorization package validates its own nine keys; the reader
    # reports unknown keys and collects the errors.
    categorization_settings = parse_categorization(
        reader.section(root, "categorization", "", CATEGORIZATION_KEYS), reader.fail
    )
    splits = reader.section(root, "splits", "", ("mode",))
    mode = reader.read(
        splits,
        "mode",
        "splits.mode",
        SplitsSettings().mode,
        check_literal("per_category_tag", "per_item"),
    )
    grocery_settings = _parse_grocery(reader, root)
    # A valid string becomes its typed value; a missing or invalid one keeps the default.
    orders_settings = (
        OrdersSettings(sync_start_date=date.fromisoformat(cast("str", start)))
        if start is not None
        else OrdersSettings()
    )
    return (
        orders_settings,
        categorization_settings,
        SplitsSettings(mode=cast("SplitsMode", mode)),
        grocery_settings,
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
    reader = FieldReader()
    if not isinstance(document, dict):
        raise SettingsValidationError((FieldError("$", "must be a JSON object"),))
    root = cast("dict[str, object]", document)
    version = reader.read(
        root,
        "schema_version",
        "schema_version",
        SCHEMA_VERSION,
        check_int(SCHEMA_VERSION, SCHEMA_VERSION),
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
    grocery = settings.grocery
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
        "categorization": categorization_to_document(settings.categorization),
        "splits": {"mode": settings.splits.mode},
        "grocery": {
            "analysis_enabled": grocery.analysis_enabled,
            "lists_path": grocery.lists_path,
            "overrides_path": grocery.overrides_path,
            "price_sources": {
                "bls": {
                    "enabled": grocery.bls_enabled,
                    "area_code": grocery.bls_area_code,
                }
            },
            "price_cache_refresh_days": grocery.price_cache_refresh_days,
        },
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
