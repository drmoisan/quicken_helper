"""The grocery report built from stored analysis rows (FR-24, FR-27).

``build_report`` is pure: it receives the stored summary rows and item rows,
keeps the transactions whose date lies in the requested inclusive range, and
sums the totals over the kept transactions only. The totals are summed here
from the stored rows, independently of the sums made when the rows were
written, and each transaction is checked again against its stored item rows.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Context, Decimal

from quicken_helper.grocery.buckets import check_transaction
from quicken_helper.grocery.model import (
    STATUS_MISMATCH,
    STATUS_OK,
    BaselineSource,
    ClassSource,
    GroceryClass,
    GroceryLine,
    TransactionSummary,
)

__all__ = [
    "GroceryReport",
    "ReportItem",
    "ReportTotals",
    "ReportTransaction",
    "build_report",
]

_CONTEXT = Context(prec=34, rounding=ROUND_HALF_EVEN)
_ZERO = Decimal("0")


@dataclass(frozen=True, kw_only=True)
class ReportItem:
    """One analyzed item of a report transaction.

    Attributes:
        description: Item text as stored.
        classification: Necessary or discretionary.
        class_source: Source tag of the classification.
        baseline_source: Baseline origin; ``None`` for a discretionary item.
        flags: Review flag and reason codes.
    """

    description: str
    classification: GroceryClass
    class_source: ClassSource
    baseline_source: BaselineSource | None
    flags: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class ReportTransaction:
    """One transaction row of the report.

    Attributes:
        transaction_key: Key of the matched transaction.
        purchase_date: Date of the transaction's order.
        merchant: Merchant name.
        subtotal: Grocery pre-tax subtotal.
        necessary: Necessary amount.
        premium: Premium amount.
        discretionary: Discretionary amount.
        status: ``ok`` or ``mismatch``.
        items: The analyzed items in order key and item sequence.
    """

    transaction_key: str
    purchase_date: date
    merchant: str
    subtotal: Decimal
    necessary: Decimal
    premium: Decimal
    discretionary: Decimal
    status: str
    items: tuple[ReportItem, ...]


@dataclass(frozen=True, kw_only=True)
class ReportTotals:
    """Bucket totals over the transactions of a report."""

    subtotal: Decimal
    necessary: Decimal
    premium: Decimal
    discretionary: Decimal


@dataclass(frozen=True, kw_only=True)
class GroceryReport:
    """The report: totals and transaction rows.

    Attributes:
        totals: Sums over ``transactions`` only.
        transactions: Rows ordered by date and then transaction key.
    """

    totals: ReportTotals
    transactions: tuple[ReportTransaction, ...]


def _in_range(day: date, date_from: date | None, date_to: date | None) -> bool:
    """Return whether ``day`` lies in the inclusive range.

    Args:
        day: The date to test.
        date_from: Inclusive start, or ``None`` for no lower bound.
        date_to: Inclusive end, or ``None`` for no upper bound.

    Returns:
        bool: ``True`` when no given bound excludes the day.
    """
    if date_from is not None and day < date_from:
        return False
    return date_to is None or day <= date_to


def _status(summary: TransactionSummary, lines: Sequence[GroceryLine]) -> str:
    """Return the report status of one transaction.

    Args:
        summary: The stored summary row.
        lines: The stored item rows of the transaction.

    Returns:
        str: ``mismatch`` when the summary was stored as a mismatch, or when
        sums made now from the item rows are inconsistent or differ from the
        stored summary; otherwise ``ok``. A summary without item rows keeps
        its stored status.
    """
    stored = summary.buckets
    if stored.status == STATUS_MISMATCH:
        return STATUS_MISMATCH
    if not lines:
        return STATUS_OK
    recomputed = check_transaction([line.buckets for line in lines])
    return STATUS_OK if recomputed == stored else STATUS_MISMATCH


def build_report(
    summaries: Sequence[TransactionSummary],
    lines: Sequence[GroceryLine],
    *,
    date_from: date | None = None,
    date_to: date | None = None,
) -> GroceryReport:
    """Build the report of the stored transactions in a date range.

    Args:
        summaries: Every stored summary row.
        lines: Every stored item row.
        date_from: Inclusive start date, or ``None`` for no lower bound.
        date_to: Inclusive end date, or ``None`` for no upper bound.

    Returns:
        GroceryReport: The rows of the transactions whose date lies in the
        range, and totals summed over those rows only.
    """
    by_transaction: dict[str, list[GroceryLine]] = {}
    # Group the item rows under their transaction, in order key and sequence.
    for line in sorted(lines, key=lambda row: (row.order_key, row.item_sequence)):
        by_transaction.setdefault(line.transaction_key, []).append(line)
    rows: list[ReportTransaction] = []
    subtotal = necessary = premium = discretionary = _ZERO
    ordered = sorted(
        summaries, key=lambda row: (row.purchase_date, row.transaction_key)
    )
    # Filter first, then sum: a transaction outside the range adds no total.
    for summary in ordered:
        if not _in_range(summary.purchase_date, date_from, date_to):
            continue
        item_lines = by_transaction.get(summary.transaction_key, [])
        buckets = summary.buckets
        rows.append(
            ReportTransaction(
                transaction_key=summary.transaction_key,
                purchase_date=summary.purchase_date,
                merchant=summary.merchant,
                subtotal=buckets.subtotal,
                necessary=buckets.necessary,
                premium=buckets.premium,
                discretionary=buckets.discretionary,
                status=_status(summary, item_lines),
                items=tuple(_report_item(line) for line in item_lines),
            )
        )
        subtotal = _CONTEXT.add(subtotal, buckets.subtotal)
        necessary = _CONTEXT.add(necessary, buckets.necessary)
        premium = _CONTEXT.add(premium, buckets.premium)
        discretionary = _CONTEXT.add(discretionary, buckets.discretionary)
    return GroceryReport(
        totals=ReportTotals(
            subtotal=subtotal,
            necessary=necessary,
            premium=premium,
            discretionary=discretionary,
        ),
        transactions=tuple(rows),
    )


def _report_item(line: GroceryLine) -> ReportItem:
    """Return the report view of one stored item row.

    Args:
        line: The stored item row.

    Returns:
        ReportItem: Description, class, source tag, baseline source, and flags.
    """
    return ReportItem(
        description=line.description,
        classification=line.classification,
        class_source=line.class_source,
        baseline_source=line.baseline_source,
        flags=line.flags,
    )
