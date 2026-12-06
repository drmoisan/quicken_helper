"""Recording accessors and fakes for the grocery wiring tests.

Every value is synthetic. The accessors record their calls so that a test can
assert which collaborator the composed service reached, and when.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from quicken_helper.categories.binding import CategoryServices
from quicken_helper.categories.model import CategoryDefinition
from quicken_helper.categorization.settings import CategorizationSettings
from quicken_helper.credentials.store import InMemoryCredentialStore
from quicken_helper.grocery.analysis import GroceryAnalysisService
from quicken_helper.grocery.wiring import (
    GroceryPorts,
    build_grocery_service,
    compose_grocery_ports,
)
from quicken_helper.settings.store import (
    InMemorySettingsFileSystem,
    SettingsSnapshot,
    SettingsStore,
)
from quicken_helper.storage.database import Database
from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.storage.selection import StorageStatus
from tests.categories.categories_support import MemoryFileStore
from tests.categorization.fakes import FakeCategorizerLlm, definition

FIXED_TIME = datetime(2026, 2, 1, 12, 0, tzinfo=UTC)
DATA_DIR = Path("/synthetic/data")
CONTENT_HASH = "synthetic-hash-1"
API_KEY = "synthetic-api-key"
DESCRIPTION = "Synthetic sparkling cider"
MERCHANT = "example-grocer"
OUTAGE = StorageStatus("sqlite", "unavailable", "synthetic outage", (), "available")
PURE_MODULES = (
    "model.py",
    "ports.py",
    "units.py",
    "normalize.py",
    "lists.py",
    "buckets.py",
    "baseline.py",
    "analysis.py",
)
DENIED_MODULES = frozenset(
    {"urllib", "sqlite3", "socket", "http"}
    | {
        f"quicken_helper.grocery.{name}"
        for name in (
            "bls",
            "repository",
            "lists_store",
            "overrides",
            "item_source",
            "judge",
            "grocery_settings",
            "wiring",
            "migrations",
        )
    }
    | {
        f"quicken_helper.{name}"
        for name in (
            "orders",
            "categorization",
            "categories",
            "storage",
            "settings",
            "credentials",
            "sidecar",
        )
    }
)


@dataclass(frozen=True)
class FakeActive:
    """The active definition of the fake category services."""

    definition: CategoryDefinition
    content_hash: str = CONTENT_HASH


@dataclass(frozen=True)
class FakeConfiguration:
    """A configuration that serves one active definition."""

    active: FakeActive


@dataclass(frozen=True)
class FakeCategoryServices:
    """Category services that serve one configuration."""

    configuration: FakeConfiguration


@dataclass
class Accessors:
    """Recording lazy accessors for ``build_grocery_service``.

    Attributes:
        database_value: The in-memory database, or ``None`` for an outage.
        credential_store: The in-memory credential store.
        files: The in-memory file store of the list and override files.
        llm: The scripted model client the factory returns.
        calls: The name of every accessor call, in order.
    """

    database_value: Database | None
    credential_store: InMemoryCredentialStore = field(
        default_factory=InMemoryCredentialStore
    )
    files: MemoryFileStore = field(default_factory=MemoryFileStore)
    llm: FakeCategorizerLlm = field(default_factory=FakeCategorizerLlm)
    calls: list[str] = field(default_factory=list[str])

    def database(self) -> Database:
        """Record the call; return the database or raise the outage."""
        self.calls.append("database")
        if self.database_value is None:
            raise StorageUnavailableError(OUTAGE)
        return self.database_value

    def read_settings(self) -> SettingsSnapshot:
        """Record the call and load the default settings (no file stored)."""
        self.calls.append("read_settings")
        store = SettingsStore(
            path=DATA_DIR / "settings.json", file_system=InMemorySettingsFileSystem()
        )
        return store.load()

    def credentials(self) -> InMemoryCredentialStore:
        """Record the call and return the credential store."""
        self.calls.append("credentials")
        return self.credential_store

    def category_services(self) -> CategoryServices:
        """Record the call and return the fake category services."""
        self.calls.append("category_services")
        fake = FakeCategoryServices(FakeConfiguration(FakeActive(definition())))
        return cast("CategoryServices", fake)

    def data_dir(self) -> Path:
        """Record the call and return the synthetic data directory."""
        self.calls.append("data_dir")
        return DATA_DIR

    def llm_factory(
        self, api_key: str, settings: CategorizationSettings
    ) -> FakeCategorizerLlm:
        """Return the scripted model client."""
        assert api_key == API_KEY
        assert settings.model_id
        return self.llm

    def ports(self) -> GroceryPorts:
        """Compose the grocery ports over the recording accessors."""
        return compose_grocery_ports(
            database=self.database,
            read_settings=self.read_settings,
            credentials=self.credentials,
            category_services=self.category_services,
            data_dir=self.data_dir,
            llm_factory=self.llm_factory,
            files=self.files,
        )

    def service(self) -> GroceryAnalysisService:
        """Build the grocery service over the recording accessors."""
        return build_grocery_service(
            database=self.database,
            read_settings=self.read_settings,
            credentials=self.credentials,
            category_services=self.category_services,
            data_dir=self.data_dir,
            llm_factory=self.llm_factory,
            files=self.files,
        )


class RecordingSelector:
    """A storage selector whose database is unavailable."""

    def database(self) -> Database:
        """Raise the synthetic storage outage."""
        raise StorageUnavailableError(OUTAGE)


@dataclass
class RecordingFoundation:
    """Foundation services that record every accessor call.

    Attributes:
        calls: The name of every accessor call, in order.
    """

    calls: list[str] = field(default_factory=list[str])

    def selector(self) -> RecordingSelector:
        """Record the call and return the unavailable selector."""
        self.calls.append("selector")
        return RecordingSelector()

    def credential_store(self) -> InMemoryCredentialStore:
        """Record the call and return an empty credential store."""
        self.calls.append("credential_store")
        return InMemoryCredentialStore()

    def read_settings(self) -> SettingsSnapshot:
        """Record the call and fail, because no test expects a settings read."""
        self.calls.append("read_settings")
        raise AssertionError("read_settings must not be called")
