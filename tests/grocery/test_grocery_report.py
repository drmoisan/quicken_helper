"""Tests of the pure report builder in ``quicken_helper.grocery.report``.

Every transaction, date, and amount is invented.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from quicken_helper.grocery.model import (
    BaselineSource,
    ClassSource,
    GroceryClass,
    TransactionSummary,
)
from quicken_helper.grocery.report import ReportItem, ReportTotals, build_report
from tests.grocery.grocery_analysis_support import stored_line, stored_summary

_FROM = date(2026, 1, 5)
_TO = date(2026, 1, 20)


def _five_transactions() -> list[TransactionSummary]:
    """Return five transactions around the range, each with distinct amounts."""
    return [
        stored_summary("txn-before", purchase_date=date(2026, 1, 4), necessary="1.01"),
        stored_summary(
            "txn-on-from", purchase_date=_FROM, necessary="2.02", premium="0.20"
        ),
        stored_summary(
            "txn-inside", purchase_date=date(2026, 1, 12), discretionary="4.04"
        ),
        stored_summary(
            "txn-on-to", purchase_date=_TO, necessary="8.08", discretionary="0.80"
        ),
        stored_summary("txn-after", purchase_date=date(2026, 1, 21), premium="16.16"),
    ]


def test_report_includes_only_transactions_in_date_range() -> None:
    """Both boundary dates are kept and the totals cover the kept rows only."""
    # Arrange
    summaries = _five_transactions()

    # Act
    report = build_report(summaries, [], date_from=_FROM, date_to=_TO)

    # Assert
    keys = [row.transaction_key for row in report.transactions]
    assert keys == ["txn-on-from", "txn-inside", "txn-on-to"]
    assert report.totals == ReportTotals(
        subtotal=Decimal("15.14"),
        necessary=Decimal("10.10"),
        premium=Decimal("0.20"),
        discretionary=Decimal("4.84"),
    )


def test_report_without_dates_includes_all_transactions() -> None:
    """With both ends omitted every stored transaction is reported."""
    # Arrange
    summaries = _five_transactions()

    # Act
    report = build_report(list(reversed(summaries)), [])

    # Assert
    assert [row.transaction_key for row in report.transactions] == [
        "txn-before",
        "txn-on-from",
        "txn-inside",
        "txn-on-to",
        "txn-after",
    ]
    assert report.totals.subtotal == Decimal("32.31")
    assert report.totals.premium == Decimal("16.36")


def test_report_with_one_end_is_unbounded_on_the_other() -> None:
    """A single bound filters its side only."""
    # Arrange
    summaries = _five_transactions()

    # Act
    from_only = build_report(summaries, [], date_from=_FROM)
    to_only = build_report(summaries, [], date_to=_TO)

    # Assert
    assert [row.transaction_key for row in from_only.transactions] == [
        "txn-on-from",
        "txn-inside",
        "txn-on-to",
        "txn-after",
    ]
    assert [row.transaction_key for row in to_only.transactions] == [
        "txn-before",
        "txn-on-from",
        "txn-inside",
        "txn-on-to",
    ]


def test_report_of_no_transactions_has_zero_totals() -> None:
    """An empty store gives no rows and zero totals."""
    # Act
    report = build_report([], [])

    # Assert
    assert report.transactions == ()
    assert report.totals == ReportTotals(
        subtotal=Decimal("0"),
        necessary=Decimal("0"),
        premium=Decimal("0"),
        discretionary=Decimal("0"),
    )


def test_report_row_carries_buckets_and_items_in_sequence() -> None:
    """A row carries the bucket fields and its items in item sequence."""
    # Arrange
    summary = stored_summary(
        "txn-0001", necessary="3.00", premium="1.50", discretionary="2.00"
    )
    lines = [
        stored_line("txn-0001", sequence=1, description="candy", discretionary="2.00"),
        stored_line(
            "txn-0001", sequence=0, description="eggs", necessary="3.00", premium="1.50"
        ),
        stored_line("txn-other", sequence=5, description="other", necessary="9.00"),
    ]

    # Act
    report = build_report([summary], lines)

    # Assert
    row = report.transactions[0]
    assert (row.subtotal, row.necessary, row.premium, row.discretionary) == (
        Decimal("6.50"),
        Decimal("3.00"),
        Decimal("1.50"),
        Decimal("2.00"),
    )
    assert (row.merchant, row.purchase_date, row.status) == (
        "Example Market",
        date(2026, 1, 15),
        "ok",
    )
    assert row.items == (
        ReportItem(
            description="eggs",
            classification=GroceryClass.NECESSARY,
            class_source=ClassSource.LIST,
            baseline_source=BaselineSource.ESTIMATED,
            flags=(),
        ),
        ReportItem(
            description="candy",
            classification=GroceryClass.DISCRETIONARY,
            class_source=ClassSource.LIST,
            baseline_source=None,
            flags=(),
        ),
    )


def test_report_keeps_stored_mismatch_status() -> None:
    """A summary stored as a mismatch is reported as a mismatch."""
    # Arrange
    summary = stored_summary("txn-0001", necessary="3.00", status="mismatch")
    lines = [stored_line("txn-0001", necessary="3.00")]

    # Act
    report = build_report([summary], lines)

    # Assert
    assert report.transactions[0].status == "mismatch"


def test_report_detects_rows_that_differ_from_summary() -> None:
    """Item rows whose sums differ from the stored summary give a mismatch."""
    # Arrange
    summary = stored_summary("txn-0001", necessary="3.00")
    lines = [stored_line("txn-0001", necessary="3.01")]

    # Act
    report = build_report([summary], lines)

    # Assert
    assert report.transactions[0].status == "mismatch"
    assert report.totals.subtotal == Decimal("3.00")
