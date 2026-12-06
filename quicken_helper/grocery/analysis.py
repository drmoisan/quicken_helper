"""Grocery analysis over ports (FR-10 to FR-16, FR-24 to FR-26).

``GroceryAnalysisService`` is application logic: it reads grocery items from
the item source, classifies each item (deposit pattern, then list, then
judgment), resolves a baseline price for a necessary item, partitions each
line total, checks each transaction, and stores the item rows and the summary
row of a transaction in one repository call. It imports no I/O module; every
collaborator is an injected port or callable.

Log records carry counts only: no description, amount, or path.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from types import MappingProxyType

from quicken_helper.grocery.baseline import BaselineResolver
from quicken_helper.grocery.buckets import check_transaction
from quicken_helper.grocery.line_analysis import OrderAnalyzer, orders_of
from quicken_helper.grocery.lists import (
    CorrectionError,
    apply_correction,
    list_version,
)
from quicken_helper.grocery.model import (
    REVIEW_FLAG,
    STATUS_MISMATCH,
    BaselineSource,
    GroceryClass,
    GroceryCorrection,
    GroceryItem,
    GroceryLine,
    GroceryLists,
    LoadedLists,
    OverrideStatus,
    TransactionSummary,
)
from quicken_helper.grocery.normalize import normalize_description
from quicken_helper.grocery.ports import (
    GroceryItemSource,
    GroceryJudge,
    GroceryListStore,
    GroceryRepository,
)
from quicken_helper.grocery.report import GroceryReport, build_report

__all__ = [
    "REASON_LINE_TOTAL_MISSING",
    "REASON_LIST_INVALID",
    "STATUS_COMPLETED",
    "STATUS_DISABLED",
    "AnalysisResult",
    "CorrectionOutcome",
    "GroceryAnalysisService",
    "ListsView",
    "ResultFlag",
]

_LOGGER = logging.getLogger(__name__)

STATUS_COMPLETED = "completed"
STATUS_DISABLED = "disabled"
REASON_LINE_TOTAL_MISSING = "line_total_missing"
REASON_LIST_INVALID = "list_invalid"

_NO_TRANSACTIONS: Mapping[str, object] = MappingProxyType({})


@dataclass(frozen=True, kw_only=True)
class ResultFlag:
    """One run-level flag: a reason, how often it applied, and optional detail."""

    reason: str
    count: int
    detail: str | None = None


@dataclass(frozen=True, kw_only=True)
class AnalysisResult:
    """Outcome of one analysis run.

    Attributes:
        status: ``completed`` or ``disabled``.
        items_analyzed: Items classified in this run (reused rows excluded).
        transactions_analyzed: Transactions stored in this run.
        flagged_count: Lines of this run that carry the review flag.
        mismatch_count: Transactions stored with status ``mismatch``.
        flags: Run-level flags (invalid list file, items without a line total).
    """

    status: str
    items_analyzed: int = 0
    transactions_analyzed: int = 0
    flagged_count: int = 0
    mismatch_count: int = 0
    flags: tuple[ResultFlag, ...] = ()


@dataclass(frozen=True, kw_only=True)
class ListsView:
    """The active lists, their version, and the load error, if any."""

    lists: GroceryLists
    version: str
    error: str | None


@dataclass(frozen=True, kw_only=True)
class CorrectionOutcome:
    """Result of a correction: the list version and whether the list changed."""

    version: str
    applied: bool


def _no_progress(done: int, total: int) -> None:
    """Ignore a progress report (the default progress callback)."""


def _never_cancelled() -> None:
    """Do nothing (the default cancellation check)."""


_Group = list[tuple[GroceryItem, GroceryLine, bool]]


def _transactions_to_store(
    by_transaction: Mapping[str, _Group],
    rows: Sequence[GroceryLine],
    summaries: Sequence[TransactionSummary],
) -> list[_Group]:
    """Return the transactions whose stored state differs from their lines.

    Args:
        by_transaction: Per transaction key, the current items with their
            lines and whether each line was computed in this run.
        rows: Every stored item row, of any list version.
        summaries: Every stored summary row.

    Returns:
        list[_Group]: The groups to store, in the order of ``by_transaction``.
        A group is left out only when every line was reused, the stored row
        keys of its transaction key equal its current line keys, and its
        summary is stored.
    """
    stored_keys: dict[str, set[tuple[str, int]]] = {}
    # Collect the stored row keys of each transaction key.
    for row in rows:
        stored_keys.setdefault(row.transaction_key, set()).add(
            (row.order_key, row.item_sequence)
        )
    # The transaction keys that have a stored summary.
    summarized = {summary.transaction_key for summary in summaries}
    pending: list[_Group] = []
    # Keep each transaction that has a new line, a stored row its current
    # line set no longer holds (an item that left the grocery set), or no
    # stored summary.
    for transaction_key, group in by_transaction.items():
        current = {(line.order_key, line.item_sequence) for _, line, _ in group}
        if (
            any(fresh for _, _, fresh in group)
            or stored_keys.get(transaction_key, set()) != current
            or transaction_key not in summarized
        ):
            pending.append(group)
    return pending


def _unsupported_transactions(
    summaries: Sequence[TransactionSummary],
    by_transaction: Mapping[str, _Group],
    *,
    date_from: date | None,
    date_to: date | None,
) -> list[str]:
    """Return the stored transaction keys that no current item supports.

    Args:
        summaries: Every stored summary row.
        by_transaction: The current analyzable items per transaction key.
        date_from: Inclusive start of the analyzed range, or ``None``.
        date_to: Inclusive end of the analyzed range, or ``None``.

    Returns:
        list[str]: The transaction keys of the summaries whose purchase date
        lies in the analyzed range and whose key has no current line. A
        summary outside the range is kept, because the item source was not
        asked for its items.
    """
    # Keep the in-range summaries without a current line.
    return [
        summary.transaction_key
        for summary in summaries
        if summary.transaction_key not in by_transaction
        and (date_from is None or summary.purchase_date >= date_from)
        and (date_to is None or summary.purchase_date <= date_to)
    ]


class GroceryAnalysisService:
    """Runs the grocery analysis and serves its report and list operations.

    Purpose: the application workflow behind the ``grocery.*`` methods.

    Responsibilities: classification, baseline resolution, bucket arithmetic,
    the transaction check, and storage through the repository port. It does
    not read files, settings, or the network itself.

    Usage: construct with the ports and call ``run``, ``report``, ``lists``,
    ``correct``, or ``overrides_status``. Nothing is read at construction.

    Flow of ``run``: stop when disabled; load the lists; read the items; drop
    returned items and items without a line total; per order, in item
    sequence, reuse the stored line of the current list version or classify
    the item; resolve deposits; build the lines; then, per transaction whose
    stored state differs from its current lines, check the partition and
    store the summary with its complete lines in one call; last, remove the
    stored transactions of the analyzed range that no current item supports.

    Invariants: a line is tagged ``List`` or ``Judgment`` exactly once; a
    repeated run over the same inputs stores identical rows; after a run, the
    stored rows and summaries of the analyzed range describe the current item
    set. A bounded run stores a transaction from its in-range items only.

    Side effects: judgment requests, price lookups, repository writes, list
    file writes on ``correct``, and log records with counts.
    """

    def __init__(
        self,
        *,
        item_source: GroceryItemSource,
        judge: GroceryJudge,
        repository: GroceryRepository,
        list_store: GroceryListStore,
        resolver: BaselineResolver,
        enabled: Callable[[], bool],
        overrides_status: Callable[[], OverrideStatus],
    ) -> None:
        """Store the collaborators.

        Args:
            item_source: Yields the grocery items of a date range.
            judge: Classifies an item that matches no list entry.
            repository: Stores lines, summaries, judgments, and corrections.
            list_store: Loads and saves the working list file.
            resolver: Resolves baseline prices in precedence order.
            enabled: Returns the ``grocery.analysis_enabled`` setting.
            overrides_status: Returns the state of the override table.

        Returns:
            None
        """
        self._item_source = item_source
        self._repository = repository
        self._list_store = list_store
        self._orders = OrderAnalyzer(
            judge=judge, repository=repository, resolver=resolver
        )
        self._enabled = enabled
        self._overrides_status = overrides_status

    def run(
        self,
        *,
        date_from: date | None = None,
        date_to: date | None = None,
        reanalyze: bool = False,
        transactions: Mapping[str, object] = _NO_TRANSACTIONS,
        progress: Callable[[int, int], None] = _no_progress,
        check_cancelled: Callable[[], None] = _never_cancelled,
    ) -> AnalysisResult:
        """Analyze the grocery items of a date range.

        Args:
            date_from: Inclusive start date, passed unchanged to the source.
            date_to: Inclusive end date, passed unchanged to the source.
            reanalyze: ``True`` recomputes every item of the range; ``False``
                reuses a line stored for the current list version.
            transactions: The loaded transactions by key, passed unchanged to
                the item source.
            progress: Receives (transactions stored, transactions to store).
            check_cancelled: Raises to stop the run; called before each
                transaction is stored and once before the stored
                transactions without a current item are removed.

        Returns:
            AnalysisResult: The counts of the run, or status ``disabled``.

        Side effects:
            Judgment requests, price lookups, and repository writes: one
            store call per transaction whose stored state differs from its
            current lines, and at most one delete call for the stored
            transactions of the range that no current item supports. The log
            records the removed count only.
        """
        if not self._enabled():
            _LOGGER.info("Grocery analysis is disabled; nothing was analyzed.")
            return AnalysisResult(status=STATUS_DISABLED)
        loaded = self._list_store.load()
        flags: list[ResultFlag] = []
        if loaded.error is not None:
            _LOGGER.warning("Grocery list file is invalid; the previous copy is used.")
            flags.append(
                ResultFlag(reason=REASON_LIST_INVALID, count=1, detail=loaded.error)
            )
        lists = loaded.lists
        version = list_version(lists)
        items = self._item_source.grocery_items(date_from, date_to, transactions)
        rows = self._repository.item_lines()
        summaries = self._repository.transaction_summaries()
        stored: dict[tuple[str, int], GroceryLine] = {}
        if not reanalyze:
            # Index the reusable rows: only rows of the current list version.
            for row in rows:
                if row.list_version == version:
                    stored[(row.order_key, row.item_sequence)] = row
        orders, missing = orders_of(items)
        if missing:
            flags.append(ResultFlag(reason=REASON_LINE_TOTAL_MISSING, count=missing))
        by_transaction: dict[str, list[tuple[GroceryItem, GroceryLine, bool]]] = {}
        # Analyze order by order, so that a deposit inherits inside its order,
        # and collect the lines under their transaction.
        for order_items in orders:
            for entry in self._orders.analyze_order(
                order_items, lists, version, stored
            ):
                by_transaction.setdefault(entry[0].transaction_key, []).append(entry)
        # A transaction is stored again unless its stored state already
        # equals its current lines (every line reused, the same row keys,
        # and a stored summary).
        pending = _transactions_to_store(by_transaction, rows, summaries)
        analyzed = flagged = mismatches = estimated = 0
        # Check and store each transaction; one call holds summary and lines.
        for done, group in enumerate(pending, start=1):
            check_cancelled()
            lines = [line for _, line, _ in group]
            buckets = check_transaction([line.buckets for line in lines])
            first = group[0][0]
            summary = TransactionSummary(
                transaction_key=first.transaction_key,
                order_key=first.order_key,
                purchase_date=first.purchase_date,
                merchant=first.merchant,
                buckets=buckets,
            )
            self._repository.store_transaction(summary, lines)
            fresh_lines = [line for _, line, fresh in group if fresh]
            analyzed += len(fresh_lines)
            flagged += sum(1 for line in fresh_lines if REVIEW_FLAG in line.flags)
            estimated += sum(
                1
                for line in fresh_lines
                if line.baseline_source is BaselineSource.ESTIMATED
            )
            mismatches += int(buckets.status == STATUS_MISMATCH)
            progress(done, len(pending))
        check_cancelled()
        # Remove the stored transactions of the analyzed range that no
        # current item supports (an unpaired order, or an order paired with
        # another transaction); the report would otherwise still count them.
        stale = _unsupported_transactions(
            summaries, by_transaction, date_from=date_from, date_to=date_to
        )
        if stale:
            self._repository.delete_transactions(stale)
            _LOGGER.info(
                "Grocery analysis removed %d stored transaction(s) without a "
                "current item.",
                len(stale),
            )
        if estimated:
            _LOGGER.warning(
                "Grocery analysis valued %d line(s) at price paid (estimated).",
                estimated,
            )
        _LOGGER.info(
            "Grocery analysis finished: %d item(s), %d transaction(s), "
            "%d flagged, %d mismatch(es).",
            analyzed,
            len(pending),
            flagged,
            mismatches,
        )
        return AnalysisResult(
            status=STATUS_COMPLETED,
            items_analyzed=analyzed,
            transactions_analyzed=len(pending),
            flagged_count=flagged,
            mismatch_count=mismatches,
            flags=tuple(flags),
        )

    def report(
        self, *, date_from: date | None = None, date_to: date | None = None
    ) -> GroceryReport:
        """Return the report of the stored transactions in a date range.

        Args:
            date_from: Inclusive start date, or ``None`` for no lower bound.
            date_to: Inclusive end date, or ``None`` for no upper bound.

        Returns:
            GroceryReport: Totals and rows; the repository read is not
            filtered, the range is applied by ``build_report``.
        """
        return build_report(
            self._repository.transaction_summaries(),
            self._repository.item_lines(),
            date_from=date_from,
            date_to=date_to,
        )

    def lists(self) -> ListsView:
        """Return the active lists with their version and load error."""
        loaded: LoadedLists = self._list_store.load()
        return ListsView(
            lists=loaded.lists, version=list_version(loaded.lists), error=loaded.error
        )

    def correct(
        self,
        *,
        description: str,
        classification: GroceryClass,
        canonical: str | None = None,
    ) -> CorrectionOutcome:
        """Apply a user correction to the lists (FR-16).

        Args:
            description: The item description being corrected.
            classification: The list the user chose.
            canonical: The canonical entry the user named, or ``None``.

        Returns:
            CorrectionOutcome: The list version after the correction and
            whether the lists changed.

        Raises:
            CorrectionError: When the correction cannot be applied, or when
                the working list file is invalid; in the second case nothing
                is saved and no correction row is recorded.

        Side effects:
            Saves the lists and records one correction row.
        """
        loaded = self._list_store.load()
        # While the working file is invalid the loaded lists are the last
        # valid copy; saving a correction would overwrite the user's file
        # with that copy, so the correction is refused until the file is
        # valid again (FR-17).
        if loaded.error is not None:
            raise CorrectionError(
                "the working list file failed validation; a correction is "
                "saved only when the list file is valid"
            )
        lists = loaded.lists
        normalized = normalize_description(
            description, modifiers=lists.modifiers, premium_brands=lists.premium_brands
        )
        corrected = apply_correction(lists, normalized, classification, canonical)
        self._list_store.save(corrected)
        self._repository.add_correction(
            GroceryCorrection(
                normalized_description=normalized,
                classification=classification,
                canonical=canonical,
            )
        )
        _LOGGER.info("Grocery list correction recorded.")
        return CorrectionOutcome(
            version=list_version(corrected), applied=corrected != lists
        )

    def overrides_status(self) -> OverrideStatus:
        """Return the state of the baseline override table."""
        return self._overrides_status()
