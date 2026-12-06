"""Tests of the report, list, and correction operations of the service.

Run-level tests are in ``test_grocery_analysis.py``. Every value is invented.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.grocery.lists import (
    CorrectionError,
    apply_correction,
    list_version,
)
from quicken_helper.grocery.model import (
    ClassSource,
    GroceryClass,
    GroceryCorrection,
)
from tests.grocery.grocery_analysis_support import OVERRIDES, UNLISTED, harness
from tests.grocery.grocery_fakes import make_item
from tests.grocery.grocery_lists_support import default_lists

_ORDER_2 = "example-retailer:SYN-ORDER-0002"


def test_correct_saves_list_and_records_correction() -> None:
    """A correction saves the corrected list once and records one row."""
    # Arrange
    run = harness()
    expected = apply_correction(
        default_lists(), UNLISTED, GroceryClass.NECESSARY, "lettuce"
    )

    # Act
    outcome = run.service.correct(
        description="Synthetic Widget Snack",
        classification=GroceryClass.NECESSARY,
        canonical="lettuce",
    )

    # Assert
    assert run.store.saved == [expected]
    assert run.repository.correction_rows == [
        GroceryCorrection(
            normalized_description=UNLISTED,
            classification=GroceryClass.NECESSARY,
            canonical="lettuce",
        )
    ]
    assert outcome.applied
    assert outcome.version == list_version(expected)
    assert outcome.version != list_version(default_lists())


def test_correct_is_refused_while_the_list_file_is_invalid() -> None:
    """With an invalid list file a correction is refused and nothing is written."""
    # Arrange
    run = harness(error="schema_version must be 1")

    # Act / Assert
    with pytest.raises(CorrectionError, match="list file") as raised:
        run.service.correct(
            description="Synthetic Widget Snack",
            classification=GroceryClass.NECESSARY,
        )
    assert run.store.saved == []
    assert run.repository.correction_rows == []
    # The message holds neither the item text nor the validation detail.
    assert "Synthetic Widget Snack" not in str(raised.value)
    assert "schema_version" not in str(raised.value)


def test_correction_then_run_tags_list() -> None:
    """After a correction, a new run tags the description ``List``."""
    # Arrange
    run = harness([make_item(UNLISTED)])
    run.service.run()
    before = run.line().class_source

    # Act
    run.service.correct(description=UNLISTED, classification=GroceryClass.NECESSARY)
    result = run.service.run()

    # Assert
    assert before is ClassSource.JUDGMENT
    assert result.items_analyzed == 1
    assert run.line().class_source is ClassSource.LIST
    assert run.line().classification is GroceryClass.NECESSARY
    assert len(run.judge.calls) == 1


def test_lists_and_overrides_status_operations() -> None:
    """``lists`` returns the active lists with version; status passes through."""
    # Arrange
    run = harness(error="synthetic validation error")

    # Act
    view = run.service.lists()
    status = run.service.overrides_status()

    # Assert
    assert view.lists == default_lists()
    assert view.version == list_version(default_lists())
    assert view.error == "synthetic validation error"
    assert status is OVERRIDES


def test_report_operation_applies_date_range() -> None:
    """The report operation passes its range to the report builder."""
    # Arrange
    run = harness(
        [
            make_item("candy", line_total="2.00", purchase_date=date(2026, 1, 4)),
            make_item(
                "eggs",
                line_total="3.00",
                order_key=_ORDER_2,
                transaction_key="txn-0002",
                purchase_date=date(2026, 1, 5),
            ),
        ]
    )
    run.service.run()

    # Act
    ranged = run.service.report(date_from=date(2026, 1, 5), date_to=date(2026, 1, 5))
    everything = run.service.report()

    # Assert
    assert [row.transaction_key for row in ranged.transactions] == ["txn-0002"]
    assert ranged.totals.subtotal == Decimal("3.00")
    assert everything.totals.subtotal == Decimal("5.00")
