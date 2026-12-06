"""Tests of the stored-line reuse rule for judgment lines.

A stored line whose judgment was low confidence (the fallback or an unsure
model answer) is not reused, so a later run asks the judge again. Every value
is invented.
"""

from __future__ import annotations

import dataclasses

from quicken_helper.grocery.model import (
    ClassSource,
    GroceryClass,
    JudgmentResult,
)
from tests.grocery.grocery_analysis_support import UNLISTED, harness
from tests.grocery.grocery_fakes import make_item

_FALLBACK = JudgmentResult(classification=GroceryClass.NECESSARY, low_confidence=True)
_CONFIDENT = JudgmentResult(classification=GroceryClass.DISCRETIONARY)


def test_fallback_line_is_judged_again_by_a_later_run() -> None:
    """A stored fallback line does not stop a later run from asking the judge."""
    # Arrange
    item = make_item(UNLISTED)
    run = harness([item], answers={UNLISTED: _FALLBACK})
    run.service.run()
    first = run.line()
    handle = object()
    run.judge.answers[UNLISTED] = _CONFIDENT
    run.source.items = [dataclasses.replace(item, eligibility=handle)]

    # Act
    second = run.service.run()
    calls_after_second = len(run.judge.calls)
    run.service.run()

    # Assert
    assert first.classification is GroceryClass.NECESSARY
    assert first.class_source is ClassSource.JUDGMENT
    assert first.flags == ("review", "low_confidence")
    assert calls_after_second == 2
    assert run.judge.calls[1][1] is handle
    assert second.items_analyzed == 1
    assert run.line().classification is GroceryClass.DISCRETIONARY
    assert "low_confidence" not in run.line().flags
    assert len(run.judge.calls) == 2


def test_confident_judgment_line_is_reused() -> None:
    """A stored confident judgment line is reused without a judge call."""
    # Arrange
    run = harness([make_item(UNLISTED)], answers={UNLISTED: _CONFIDENT})
    run.service.run()

    # Act
    second = run.service.run()

    # Assert
    assert len(run.judge.calls) == 1
    assert len(run.repository.store_calls) == 1
    assert second.items_analyzed == 0


def test_deposit_after_a_rejudged_item_inherits_the_new_class() -> None:
    """A stored deposit line is computed again when its item is judged again."""
    # Arrange
    run = harness(
        [
            make_item(UNLISTED),
            make_item("bottle deposit", sequence=1, line_total="0.10"),
        ],
        answers={UNLISTED: _FALLBACK},
    )
    run.service.run()
    first_deposit_class = run.line(1).classification
    run.judge.answers[UNLISTED] = _CONFIDENT

    # Act
    second = run.service.run()

    # Assert
    assert first_deposit_class is GroceryClass.NECESSARY
    assert second.items_analyzed == 2
    assert run.line(1).is_deposit
    assert run.line(1).classification is GroceryClass.DISCRETIONARY
