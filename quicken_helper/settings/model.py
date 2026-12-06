"""Typed, immutable settings of the desktop application (schema version 1).

Every section is a frozen dataclass whose field defaults are the documented
defaults of the settings contract, so ``DEFAULT_SETTINGS`` is the full default
document. Money-like values (``confidence_threshold``) are ``Decimal``; dates
are ``date``. ``Settings.extra`` carries unknown top-level keys of a settings
file so that a round trip does not drop keys written by a newer build.

The ``categorization`` section type, ``CategorizationSettings``, is defined in
``quicken_helper.categorization.settings`` and stays importable from this module.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from quicken_helper.categorization.settings import CategorizationSettings

RetailerId = Literal["amazon", "target", "walmart"]
RETAILER_IDS: tuple[RetailerId, ...] = ("amazon", "target", "walmart")
StorageEngineSetting = Literal["sqlite", "postgres"]
SplitsMode = Literal["per_category_tag", "per_item"]
SCHEMA_VERSION = 1


@dataclass(frozen=True)
class PostgresSettings:
    """Connection settings of the dedicated Postgres server (no password).

    The password lives in the credential store only.

    Attributes:
        host: Host name or address.
        port: TCP port, 1 to 65535.
        database: Database name.
        user: Role name.
        connect_timeout_seconds: Bounded connect timeout, 1 to 60 seconds.
    """

    host: str = "127.0.0.1"
    port: int = 55432
    database: str = "quicken_helper"
    user: str = "quicken_helper"
    connect_timeout_seconds: int = 5


@dataclass(frozen=True)
class StorageSettings:
    """Storage engine selection and identity.

    Attributes:
        engine: ``"sqlite"`` (default) or ``"postgres"``.
        sqlite_path: SQLite file path, or ``None`` for the data-directory default.
        postgres: The Postgres connection settings.
        database_id: The accepted database identity, or ``None`` before adoption.
    """

    engine: StorageEngineSetting = "sqlite"
    sqlite_path: str | None = None
    postgres: PostgresSettings = field(default_factory=PostgresSettings)
    database_id: str | None = None


@dataclass(frozen=True)
class OrdersSettings:
    """Retailer order synchronization settings.

    Attributes:
        sync_start_date: The first order date to synchronize.
    """

    sync_start_date: date = date(2025, 1, 1)


@dataclass(frozen=True)
class RetailerSettings:
    """Per-retailer settings.

    Attributes:
        store_password: Whether the user opted in to a vaulted retailer password.
    """

    store_password: bool = False


@dataclass(frozen=True)
class RetailersSettings:
    """Settings of each supported retailer.

    Attributes:
        amazon: Amazon settings.
        target: Target settings.
        walmart: Walmart settings.
    """

    amazon: RetailerSettings = field(default_factory=RetailerSettings)
    target: RetailerSettings = field(default_factory=RetailerSettings)
    walmart: RetailerSettings = field(default_factory=RetailerSettings)


@dataclass(frozen=True)
class SplitsSettings:
    """Split generation settings.

    Attributes:
        mode: ``"per_category_tag"`` (default) or ``"per_item"``.
    """

    mode: SplitsMode = "per_category_tag"


@dataclass(frozen=True)
class GrocerySettings:
    """Grocery analysis settings.

    Attributes:
        analysis_enabled: Whether grocery analysis runs.
        lists_path: Path of the working grocery list file, or ``None`` for
            the data-directory default.
        overrides_path: Path of the baseline override table, or ``None`` for
            the data-directory default.
        bls_enabled: Whether the BLS average-price source is used.
        bls_area_code: The BLS area code of the price series.
        price_cache_refresh_days: Age in days at which a cached price is
            requested again, 1 to 365.
    """

    analysis_enabled: bool = True
    lists_path: str | None = None
    overrides_path: str | None = None
    bls_enabled: bool = True
    bls_area_code: str = "0000"
    price_cache_refresh_days: int = 7


@dataclass(frozen=True)
class Settings:
    """The complete settings document.

    Instances are immutable; an update builds a new instance through
    ``quicken_helper.settings.validation.apply_changes``.

    Attributes:
        schema_version: The settings schema version (1).
        storage: Storage settings.
        orders: Order synchronization settings.
        retailers: Retailer settings.
        categorization: Categorization settings.
        splits: Split settings.
        grocery: Grocery analysis settings.
        extra: Unknown top-level keys preserved from a settings file.
    """

    schema_version: int = SCHEMA_VERSION
    storage: StorageSettings = field(default_factory=StorageSettings)
    orders: OrdersSettings = field(default_factory=OrdersSettings)
    retailers: RetailersSettings = field(default_factory=RetailersSettings)
    categorization: CategorizationSettings = field(
        default_factory=CategorizationSettings
    )
    splits: SplitsSettings = field(default_factory=SplitsSettings)
    grocery: GrocerySettings = field(default_factory=GrocerySettings)
    extra: Mapping[str, object] = field(default_factory=dict[str, object])


DEFAULT_SETTINGS = Settings()


def retailer_settings(settings: Settings, retailer_id: RetailerId) -> RetailerSettings:
    """Return the settings of one retailer.

    Args:
        settings: The settings document.
        retailer_id: The retailer identifier.

    Returns:
        RetailerSettings: The retailer's settings.

    Raises:
        ValueError: When ``retailer_id`` is not a supported retailer.
    """
    if retailer_id not in RETAILER_IDS:
        raise ValueError(f"Unknown retailer identifier: {retailer_id!r}")
    result: RetailerSettings = getattr(settings.retailers, retailer_id)
    return result
