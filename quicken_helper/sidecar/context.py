"""Injected services, session state, and the handler context of the sidecar.

- ``SidecarServices`` (SD24): a frozen dataclass of the callables through which
  handlers reach the controllers and the file system. Each field defaults to a
  module-level production function that looks its controller up at call time,
  so tests inject fakes without temporary files, threads, or waits.
- ``SidecarState`` (SD10, SD11): the ``DataSession`` and the optional
  ``MatchSession`` and ``CategoryMatchSession``; a load drops both match
  sessions so that indices always refer to the loaded files.
- ``HandlerContext``: what every handler receives.
- ``OrdersBackend``: the order and match repositories, the match service, and
  the sync start date. ``SidecarServices.orders_backend`` builds it and
  ``SidecarState.require_orders`` caches it on the first ``orders.*`` request,
  so a sidecar that never calls an ``orders.*`` method opens no database for
  orders. Each successful ``settings.update`` drops the cached backend
  (``SidecarState.drop_orders_backend``), so the next ``orders.*`` request
  builds it again from the current storage selector and settings.
- ``default_import_amazon_export``: the production import of
  ``orders.amazon.import``; it builds its own order repository and reads the
  sync start date from the settings on each call.
- ``default_categorization_service``: the production default of
  ``SidecarServices.categorization``. Its module-level import of the Claude
  adapter loads the adapter module when the sidecar starts.

Nothing is constructed at import time.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from quicken_helper.categories.binding import CategoryServices, open_category_services
from quicken_helper.categorization.anthropic_adapter import AnthropicCategorizerLlm
from quicken_helper.categorization.service import CategorizationService
from quicken_helper.controllers import conversion_pipeline, io_service, match_excel
from quicken_helper.controllers.category_match_session import CategoryMatchSession
from quicken_helper.controllers.conversion_pipeline import (
    ConversionContext,
    ConversionRequest,
)
from quicken_helper.controllers.data_session import DataSession
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.data_model.excel import ExcelTransaction
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.grocery.analysis import GroceryAnalysisService
from quicken_helper.grocery.wiring import default_grocery_service
from quicken_helper.legacy import qdx_probe
from quicken_helper.orders.adapters.amazon.adapter import (
    AmazonImportResult,
    import_amazon_export,
)
from quicken_helper.orders.adapters.amazon.source import (
    DirectoryExportSource,
    ExportSource,
    ZipExportSource,
)
from quicken_helper.orders.adapters.sync_history import SyncHistoryRepository
from quicken_helper.orders.match_repository import MatchRepository
from quicken_helper.orders.matching.service import OrderMatchService
from quicken_helper.orders.repository import OrderRepository
from quicken_helper.sidecar.foundation_services import (
    default_foundation,
    default_read_settings,
    default_storage_status,
    default_update_settings,
    storage_error_to_rpc,
)
from quicken_helper.sidecar.framing import INVALID_STATE, JsonObject, RpcError
from quicken_helper.sidecar.tasks import DeferredStart, TaskManager
from quicken_helper.splits.repository import SplitReviewRepository
from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.utilities.progress import CancellationToken, ProgressReporter

if TYPE_CHECKING:
    from quicken_helper.categorization.settings import CategorizationSettings
    from quicken_helper.credentials.store import CredentialStore
    from quicken_helper.settings.store import SettingsSnapshot
    from quicken_helper.storage.database import Database
    from quicken_helper.storage.selection import StorageStatus


def default_load_qif(
    session: DataSession,
    path: Path,
    encoding: str,
    progress: ProgressReporter,
    cancellation: CancellationToken,
) -> list[ITransaction]:
    """Load QIF transactions through ``DataSession.load_qif`` (SD23).

    Args:
        session: The data session that stores the result.
        path: The QIF file.
        encoding: The text encoding.
        progress: The task's progress reporter.
        cancellation: The task's cancellation token.

    Returns:
        list[ITransaction]: The session's QIF transactions.
    """
    return session.load_qif(
        path, encoding=encoding, progress=progress, cancellation=cancellation
    )


def default_load_excel(
    session: DataSession,
    path: Path,
    progress: ProgressReporter,
    cancellation: CancellationToken,
) -> list[ExcelTransaction]:
    """Load Excel transactions through ``DataSession.load_excel`` (SD23).

    Args:
        session: The data session that stores the result.
        path: The workbook.
        progress: The task's progress reporter.
        cancellation: The task's cancellation token.

    Returns:
        list[ExcelTransaction]: The session's Excel transactions.
    """
    return session.load_excel(path, progress=progress, cancellation=cancellation)


def default_run_conversion(
    request: ConversionRequest,
    progress: ProgressReporter,
    cancellation: CancellationToken,
) -> ConversionContext:
    """Run ``conversion_pipeline.run_conversion_pipeline`` for ``request``.

    Args:
        request: The conversion options.
        progress: The task's progress reporter.
        cancellation: The task's cancellation token.

    Returns:
        ConversionContext: The final pipeline context.
    """
    return conversion_pipeline.run_conversion_pipeline(
        request, progress=progress, cancellation=cancellation
    )


def default_extract_qif_categories(records: list[dict[str, Any]]) -> list[str]:
    """Return the QIF category names through ``match_excel.extract_qif_categories``."""
    return match_excel.extract_qif_categories(records)


def default_extract_excel_categories(path: Path) -> list[str]:
    """Return the Excel category names through ``match_excel.extract_excel_categories``."""
    return match_excel.extract_excel_categories(path)


def default_apply_excel_splits(session: MatchSession) -> int:
    """Copy matched Excel splits onto bank transactions, as the Tk merge save does (SD20).

    Bank transactions that hold a transfer are left unchanged by the controller.

    Args:
        session: The match session whose pairs receive the Excel splits.

    Returns:
        int: The number of pairs skipped because the bank transaction holds a
        transfer, as returned by ``match_excel.apply_excel_splits``.
    """
    return match_excel.apply_excel_splits(session, clear_top_category=True)


def default_build_matched_only_txns(session: MatchSession) -> list[ITransaction]:
    """Return the matched bank transactions through ``match_excel.build_matched_only_txns``."""
    return match_excel.build_matched_only_txns(session)


def default_write_qif(transactions: Sequence[object], path: Path) -> None:
    """Write ``transactions`` to ``path`` through ``io_service.write_qif``."""
    io_service.write_qif(transactions, path)


def default_path_exists(path: Path) -> bool:
    """Return whether ``path`` exists (the SD21 overwrite check)."""
    return path.exists()


def default_apply_categories_to_excel(
    session: CategoryMatchSession, excel_path: Path, output_path: Path
) -> Path:
    """Write the normalized workbook through ``CategoryMatchSession.apply_to_excel``.

    Args:
        session: The category session holding the mapping.
        excel_path: The loaded workbook.
        output_path: The workbook to write.

    Returns:
        Path: The path written.
    """
    return session.apply_to_excel(excel_path, output_path)


@dataclass(frozen=True)
class OrdersBackend:
    """The orders collaborators of the ``orders.*`` handlers.

    Attributes:
        orders: The order repository.
        matches: The match repository.
        service: The match service over both repositories.
        sync_start: The first order date that is matched (from the settings).
    """

    orders: OrderRepository
    matches: MatchRepository
    service: OrderMatchService
    sync_start: date


def default_orders_clock() -> datetime:
    """Return the current UTC time (the ``imported_at`` clock of the backend)."""
    return datetime.now(UTC)


def default_orders_database() -> Database:
    """Return the ready storage database of ``default_foundation()``.

    Raises:
        StorageUnavailableError: When storage is not ready.
    """
    return default_foundation().selector().database()


def default_orders_backend(
    *,
    database: Callable[[], Database] = default_orders_database,
    read_settings: Callable[[], SettingsSnapshot] = default_read_settings,
    clock: Callable[[], datetime] = default_orders_clock,
) -> OrdersBackend:
    """Build the orders backend over the storage database and the settings.

    Args:
        database: Returns the storage database (the connection provider).
        read_settings: Returns the settings; ``orders.sync_start_date`` is the
            sync start (default 2025-01-01).
        clock: The ``imported_at`` clock of the order repository.

    Returns:
        OrdersBackend: Repositories and service over one database.

    Raises:
        StorageUnavailableError: When storage is not ready.
    """
    sync_start = read_settings().settings.orders.sync_start_date
    provider = database()
    orders = OrderRepository(provider, clock=clock)
    matches = MatchRepository(provider)
    return OrdersBackend(
        orders=orders,
        matches=matches,
        service=OrderMatchService(orders, matches, sync_start=sync_start),
        sync_start=sync_start,
    )


def default_credential_store() -> CredentialStore:
    """Return the production credential store of ``default_foundation()``.

    The store is built on first use by the foundation, not at import time.

    Returns:
        CredentialStore: The keyring-backed store.
    """
    return default_foundation().credential_store()


def default_sync_history(
    *,
    database: Callable[[], Database] = default_orders_database,
    clock: Callable[[], datetime] = default_orders_clock,
) -> SyncHistoryRepository:
    """Build the retailer sync-history repository over the storage database.

    Args:
        database: Returns the storage database (the same one as the orders).
        clock: The ``updated_at`` clock of the repository.

    Returns:
        SyncHistoryRepository: The repository.

    Raises:
        StorageUnavailableError: When storage is not ready.
    """
    return SyncHistoryRepository(database(), clock=clock)


def default_review_repository() -> SplitReviewRepository:
    """Build the split review repository over the storage database.

    Raises:
        StorageUnavailableError: When storage is not ready.
    """
    return SplitReviewRepository(default_orders_database(), clock=default_orders_clock)


def amazon_export_source(path: str) -> ExportSource:
    """Return the export source of a ZIP archive or an extracted folder path.

    Args:
        path: The ``orders.amazon.import`` path.

    Returns:
        ExportSource: A ZIP source for a ``.zip`` path (case-insensitive),
        otherwise a folder source.
    """
    # The suffix decides without touching the file system; a missing file or
    # folder then surfaces as OSError from the read.
    if path.lower().endswith(".zip"):
        return ZipExportSource(path)
    return DirectoryExportSource(path)


def default_import_amazon_export(
    path: str,
    progress: ProgressReporter,
    cancellation: CancellationToken,
    *,
    read_settings: Callable[[], SettingsSnapshot] = default_read_settings,
    database: Callable[[], Database] = default_orders_database,
    clock: Callable[[], datetime] = default_orders_clock,
    run_import: Callable[..., AmazonImportResult] = import_amazon_export,
) -> AmazonImportResult:
    """Import one Amazon export into the storage database (``orders.amazon.import``).

    The sync start date is read from the settings at call time and passed to
    the orchestrating function, which imports through the unchanged import
    service with one transaction per order (PD-11).

    Args:
        path: The ZIP archive or folder of the export.
        progress: The task's progress reporter.
        cancellation: The task's cancellation token.
        read_settings: Returns the settings; ``orders.sync_start_date`` is the
            start date.
        database: Returns the storage database.
        clock: The ``imported_at`` clock of the order repository.
        run_import: The orchestrating function; ``import_amazon_export``.

    Returns:
        AmazonImportResult: The import counts and names.

    Raises:
        StorageUnavailableError: When storage is not ready.
        OSError: When the export cannot be read.
        AmazonExportError: For a defect in the export.
        OperationCancelledError: When the token is cancelled.
    """
    sync_start = read_settings().settings.orders.sync_start_date
    repository = OrderRepository(database(), clock=clock)
    return run_import(
        amazon_export_source(path),
        repository=repository,
        sync_start=sync_start,
        progress=progress,
        cancellation=cancellation,
    )


def default_categorization_service() -> CategorizationService:
    """Build a categorization service over ``default_foundation()`` (D15).

    The function holds no state: each call returns a new service. Building it
    opens no storage connection, reads no credential, and constructs no SDK
    client, because the service receives lazy accessors and the adapter class
    as its model-client factory.

    Returns:
        CategorizationService: A service whose database, credential store, and
        ``categorization`` settings are read from the foundation on first use.
    """
    foundation = default_foundation()

    def database() -> Database:
        """Return the ready storage database (raises when storage is not ready)."""
        return foundation.selector().database()

    def settings() -> CategorizationSettings:
        """Return the ``categorization`` section of the current settings."""
        return foundation.read_settings().settings.categorization

    return CategorizationService(
        database=database,
        credentials=foundation.credential_store,
        settings=settings,
        llm_factory=AnthropicCategorizerLlm,
    )


@dataclass(frozen=True)
class SidecarServices:
    """The callables through which handlers reach controllers and files (SD24).

    Every field has a production default defined in this module; tests pass
    fakes for the fields they exercise.

    Attributes:
        load_qif: ``(session, path, encoding, progress, token)`` QIF load.
        load_excel: ``(session, path, progress, token)`` Excel load.
        run_conversion: ``(request, progress, token)`` conversion run.
        extract_qif_categories: QIF category names from SD13 records.
        extract_excel_categories: Excel category names from a workbook path.
        apply_excel_splits: Copies matched Excel splits onto bank rows and
            returns the number of transfer pairs it skipped.
        build_matched_only_txns: Matched bank transactions of a session.
        write_qif: Writes transactions to a QIF path.
        path_exists: Existence check of an output path.
        apply_categories_to_excel: ``(session, excel_path, output_path)``
            normalized workbook write.
        read_settings: Reads and validates the settings file
            (``settings.get``); the default builds the settings store lazily.
        update_settings: Applies a partial settings change set
            (``settings.update``); the default also applies the retailer
            password policy and invalidates storage after a ``storage`` change.
        storage_status: ``(refresh)`` storage status (``storage.status``); the
            default builds the storage selector lazily.
        orders_backend: Builds the ``OrdersBackend``; called by
            ``SidecarState.require_orders`` on the first ``orders.*`` request
            and again on the first one after each successful
            ``settings.update``.
        open_category_services: Builds the category services on the first
            ``categories.*`` call; the default is
            ``binding.open_category_services``.
        credential_store: Returns the credential store of the stored retailer
            login (``orders.sync.*``); the default is the keyring-backed store.
        sync_history: Builds the retailer sync-history repository over the
            storage database; called per ``orders.sync.submit`` and
            ``orders.sync.status`` request.
        import_amazon_export: ``(path, progress, token)`` Amazon export import
            (``orders.amazon.import``); the default is
            ``default_import_amazon_export``.
        categorization: Returns a ``CategorizationService`` for the
            ``categorize.*`` handlers; the default builds one lazily and
            performs no I/O.
        review_repository: Builds the split review repository for one
            ``review.*`` request.
        run_probe: ``(qdx, data_model, out)`` QDX probe run of ``probe.run``;
            returns the report text and the artifact paths written. The
            default is ``quicken_helper.legacy.qdx_probe.run_probe``.
        grocery_service: Returns a ``GroceryAnalysisService`` for the
            ``grocery.*`` handlers; the default is
            ``quicken_helper.grocery.wiring.default_grocery_service``, which
            builds one lazily and performs no I/O.
    """

    load_qif: Callable[
        [DataSession, Path, str, ProgressReporter, CancellationToken],
        list[ITransaction],
    ] = default_load_qif
    load_excel: Callable[
        [DataSession, Path, ProgressReporter, CancellationToken],
        list[ExcelTransaction],
    ] = default_load_excel
    run_conversion: Callable[
        [ConversionRequest, ProgressReporter, CancellationToken], ConversionContext
    ] = default_run_conversion
    extract_qif_categories: Callable[[list[dict[str, Any]]], list[str]] = (
        default_extract_qif_categories
    )
    extract_excel_categories: Callable[[Path], list[str]] = (
        default_extract_excel_categories
    )
    apply_excel_splits: Callable[[MatchSession], int] = default_apply_excel_splits
    build_matched_only_txns: Callable[[MatchSession], list[ITransaction]] = (
        default_build_matched_only_txns
    )
    write_qif: Callable[[Sequence[object], Path], None] = default_write_qif
    path_exists: Callable[[Path], bool] = default_path_exists
    apply_categories_to_excel: Callable[[CategoryMatchSession, Path, Path], Path] = (
        default_apply_categories_to_excel
    )
    read_settings: Callable[[], SettingsSnapshot] = default_read_settings
    update_settings: Callable[[Mapping[str, object]], SettingsSnapshot] = (
        default_update_settings
    )
    storage_status: Callable[[bool], StorageStatus] = default_storage_status
    orders_backend: Callable[[], OrdersBackend] = default_orders_backend
    open_category_services: Callable[[], CategoryServices] = open_category_services
    credential_store: Callable[[], CredentialStore] = default_credential_store
    sync_history: Callable[[], SyncHistoryRepository] = default_sync_history
    import_amazon_export: Callable[
        [str, ProgressReporter, CancellationToken], AmazonImportResult
    ] = default_import_amazon_export
    categorization: Callable[[], CategorizationService] = default_categorization_service
    review_repository: Callable[[], SplitReviewRepository] = default_review_repository
    run_probe: Callable[[Path, Path | None, Path | None], tuple[str, list[Path]]] = (
        qdx_probe.run_probe
    )
    grocery_service: Callable[[], GroceryAnalysisService] = default_grocery_service


def _invalid_state(required: str) -> RpcError:
    """Return the -32002 error naming the ``required`` state."""
    return RpcError(INVALID_STATE, data={"required": required})


@dataclass
class SidecarState:
    """Session state shared by the handlers (SD10, SD11).

    Thread safety: no locks; the dispatcher's busy gate (SD7) ensures that at
    most one task, or the read loop when no task runs, uses the state.

    Attributes:
        data: The loaded QIF and Excel data.
        match_session: The transaction matching session, or ``None``.
        category_session: The category matching session, or ``None``.
        orders_backend: The orders backend once built, or ``None``; built on
            the first ``orders.*`` request and dropped after each successful
            ``settings.update``.
        categories: The category services, built by the first ``categories.*``
            call and kept for the process, or ``None`` before that call.
    """

    data: DataSession = field(default_factory=DataSession)
    match_session: MatchSession | None = None
    category_session: CategoryMatchSession | None = None
    orders_backend: OrdersBackend | None = None
    categories: CategoryServices | None = None

    def require_orders(self, factory: Callable[[], OrdersBackend]) -> OrdersBackend:
        """Return the orders backend, building it with ``factory`` when none is cached.

        The backend is built on the first ``orders.*`` request and again on the
        first one after each successful ``settings.update``, which drops it
        through ``drop_orders_backend``.

        Args:
            factory: The ``SidecarServices.orders_backend`` factory.

        Returns:
            OrdersBackend: The cached backend.

        Raises:
            RpcError: -32002 (``required`` ``storage``) when storage is not ready;
                nothing is cached then, so a later call retries.
        """
        # Build only when nothing is cached: at first use or after a drop.
        if self.orders_backend is None:
            try:
                self.orders_backend = factory()
            except StorageUnavailableError as error:
                raise storage_error_to_rpc(error) from error
        return self.orders_backend

    def drop_orders_backend(self) -> None:
        """Discard the cached orders backend after a settings change.

        The backend holds the storage database and the ``orders.sync_start_date``
        read when it was built, so a change of either makes it stale. The
        backend does not own its database, so dropping the reference disposes
        nothing.

        Returns:
            None. Side effect: the next ``require_orders`` call builds a new
            backend from the current storage selector and settings.
        """
        self.orders_backend = None

    def drop_match_sessions(self) -> None:
        """Drop both match sessions after a load of either side (SD10).

        Returns:
            None.
        """
        self.match_session = None
        self.category_session = None

    def require_match_session(self) -> MatchSession:
        """Return the transaction session; -32002 (``invalid_state``) when absent."""
        if self.match_session is None:
            raise _invalid_state("match_session")
        return self.match_session

    def require_category_session(self) -> CategoryMatchSession:
        """Return the category session; -32002 (``invalid_state``) when absent."""
        if self.category_session is None:
            raise _invalid_state("category_session")
        return self.category_session

    def require_both_loaded(self) -> Path:
        """Check that both sides are loaded and return the Excel path.

        Returns:
            Path: The loaded workbook path.

        Raises:
            RpcError: -32002 when the QIF or the Excel side is not loaded.
        """
        if self.data.qif_path is None:
            raise _invalid_state("qif_loaded")
        if self.data.excel_path is None:
            raise _invalid_state("excel_loaded")
        return self.data.excel_path


@dataclass(frozen=True)
class HandlerContext:
    """What every method handler receives.

    Attributes:
        state: The session state.
        services: The injected services.
        tasks: The task manager for long-running methods.
    """

    state: SidecarState
    services: SidecarServices
    tasks: TaskManager


# A method handler: reads its params, checks preconditions synchronously, and
# returns the response result or, for a long-running method, a DeferredStart.
type Handler = Callable[[HandlerContext, JsonObject], JsonObject | DeferredStart]
