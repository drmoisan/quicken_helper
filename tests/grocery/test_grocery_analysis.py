"""Run-level tests of ``GroceryAnalysisService`` over fake ports.

Classification and baseline tests are in
``test_grocery_analysis_classification.py``. Every value is invented.
"""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Sequence
from datetime import date

import pytest

from quicken_helper.grocery import analysis
from quicken_helper.grocery.analysis import AnalysisResult, ResultFlag
from quicken_helper.grocery.lists import list_version
from quicken_helper.grocery.model import (
    ClassSource,
    GroceryClass,
    JudgmentRequest,
    LineBuckets,
    TransactionBuckets,
)
from tests.grocery.grocery_analysis_support import (
    EGGS_PRICE,
    UNLISTED,
    harness,
)
from tests.grocery.grocery_fakes import d, make_item
from tests.grocery.grocery_lists_support import default_lists

_ORDER_2 = "example-retailer:SYN-ORDER-0002"


class _Cancelled(Exception):
    """Synthetic cancellation signal raised by a test's cancellation check."""


def test_analysis_disabled_makes_no_judgment_or_price_lookup() -> None:
    """The disabled setting yields status ``disabled`` and touches no port."""
    # Arrange
    run = harness([make_item("eggs"), make_item(UNLISTED, sequence=1)], enabled=False)

    # Act
    result = run.service.run()

    # Assert
    assert result == AnalysisResult(status="disabled")
    assert result.items_analyzed == 0
    assert run.judge.calls == []
    assert run.prices.queries == []
    assert run.source.requests == []
    assert run.repository.store_calls == []


def test_analysis_excludes_returned_items() -> None:
    """A returned item has no stored line and adds nothing to the subtotal."""
    # Arrange
    run = harness(
        [
            make_item("eggs", line_total="4.00", returned=True),
            make_item("candy", sequence=1, line_total="2.00"),
        ]
    )

    # Act
    result = run.service.run()

    # Assert
    assert list(run.repository.lines) == [("example-retailer:SYN-ORDER-0001", 1)]
    assert run.repository.summaries["txn-0001"].buckets.subtotal == d("2.00")
    assert result.items_analyzed == 1
    assert run.prices.queries == []


def test_analysis_orders_items_by_sequence_before_inheritance() -> None:
    """Items yielded out of order are walked in item sequence."""
    # Arrange: yielded as deposit (3), candy (1), eggs (2).
    run = harness(
        [
            make_item("bottle deposit", sequence=3, line_total="0.10"),
            make_item("candy", sequence=1),
            make_item("eggs", sequence=2),
        ]
    )

    # Act
    run.service.run()

    # Assert
    deposit = run.line(3)
    assert deposit.is_deposit
    assert deposit.classification is GroceryClass.NECESSARY
    assert deposit.flags == ()
    stored_sequences = [line.item_sequence for line in run.repository.store_calls[0][1]]
    assert stored_sequences == [1, 2, 3]


@pytest.mark.parametrize(
    ("date_from", "date_to"),
    [(date(2026, 1, 5), date(2026, 1, 20)), (None, None)],
)
def test_analysis_run_passes_date_range_to_item_source(
    date_from: date | None, date_to: date | None
) -> None:
    """The date range reaches the item source unchanged, in one request."""
    # Arrange
    run = harness([make_item("eggs")])

    # Act
    run.service.run(date_from=date_from, date_to=date_to, reanalyze=True)

    # Assert
    assert len(run.source.requests) == 1
    assert run.source.requests[0][0] == date_from
    assert run.source.requests[0][1] == date_to


def test_analysis_run_passes_loaded_transactions_to_item_source() -> None:
    """The loaded transactions mapping is passed on as the same object."""
    # Arrange
    run = harness([make_item("eggs")])
    loaded: dict[str, object] = {"txn-0001": object()}

    # Act
    run.service.run(transactions=loaded)
    run.service.run()

    # Assert
    assert run.source.requests[0][2] is loaded
    assert dict(run.source.requests[1][2]) == {}


def test_item_without_line_total_is_not_analyzed_and_is_counted() -> None:
    """An item without a line total is counted and takes no further part."""
    # Arrange
    run = harness(
        [
            make_item(UNLISTED, line_total=None),
            make_item("eggs", sequence=1, line_total="3.00", unit_price=None),
        ],
        prices={"eggs": EGGS_PRICE},
    )

    # Act
    result = run.service.run()

    # Assert
    assert list(run.repository.lines) == [("example-retailer:SYN-ORDER-0001", 1)]
    assert run.repository.summaries["txn-0001"].buckets.subtotal == d("3.00")
    assert result.flags == (ResultFlag(reason="line_total_missing", count=1),)
    assert run.judge.calls == []
    assert [query.name for query in run.prices.queries] == ["eggs"]
    assert run.line(1).buckets.necessary == d("3.00")


def test_judge_receives_only_judgment_requests() -> None:
    """Every judge call carries a request built from description and merchant."""
    # Arrange
    run = harness(
        [
            make_item(UNLISTED, merchant="Example Market"),
            make_item("synthetic gadget drink", sequence=1, merchant="Sample Grocer"),
        ]
    )

    # Act
    run.service.run()

    # Assert
    requests = [call[0] for call in run.judge.calls]
    assert requests == [
        JudgmentRequest(description=UNLISTED, merchant="Example Market"),
        JudgmentRequest(description="synthetic gadget drink", merchant="Sample Grocer"),
    ]
    assert all(isinstance(request, JudgmentRequest) for request in requests)


def test_judge_receives_item_eligibility_handle() -> None:
    """The judge receives the eligibility handle of the item, or ``None``."""
    # Arrange
    handle = object()
    run = harness(
        [
            make_item(UNLISTED, eligibility=handle),
            make_item("synthetic gadget drink", sequence=1, eligibility=None),
        ]
    )

    # Act
    run.service.run()

    # Assert
    assert run.judge.calls[0][1] is handle
    assert run.judge.calls[1][1] is None


def test_analysis_stores_items_and_summary_of_a_transaction_in_one_repository_call() -> (
    None
):
    """Both item rows and the summary row of a transaction go in one call."""
    # Arrange
    run = harness(
        [make_item("eggs", line_total="3.00"), make_item("candy", sequence=1)]
    )

    # Act
    result = run.service.run()

    # Assert
    assert len(run.repository.store_calls) == 1
    summary, lines = run.repository.store_calls[0]
    assert summary.transaction_key == "txn-0001"
    assert summary.order_key == "example-retailer:SYN-ORDER-0001"
    assert summary.buckets == TransactionBuckets(
        subtotal=d("4.00"),
        necessary=d("3.00"),
        premium=d("0"),
        discretionary=d("1.00"),
        status="ok",
    )
    assert [line.description for line in lines] == ["eggs", "candy"]
    assert result.transactions_analyzed == 1
    assert result.items_analyzed == 2


def test_incremental_skips_items_stored_for_current_version() -> None:
    """A line of the current list version is reused; an older one is redone."""
    # Arrange
    run = harness([make_item("eggs")], prices={"eggs": EGGS_PRICE})
    first = run.service.run()

    # Act
    second = run.service.run()
    key = ("example-retailer:SYN-ORDER-0001", 0)
    run.repository.lines[key] = dataclasses.replace(
        run.repository.lines[key], list_version="synthetic-older-version"
    )
    third = run.service.run()

    # Assert
    assert first.items_analyzed == 1
    assert (second.items_analyzed, second.transactions_analyzed) == (0, 0)
    assert third.items_analyzed == 1
    assert len(run.repository.store_calls) == 2
    assert len(run.prices.queries) == 2
    assert run.line().list_version == list_version(default_lists())


def test_incremental_run_stores_a_new_item_with_the_reused_lines() -> None:
    """A new item is analyzed and stored together with the reused line."""
    # Arrange
    eggs = make_item("eggs", line_total="3.00")
    run = harness([eggs], prices={"eggs": EGGS_PRICE})
    run.service.run()
    run.source.items = [
        eggs,
        make_item("bottle deposit", sequence=1, line_total="0.10"),
    ]

    # Act
    result = run.service.run()

    # Assert
    assert result.items_analyzed == 1
    assert len(run.prices.queries) == 1
    assert [len(call[1]) for call in run.repository.store_calls] == [1, 2]
    assert run.line(1).classification is GroceryClass.NECESSARY
    assert run.repository.summaries["txn-0001"].buckets.subtotal == d("3.10")


def test_reanalyze_recomputes_stored_items() -> None:
    """With ``reanalyze`` the stored item is computed and stored again."""
    # Arrange
    run = harness([make_item("eggs")], prices={"eggs": EGGS_PRICE})
    run.service.run()

    # Act
    result = run.service.run(reanalyze=True)

    # Assert
    assert result.items_analyzed == 1
    assert len(run.repository.store_calls) == 2
    assert len(run.prices.queries) == 2


def test_repeated_run_upserts_identical_rows() -> None:
    """Two full runs over the same inputs leave the same stored rows."""
    # Arrange
    run = harness(
        [
            make_item("eggs", line_total="4.50"),
            make_item(UNLISTED, sequence=1),
            make_item("bottle deposit", sequence=2, line_total="0.10"),
        ],
        prices={"eggs": EGGS_PRICE},
    )
    run.service.run(reanalyze=True)
    lines = dict(run.repository.lines)
    summaries = dict(run.repository.summaries)

    # Act
    run.service.run(reanalyze=True)

    # Assert
    assert run.repository.lines == lines
    assert run.repository.summaries == summaries
    assert len(run.judge.calls) == 1


def test_forced_mismatch_counts_and_reports(monkeypatch: pytest.MonkeyPatch) -> None:
    """A transaction check that fails is counted, stored, and reported."""
    # Arrange
    real_check = analysis.check_transaction

    def failing_check(lines: Sequence[LineBuckets]) -> TransactionBuckets:
        """Return the real sums with the status forced to ``mismatch``."""
        return dataclasses.replace(real_check(lines), status="mismatch")

    monkeypatch.setattr(analysis, "check_transaction", failing_check)
    run = harness([make_item("candy", line_total="2.00")])

    # Act
    result = run.service.run()
    report = run.service.report()

    # Assert
    assert result.mismatch_count == 1
    assert run.repository.summaries["txn-0001"].buckets.status == "mismatch"
    assert [row.status for row in report.transactions] == ["mismatch"]
    assert report.transactions[0].items[0].description == "candy"


def test_cancellation_stops_the_run() -> None:
    """A cancellation raised between transactions stops further storage."""
    # Arrange
    run = harness(
        [
            make_item("candy"),
            make_item("eggs", order_key=_ORDER_2, transaction_key="txn-0002"),
        ]
    )
    checks: list[int] = []

    def check_cancelled() -> None:
        """Raise on the second check."""
        checks.append(1)
        if len(checks) == 2:
            raise _Cancelled

    # Act / Assert
    with pytest.raises(_Cancelled):
        run.service.run(check_cancelled=check_cancelled)
    assert len(run.repository.store_calls) == 1


def test_progress_reports_each_stored_transaction() -> None:
    """Progress receives the stored count and the total after each store."""
    # Arrange
    run = harness(
        [
            make_item("candy"),
            make_item("eggs", order_key=_ORDER_2, transaction_key="txn-0002"),
        ]
    )
    reports: list[tuple[int, int]] = []

    # Act
    result = run.service.run(progress=lambda done, total: reports.append((done, total)))

    # Assert
    assert reports == [(1, 2), (2, 2)]
    assert result.transactions_analyzed == 2


def test_invalid_list_reported_in_result_flags() -> None:
    """A list file rejected by the store appears in the result flags."""
    # Arrange
    run = harness([make_item("eggs")], error="schema_version must be 1")

    # Act
    result = run.service.run()

    # Assert
    assert result.status == "completed"
    assert result.flags == (
        ResultFlag(reason="list_invalid", count=1, detail="schema_version must be 1"),
    )
    assert run.line().class_source is ClassSource.LIST


def test_run_logs_counts_at_info_and_estimated_fallback_at_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Counts are logged at info, the estimated fallback at warning, no data."""
    # Arrange
    run = harness(
        [
            make_item("eggs", line_total="4.56"),
            make_item(UNLISTED, sequence=1, line_total="7.89"),
        ],
        error="synthetic/path/grocery-lists.json is invalid",
    )

    # Act
    with caplog.at_level(logging.DEBUG, logger="quicken_helper.grocery.analysis"):
        run.service.run()

    # Assert
    levels = [record.levelno for record in caplog.records]
    assert levels == [logging.WARNING, logging.WARNING, logging.INFO]
    messages = [record.getMessage() for record in caplog.records]
    assert "1 line(s) at price paid (estimated)" in messages[1]
    assert "2 item(s), 1 transaction(s), 0 flagged, 0 mismatch(es)" in messages[2]
    # No record carries a description, an amount, or a path.
    for text in ("eggs", UNLISTED, "4.56", "7.89", "synthetic/path", "Example Market"):
        assert all(text not in message for message in messages)
