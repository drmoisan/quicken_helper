"""Tests of the stored-state reconciliation of ``GroceryAnalysisService.run``.

A run leaves the stored rows and summaries of the analyzed range in the state
of the current item set: an item that left the set loses its row, an order
paired with another transaction moves, and an unpaired order is removed.
Every value is invented.
"""

from __future__ import annotations

import dataclasses
from datetime import date

import pytest

from tests.grocery.grocery_analysis_support import (
    harness,
    stored_line,
    stored_summary,
)
from tests.grocery.grocery_fakes import d, make_item


@pytest.mark.parametrize("reanalyze", [False, True])
def test_item_leaving_the_set_removes_its_row_and_keeps_status_ok(
    reanalyze: bool,
) -> None:
    """An item that left the grocery set has no row; the sum check still holds."""
    # Arrange
    candy = make_item("candy", line_total="2.00")
    eggs = make_item("eggs", sequence=1, line_total="3.00")
    run = harness([candy, eggs])
    run.service.run()
    run.source.items = [eggs]

    # Act
    run.service.run(reanalyze=reanalyze)
    report = run.service.report()

    # Assert
    assert list(run.repository.lines) == [("example-retailer:SYN-ORDER-0001", 1)]
    assert run.repository.summaries["txn-0001"].buckets.subtotal == d("3.00")
    assert run.line(1).buckets.actual == d("3.00")
    assert [row.status for row in report.transactions] == ["ok"]


def test_repaired_order_moves_rows_and_removes_the_old_summary() -> None:
    """An order paired with another transaction is stored once, under the new key."""
    # Arrange
    eggs = make_item("eggs", line_total="3.00")
    run = harness([eggs])
    run.service.run()
    run.source.items = [dataclasses.replace(eggs, transaction_key="txn-0002")]

    # Act
    run.service.run()
    report = run.service.report()

    # Assert
    assert list(run.repository.summaries) == ["txn-0002"]
    # Every stored row carries the new transaction key.
    assert [line.transaction_key for line in run.repository.lines.values()] == [
        "txn-0002"
    ]
    assert run.repository.delete_calls == [("txn-0001",)]
    assert [row.transaction_key for row in report.transactions] == ["txn-0002"]
    assert report.totals.subtotal == d("3.00")


def test_unpaired_order_removes_rows_and_summary() -> None:
    """An order that yields no item any more leaves no row and no summary."""
    # Arrange
    run = harness([make_item("eggs", line_total="3.00")])
    run.service.run()
    run.source.items = []

    # Act
    result = run.service.run()
    report = run.service.report()

    # Assert
    assert run.repository.summaries == {}
    assert run.repository.lines == {}
    assert result.transactions_analyzed == 0
    assert list(report.transactions) == []
    assert (
        report.totals.subtotal,
        report.totals.necessary,
        report.totals.premium,
        report.totals.discretionary,
    ) == (d("0"), d("0"), d("0"), d("0"))


@pytest.mark.parametrize("purchase_date", [date(2026, 1, 4), date(2026, 1, 21)])
def test_bounded_run_keeps_stored_transactions_outside_the_range(
    purchase_date: date,
) -> None:
    """A stored transaction dated outside the analyzed range is not removed."""
    # Arrange
    run = harness()
    line = stored_line("txn-outside", necessary="1.00")
    run.repository.lines[(line.order_key, line.item_sequence)] = line
    run.repository.summaries["txn-outside"] = stored_summary(
        "txn-outside", purchase_date=purchase_date, necessary="1.00"
    )

    # Act
    run.service.run(date_from=date(2026, 1, 5), date_to=date(2026, 1, 20))

    # Assert
    assert list(run.repository.summaries) == ["txn-outside"]
    assert len(run.repository.lines) == 1
    assert run.repository.delete_calls == []


def test_unchanged_item_set_stores_and_deletes_nothing() -> None:
    """A second run over the same items makes no store call and no delete call."""
    # Arrange
    run = harness(
        [make_item("eggs", line_total="3.00"), make_item("candy", sequence=1)]
    )
    run.service.run()

    # Act
    result = run.service.run()

    # Assert
    assert len(run.repository.store_calls) == 1
    assert run.repository.delete_calls == []
    assert (result.items_analyzed, result.transactions_analyzed) == (0, 0)


def test_missing_summary_stores_the_transaction_again() -> None:
    """A transaction whose rows are stored without a summary is stored again."""
    # Arrange
    run = harness([make_item("eggs", line_total="3.00")])
    run.service.run()
    del run.repository.summaries["txn-0001"]

    # Act
    result = run.service.run()

    # Assert
    assert len(run.repository.store_calls) == 2
    assert (result.items_analyzed, result.transactions_analyzed) == (0, 1)
    assert run.repository.summaries["txn-0001"].buckets.subtotal == d("3.00")


def test_removed_count_is_logged_without_data(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The removal is logged at info with the count only."""
    # Arrange
    run = harness([make_item("eggs", line_total="3.00")])
    run.service.run()
    run.source.items = []

    # Act
    with caplog.at_level("INFO", logger="quicken_helper.grocery.analysis"):
        run.service.run()

    # Assert
    messages = [record.getMessage() for record in caplog.records]
    assert any("removed 1 stored transaction(s)" in message for message in messages)
    # No record carries a description, an amount, or a key.
    for text in ("eggs", "3.00", "txn-0001"):
        assert all(text not in message for message in messages)
