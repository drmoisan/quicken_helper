"""Composition of the grocery analysis service from its adapters.

``compose_grocery_ports`` builds the adapters of the grocery ports over lazy
accessors, ``build_grocery_service`` wraps them in a
``GroceryAnalysisService``, and ``default_grocery_service`` supplies the
production accessors. Nothing is read when a service is built: the database,
the settings file, the credential store, the category services, and the data
directory are each reached only when a service operation needs them, so a
storage outage surfaces from the operation as ``StorageUnavailableError``.

Importing this module runs no call: it touches no file, database, or network.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cache, partial
from pathlib import Path
from typing import TYPE_CHECKING

from quicken_helper.categories.binding import open_category_services
from quicken_helper.categories.file_store import LocalFileStore
from quicken_helper.categorization.anthropic_adapter import AnthropicCategorizerLlm
from quicken_helper.categorization.repository import CategorizationRepository
from quicken_helper.grocery.analysis import GroceryAnalysisService
from quicken_helper.grocery.baseline import BaselineResolver
from quicken_helper.grocery.bls import BlsPriceSource
from quicken_helper.grocery.grocery_settings import GrocerySettingsReader
from quicken_helper.grocery.item_source import OrdersGroceryItemSource
from quicken_helper.grocery.judge import ClaudeGroceryJudge
from quicken_helper.grocery.lists_store import FileGroceryListStore
from quicken_helper.grocery.overrides import OverrideTable
from quicken_helper.grocery.repository import SqlGroceryRepository
from quicken_helper.orders.match_repository import MatchRepository
from quicken_helper.orders.repository import OrderRepository
from quicken_helper.settings.paths import resolve_data_dir
from quicken_helper.sidecar.foundation_services import default_foundation

if TYPE_CHECKING:
    from quicken_helper.categories.binding import CategoryServices
    from quicken_helper.categories.file_store import TextFileStore
    from quicken_helper.categories.working_copy import ActiveDefinition
    from quicken_helper.categorization.llm_client import CategorizerLlm
    from quicken_helper.categorization.settings import CategorizationSettings
    from quicken_helper.credentials.store import CredentialStore
    from quicken_helper.settings.store import SettingsSnapshot
    from quicken_helper.storage.database import Database

__all__ = [
    "GroceryPorts",
    "TextFileSeams",
    "build_grocery_service",
    "compose_grocery_ports",
    "default_grocery_service",
]

_ENCODING = "utf-8"


class TextFileSeams:
    """Text file seams of the grocery file adapters over a byte file store.

    Purpose: the list store and the override table take callables over text
    locations; this class serves them from one ``TextFileStore``, the file
    seam the categories package already uses.

    Usage: construct with the store and pass the bound methods as seams.
    Nothing is read at construction.

    Side effects: each method reads or writes one file through the store.
    """

    def __init__(self, store: TextFileStore) -> None:
        """Store the byte file store.

        Args:
            store: Reads and writes whole files as bytes.

        Returns:
            None
        """
        self._store = store

    def read_optional(self, location: str) -> str | None:
        """Return the text at ``location``, or ``None`` when no file exists.

        Args:
            location: The file location.

        Returns:
            str | None: The decoded text, or ``None`` for an absent file.

        Raises:
            OSError: When the file exists but cannot be read.
        """
        data = self._store.read_bytes(Path(location))
        return None if data is None else data.decode(_ENCODING)

    def read_text(self, location: str) -> str:
        """Return the text at ``location``.

        Args:
            location: The file location.

        Returns:
            str: The decoded text.

        Raises:
            FileNotFoundError: When no file exists at the location.
            OSError: When the file exists but cannot be read.
        """
        text = self.read_optional(location)
        if text is None:
            raise FileNotFoundError(location)
        return text

    def write_text(self, location: str, text: str) -> None:
        """Write ``text`` to ``location`` through the store.

        Args:
            location: The file location.
            text: The new content.

        Returns:
            None

        Raises:
            OSError: When the file cannot be written.
        """
        self._store.write_bytes(Path(location), text.encode(_ENCODING))

    def exists(self, location: str) -> bool:
        """Return whether a file exists at ``location``.

        Args:
            location: The file location.

        Returns:
            bool: ``True`` when the store returns content for the location.
        """
        return self._store.read_bytes(Path(location)) is not None


@dataclass(frozen=True, kw_only=True)
class GroceryPorts:
    """The composed adapters of the grocery analysis.

    Attributes:
        item_source: Reads the grocery items from stored orders and matches.
        judge: Classifies an item that matches no list entry.
        repository: Stores the analysis state.
        list_store: Loads and saves the working list file.
        overrides: The override table, first source of the baseline chain.
        resolver: The baseline chain: the override table, then the BLS source.
        settings: Reads the grocery settings and the BLS key.
        definition_version: Returns the content hash of the active category
            definition; the item source reads results of that version.
    """

    item_source: OrdersGroceryItemSource
    judge: ClaudeGroceryJudge
    repository: SqlGroceryRepository
    list_store: FileGroceryListStore
    overrides: OverrideTable
    resolver: BaselineResolver
    settings: GrocerySettingsReader
    definition_version: Callable[[], str]


def compose_grocery_ports(
    *,
    database: Callable[[], Database],
    read_settings: Callable[[], SettingsSnapshot],
    credentials: Callable[[], CredentialStore],
    category_services: Callable[[], CategoryServices],
    data_dir: Callable[[], Path],
    llm_factory: Callable[[str, CategorizationSettings], CategorizerLlm],
    files: TextFileStore,
) -> GroceryPorts:
    """Build the grocery adapters over lazy accessors, calling none of them.

    Args:
        database: Returns the ready storage database; it may raise
            ``StorageUnavailableError``, which no adapter catches.
        read_settings: Returns the current settings snapshot.
        credentials: Returns the credential store.
        category_services: Returns the categories services of the process.
        data_dir: Returns the user data directory.
        llm_factory: Builds the model client from an API key and the
            ``categorization`` settings.
        files: The file seam of the list file and the override table.

    Returns:
        GroceryPorts: The adapters; the baseline chain holds exactly the
        override table and then the BLS source.
    """

    def active() -> ActiveDefinition:
        """Return the active category definition with its content hash."""
        return category_services().configuration.active

    def definition_version() -> str:
        """Return the content hash of the active category definition."""
        return active().content_hash

    def categorization() -> CategorizationRepository:
        """Return a categorization repository over the ready database."""
        return CategorizationRepository(database())

    settings = GrocerySettingsReader(
        read_settings=read_settings, credentials=credentials, data_dir=data_dir
    )
    text_files = TextFileSeams(files)
    repository = SqlGroceryRepository(database)
    overrides = OverrideTable(settings.overrides_path, text_files.read_optional)
    bls = BlsPriceSource(repository=repository, config=settings.bls_config)
    return GroceryPorts(
        item_source=OrdersGroceryItemSource(
            # The order repository stamps imports with the current UTC time.
            orders=lambda: OrderRepository(
                database(), clock=partial(datetime.now, UTC)
            ),
            matches=lambda: MatchRepository(database()),
            categorization=categorization,
            definition_version=definition_version,
        ),
        judge=ClaudeGroceryJudge(
            credentials=credentials,
            settings=lambda: read_settings().settings.categorization,
            repository=categorization,
            definition=lambda: active().definition,
            llm_factory=llm_factory,
        ),
        repository=repository,
        list_store=FileGroceryListStore(
            settings.lists_path,
            read_text=text_files.read_text,
            write_text=text_files.write_text,
            exists=text_files.exists,
        ),
        overrides=overrides,
        # FR-18 order: an override price wins over a BLS price. No other
        # price source is part of the chain.
        resolver=BaselineResolver((overrides, bls)),
        settings=settings,
        definition_version=definition_version,
    )


def build_grocery_service(
    *,
    database: Callable[[], Database],
    read_settings: Callable[[], SettingsSnapshot],
    credentials: Callable[[], CredentialStore],
    category_services: Callable[[], CategoryServices],
    data_dir: Callable[[], Path],
    llm_factory: Callable[[str, CategorizationSettings], CategorizerLlm],
    files: TextFileStore,
) -> GroceryAnalysisService:
    """Build the grocery analysis service over lazy accessors.

    This function is a thin wrapper over ``compose_grocery_ports``: it passes
    the composed adapters to the service. No accessor is called until a
    service operation runs.

    Args:
        database: Returns the ready storage database; it may raise
            ``StorageUnavailableError``, which propagates from the operation.
        read_settings: Returns the current settings snapshot.
        credentials: Returns the credential store.
        category_services: Returns the categories services of the process.
        data_dir: Returns the user data directory.
        llm_factory: Builds the model client from an API key and the
            ``categorization`` settings.
        files: The file seam of the list file and the override table.

    Returns:
        GroceryAnalysisService: The service over the composed adapters.
    """
    ports = compose_grocery_ports(
        database=database,
        read_settings=read_settings,
        credentials=credentials,
        category_services=category_services,
        data_dir=data_dir,
        llm_factory=llm_factory,
        files=files,
    )
    return GroceryAnalysisService(
        item_source=ports.item_source,
        judge=ports.judge,
        repository=ports.repository,
        list_store=ports.list_store,
        resolver=ports.resolver,
        enabled=ports.settings.analysis_enabled,
        overrides_status=ports.overrides.status,
    )


def default_grocery_service() -> GroceryAnalysisService:
    """Build a grocery analysis service over ``default_foundation()``.

    Each call returns a new service. Building it opens no storage connection,
    reads no settings file or credential, resolves no data directory, and
    constructs no SDK client: the service receives lazy accessors and the
    adapter class as its model-client factory. The categories services are
    built on first use and then kept for the life of the service.

    Returns:
        GroceryAnalysisService: A service whose database, settings,
        credential store, category services, and data directory are read on
        first use.
    """
    foundation = default_foundation()

    def database() -> Database:
        """Return the ready storage database (raises when storage is not ready)."""
        return foundation.selector().database()

    return build_grocery_service(
        database=database,
        read_settings=foundation.read_settings,
        credentials=foundation.credential_store,
        category_services=cache(open_category_services),
        data_dir=partial(resolve_data_dir, os.environ),
        llm_factory=AnthropicCategorizerLlm,
        files=LocalFileStore(),
    )
