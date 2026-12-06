"""The Amazon export adapter and the orchestrating import function.

``AmazonExportAdapter`` implements the merged ``OrderSourceAdapter``: its
``read`` opens the export source, classifies every CSV entry by its header,
validates the header of every order-history file, parses the rows of every
classified file, maps them to order drafts, derives the charges, links the
returns and refunds, and returns every final order. Every export error is raised
by ``read`` before the import service writes any order.

``import_amazon_export`` constructs the merged ``OrderImportService`` and calls
``import_from`` exactly once. The service filters by the sync start date and
upserts each order in its own transaction (PD-11, owner directive OD-24); this
module opens no transaction and catches no exception, so a failure or a
cancellation during the writes surfaces unchanged with earlier orders saved, and
a re-run of the same export repairs the store.

Log lines carry file names, counts, and error types only, never a cell value.
"""

from __future__ import annotations

import csv
import io
import logging
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING

from quicken_helper.orders.adapters.amazon.columns import (
    FileKind,
    classify_csv,
    normalize_header,
    validate_order_history_header,
)
from quicken_helper.orders.adapters.amazon.errors import ExportLayoutError
from quicken_helper.orders.adapters.amazon.mapper import (
    RETAILER,
    OrderHistoryFile,
    map_order_history,
)
from quicken_helper.orders.adapters.amazon.parsing import CsvTable, read_rows
from quicken_helper.orders.adapters.amazon.returns import (
    FinalOrder,
    finalize_orders,
)
from quicken_helper.orders.import_service import OrderImportService
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)

if TYPE_CHECKING:
    from datetime import date

    from quicken_helper.orders.adapters.amazon.columns import HeaderCheck
    from quicken_helper.orders.adapters.amazon.source import (
        ExportEntry,
        ExportSource,
    )
    from quicken_helper.orders.model import Order
    from quicken_helper.orders.repository import OrderRepository

__all__ = [
    "READ_LABEL",
    "AmazonExportAdapter",
    "AmazonImportResult",
    "AmazonReadReport",
    "import_amazon_export",
]

log = logging.getLogger(__name__)

READ_LABEL = "Reading Amazon export"

# The file kinds whose rows are parsed; every other kind is listed as ignored.
_PARSED_KINDS = frozenset(
    {FileKind.ORDER_HISTORY, FileKind.REFUND, FileKind.RETURN_REQUEST}
)


@dataclass(frozen=True, kw_only=True)
class AmazonReadReport:
    """What one ``AmazonExportAdapter.read`` call found besides the orders.

    Attributes:
        orders: The final orders with their review flags, in draft order.
        cancelled_row_count: Order-history rows excluded as cancelled.
        skipped_non_usd_count: Orders skipped because a row is not in USD.
        orphan_refund_count: Return and refund rows whose order is absent.
        ignored_files: Entries not parsed (digital, unknown, and non-CSV), sorted.
        unrecognized_columns: Extra order-history headers, in first-seen order.
    """

    orders: tuple[FinalOrder, ...]
    cancelled_row_count: int
    skipped_non_usd_count: int
    orphan_refund_count: int
    ignored_files: tuple[str, ...]
    unrecognized_columns: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class AmazonImportResult:
    """The result of one Amazon export import (spec ``## Inputs / Outputs``).

    Every value is a count or a name; no cell value is held.

    Attributes:
        orders_imported: Inserted plus updated plus unchanged orders.
        items_imported: Items of the orders the service did not skip.
        charges_imported: Charges of the orders the service did not skip.
        skipped_before_start_count: Orders dated before the sync start date.
        cancelled_row_count: Order-history rows excluded as cancelled.
        orphan_refund_count: Return and refund rows whose order is absent.
        skipped_non_usd_count: Orders skipped because a row is not in USD.
        flagged_order_count: Imported orders carrying at least one flag.
        flags: Each flag token with the number of imported orders carrying it,
            sorted by token.
        ignored_files: Entries not parsed, sorted.
        unrecognized_columns: Extra order-history headers, in first-seen order.
    """

    orders_imported: int
    items_imported: int
    charges_imported: int
    skipped_before_start_count: int
    cancelled_row_count: int
    orphan_refund_count: int
    skipped_non_usd_count: int
    flagged_order_count: int
    flags: Mapping[str, int]
    ignored_files: tuple[str, ...]
    unrecognized_columns: tuple[str, ...]


@dataclass(frozen=True)
class _ClassifiedEntry:
    """One CSV entry with the kind its header signature gives.

    Attributes:
        entry: The export entry.
        kind: The classified file kind.
        header_check: The validated header of an order-history entry, else
            ``None``.
    """

    entry: ExportEntry
    kind: FileKind
    header_check: HeaderCheck | None


def _read_header(entry: ExportEntry) -> tuple[str, ...]:
    """Return the normalized header of one CSV entry without parsing its rows.

    Args:
        entry: The export entry.

    Returns:
        The normalized header names; an empty entry has an empty header.

    Raises:
        ExportLayoutError: When the bytes are not UTF-8 text or the header line
            is not valid CSV.
    """
    try:
        text = entry.data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ExportLayoutError(
            f"{entry.name}: the file is not UTF-8 text", file_name=entry.name
        ) from error
    no_header: list[str] = []
    try:
        first = next(csv.reader(io.StringIO(text, newline="")), no_header)
    except csv.Error as error:
        raise ExportLayoutError(
            f"{entry.name}: the file is not valid CSV", file_name=entry.name
        ) from error
    return normalize_header(first)


def _classify(entries: Sequence[ExportEntry]) -> list[_ClassifiedEntry]:
    """Classify every CSV entry and validate every order-history header.

    Headers are validated before any rows are parsed, so a header drift is
    reported without reading the data.

    Args:
        entries: The CSV entries of the export.

    Returns:
        The entries with their kinds, in entry order.

    Raises:
        ExportLayoutError: When an entry is not UTF-8 text or valid CSV.
        ExportHeaderError: When an order-history header lacks a required column.
    """
    classified: list[_ClassifiedEntry] = []
    # Classify each entry by its header; only an order-history entry carries a
    # header check, because only its columns are mapped by name.
    for entry in entries:
        header = _read_header(entry)
        kind = classify_csv(header, file_name=entry.name)
        check = (
            validate_order_history_header(header, file_name=entry.name)
            if kind is FileKind.ORDER_HISTORY
            else None
        )
        classified.append(_ClassifiedEntry(entry, kind, check))
    return classified


def _unique_in_order(groups: Sequence[Sequence[str]]) -> tuple[str, ...]:
    """Return the names of several lists once each, in first-seen order.

    Args:
        groups: The name lists.

    Returns:
        The distinct names.
    """
    # Keep the first occurrence of each name across every list.
    return tuple(dict.fromkeys(name for group in groups for name in group))


class AmazonExportAdapter:
    """Reads the orders of one Amazon account-data export.

    Responsibilities: implement ``OrderSourceAdapter`` for the retailer
    ``amazon``; report read progress per classified file; check cancellation
    between files and per row batch. It writes nothing; persistence belongs to
    the import service.

    Usage: construct with an ``ExportSource`` and the progress reporter of the
    run (the import service calls ``read`` without one), pass the adapter to
    ``OrderImportService.import_from``, then read ``last_report`` for the counts
    beside the orders.

    Flow of ``read``: read the entries, classify them and validate every
    order-history header, require at least one order-history file, parse the
    rows of each classified file with one progress advance per file, map the
    drafts, and finalize the orders with charges, returns, and refunds.

    Attributes:
        last_report: The report of the latest ``read`` call, or ``None`` before
            the first call.
    """

    def __init__(
        self, source: ExportSource, *, progress: ProgressReporter = NULL_PROGRESS
    ) -> None:
        """Create the adapter.

        Args:
            source: The export to read.
            progress: The reporter of the read; used when ``read`` receives the
                default reporter.
        """
        self._source = source
        self._progress = progress
        self.last_report: AmazonReadReport | None = None

    @property
    def retailer(self) -> str:
        """Return ``amazon``, the retailer of every order this adapter reads."""
        return RETAILER

    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> Sequence[Order]:
        """Read, validate, and map every order of the export.

        Args:
            progress: A reporter that replaces the construction reporter when
                given; receives ``start`` with the classified CSV count and label
                ``Reading Amazon export``, one ``advance`` per file, and
                ``finish`` on every exit path after ``start``.
            cancellation: Checked before each file and per row batch; ``None``
                disables it.

        Returns:
            The final orders in draft order.

        Raises:
            OSError: When the source cannot be read.
            AmazonExportError: For a layout, header, value, or order error.
            OperationCancelledError: When the token is cancelled.

        Side effects:
            Sets ``last_report``; logs file names and counts.
        """
        reporter = self._progress if progress is NULL_PROGRESS else progress
        contents = self._source.read_entries()
        classified = _classify(contents.csv_entries)
        parsed = [item for item in classified if item.kind in _PARSED_KINDS]
        # The order-history files are the only source of orders; an export
        # without one is a layout error before any row is parsed.
        if not any(item.kind is FileKind.ORDER_HISTORY for item in parsed):
            raise ExportLayoutError("the export holds no order-history CSV")
        # Unparsed CSV entries and every non-CSV entry are reported as ignored.
        ignored = sorted(
            [item.entry.name for item in classified if item.kind not in _PARSED_KINDS]
            + list(contents.other_names)
        )
        tables = self._parse(parsed, reporter, cancellation)
        histories = [
            OrderHistoryFile(table=table, header=item.header_check)
            for item, table in zip(parsed, tables, strict=True)
            if item.header_check is not None
        ]
        mapped = map_order_history(histories)
        finalized = finalize_orders(
            mapped.drafts,
            return_tables=self._tables_of(parsed, tables, FileKind.RETURN_REQUEST),
            refund_tables=self._tables_of(parsed, tables, FileKind.REFUND),
        )
        self.last_report = AmazonReadReport(
            orders=finalized.orders,
            cancelled_row_count=mapped.cancelled_row_count,
            skipped_non_usd_count=mapped.skipped_non_usd_count,
            orphan_refund_count=finalized.orphan_refund_count,
            ignored_files=tuple(ignored),
            unrecognized_columns=_unique_in_order(
                [history.header.unrecognized_columns for history in histories]
            ),
        )
        log.info(
            "Read Amazon export: %d parsed files, %d ignored files, %d orders",
            len(parsed),
            len(ignored),
            len(finalized.orders),
        )
        return tuple(final.order for final in finalized.orders)

    @staticmethod
    def _parse(
        parsed: Sequence[_ClassifiedEntry],
        reporter: ProgressReporter,
        cancellation: CancellationToken | None,
    ) -> list[CsvTable]:
        """Parse the rows of every classified entry with per-file progress.

        Args:
            parsed: The classified entries to parse.
            reporter: The read reporter.
            cancellation: The token checked before each file and per row batch.

        Returns:
            The parsed tables in entry order.

        Raises:
            ExportLayoutError: When an entry is not valid CSV.
            OperationCancelledError: When the token is cancelled.
        """

        def check() -> None:
            """Raise when the read's token is cancelled (the row-batch callback)."""
            check_cancelled(cancellation)

        tables: list[CsvTable] = []
        reporter.start(len(parsed), label=READ_LABEL)
        try:
            # Parse one file at a time, checking cancellation first so that a
            # cancel request stops the read before the next file is parsed.
            for item in parsed:
                check_cancelled(cancellation)
                tables.append(
                    read_rows(
                        item.entry.data,
                        file_name=item.entry.name,
                        check_cancelled=check,
                    )
                )
                reporter.advance()
        finally:
            reporter.finish()
        return tables

    @staticmethod
    def _tables_of(
        parsed: Sequence[_ClassifiedEntry],
        tables: Sequence[CsvTable],
        kind: FileKind,
    ) -> list[CsvTable]:
        """Return the parsed tables of one file kind.

        Args:
            parsed: The classified entries, aligned with ``tables``.
            tables: The parsed tables.
            kind: The wanted kind.

        Returns:
            The tables of that kind in entry order.
        """
        # Keep the tables whose entry has the wanted kind.
        return [
            table
            for item, table in zip(parsed, tables, strict=True)
            if item.kind is kind
        ]


def _result(
    report: AmazonReadReport,
    *,
    sync_start: date,
    inserted: int,
    updated: int,
    unchanged: int,
    skipped_before_start: int,
) -> AmazonImportResult:
    """Build the import result from the read report and the service counts.

    Args:
        report: The adapter's read report.
        sync_start: The start date the service filtered by.
        inserted: Orders the service inserted.
        updated: Orders the service updated.
        unchanged: Orders the service left unchanged.
        skipped_before_start: Orders the service skipped as before the start.

    Returns:
        The import result; item, charge, and flag counts cover only the orders
        the service did not skip.
    """
    # The service skips exactly the orders dated before the start date, so the
    # same comparison selects the orders it wrote or confirmed unchanged.
    imported = [
        final for final in report.orders if final.order.order_date >= sync_start
    ]
    flag_counts: Counter[str] = Counter()
    # Count each flag once per imported order that carries it.
    for final in imported:
        flag_counts.update(final.flags)
    return AmazonImportResult(
        orders_imported=inserted + updated + unchanged,
        items_imported=sum(len(final.order.items) for final in imported),
        charges_imported=sum(len(final.order.charges) for final in imported),
        skipped_before_start_count=skipped_before_start,
        cancelled_row_count=report.cancelled_row_count,
        orphan_refund_count=report.orphan_refund_count,
        skipped_non_usd_count=report.skipped_non_usd_count,
        flagged_order_count=sum(1 for final in imported if final.flags),
        flags=MappingProxyType(dict(sorted(flag_counts.items()))),
        ignored_files=report.ignored_files,
        unrecognized_columns=report.unrecognized_columns,
    )


def import_amazon_export(
    source: ExportSource,
    *,
    repository: OrderRepository,
    sync_start: date,
    progress: ProgressReporter = NULL_PROGRESS,
    cancellation: CancellationToken | None = None,
) -> AmazonImportResult:
    """Import one Amazon export through the merged import service.

    The function constructs the adapter and ``OrderImportService`` and calls
    ``import_from`` once. It opens no transaction and catches no exception: an
    export error surfaces from the read before any write, and a failure or
    cancellation during the per-order writes surfaces unchanged with earlier
    orders saved (PD-11); importing the same export again repairs the store.

    Args:
        source: The export to read.
        repository: The order repository the service writes to.
        sync_start: Orders dated before it are skipped by the service.
        progress: Receives the read's progress and then the service's.
        cancellation: Checked by the read and by the service; ``None`` disables
            it.

    Returns:
        The import result.

    Raises:
        OSError: When the source cannot be read.
        AmazonExportError: For a defect in the export.
        OperationCancelledError: When the token is cancelled.

    Side effects:
        Writes orders through the repository, one transaction per order.
    """
    adapter = AmazonExportAdapter(source, progress=progress)
    service = OrderImportService(repository, sync_start=sync_start)
    summary = service.import_from(adapter, progress=progress, cancellation=cancellation)
    report = adapter.last_report
    # The service reads the adapter exactly once before writing, so a returned
    # summary implies a report.
    assert report is not None
    result = _result(
        report,
        sync_start=sync_start,
        inserted=summary.inserted_count,
        updated=summary.updated_count,
        unchanged=summary.unchanged_count,
        skipped_before_start=summary.skipped_before_start_count,
    )
    log.info(
        "Imported Amazon export: %d orders, %d skipped before start",
        result.orders_imported,
        result.skipped_before_start_count,
    )
    return result
