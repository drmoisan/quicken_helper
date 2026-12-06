"""Classification and baseline tests of ``GroceryAnalysisService``.

Run-level tests are in ``test_grocery_analysis.py``. Every value is invented.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from quicken_helper.grocery.lists import list_version
from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineSource,
    ClassSource,
    GroceryClass,
    JudgmentResult,
    LineBuckets,
)
from tests.grocery.grocery_analysis_support import EGGS_PRICE, UNLISTED, harness
from tests.grocery.grocery_fakes import d, make_item
from tests.grocery.grocery_lists_support import default_lists

_VERSION = list_version(default_lists())
_NECESSARY = JudgmentResult(classification=GroceryClass.NECESSARY)
_TOMATO_PRICE = BaselinePrice(
    source=BaselineSource.BLS,
    unit_price=Decimal("2.00"),
    unit="lb",
    period="2026-01",
)


def test_deposit_detection_precedes_list_match() -> None:
    """A deposit text that also holds a list alias is classified as a deposit."""
    # Arrange: "soda" is a discretionary alias; the deposit pattern wins.
    run = harness(
        [
            make_item("eggs"),
            make_item("soda bottle deposit", sequence=1, line_total="0.10"),
        ]
    )

    # Act
    run.service.run()

    # Assert
    line = run.line(1)
    assert line.is_deposit
    assert line.canonical is None
    assert line.classification is GroceryClass.NECESSARY
    assert run.judge.calls == []


def test_list_match_precedes_judgment() -> None:
    """A listed item is tagged ``List`` and causes no judge call."""
    # Arrange
    run = harness([make_item("Organic Eggs")])

    # Act
    run.service.run()

    # Assert
    line = run.line()
    assert run.judge.calls == []
    assert line.class_source is ClassSource.LIST
    assert line.classification is GroceryClass.NECESSARY
    assert line.canonical == "eggs"
    assert line.normalized_description == "eggs"


def test_unlisted_item_is_judged_and_tagged_judgment() -> None:
    """An unlisted item is judged once and tagged ``Judgment``."""
    # Arrange
    run = harness([make_item(UNLISTED, line_total="2.50")])

    # Act
    result = run.service.run()

    # Assert
    line = run.line()
    assert len(run.judge.calls) == 1
    assert line.class_source is ClassSource.JUDGMENT
    assert line.classification is GroceryClass.DISCRETIONARY
    assert line.baseline_source is None
    assert line.buckets == LineBuckets(
        actual=d("2.50"), necessary=d("0"), premium=d("0"), discretionary=d("2.50")
    )
    assert result.flagged_count == 0


def test_judgment_cache_hit_makes_no_judge_call() -> None:
    """A cached judgment of the same key is used without a judge call."""
    # Arrange
    run = harness([make_item(UNLISTED)])
    run.repository.put_judgment(UNLISTED, "Example Market", _VERSION, _NECESSARY)

    # Act
    run.service.run()

    # Assert
    assert run.judge.calls == []
    assert run.line().classification is GroceryClass.NECESSARY
    assert run.line().class_source is ClassSource.JUDGMENT


def test_fresh_judgment_is_cached_for_the_next_run() -> None:
    """A confident judgment is cached under description, merchant, version."""
    # Arrange
    run = harness([make_item(UNLISTED)])

    # Act
    run.service.run()
    run.service.run(reanalyze=True)

    # Assert
    assert len(run.judge.calls) == 1
    assert list(run.repository.judgments) == [(UNLISTED, "Example Market", _VERSION)]


@pytest.mark.parametrize(
    ("merchant", "version"),
    [("Sample Grocer", _VERSION), ("Example Market", "synthetic-other-version")],
    ids=["merchant", "list_version"],
)
def test_judgment_cache_misses_on_merchant_or_list_version_change(
    merchant: str, version: str
) -> None:
    """A cached key that differs in one part is a miss; the judge is called."""
    # Arrange
    run = harness([make_item(UNLISTED, merchant="Example Market")])
    run.repository.put_judgment(UNLISTED, merchant, version, _NECESSARY)

    # Act
    run.service.run()

    # Assert
    assert len(run.judge.calls) == 1
    assert run.line().classification is GroceryClass.DISCRETIONARY


def test_judgment_generic_name_maps_to_list_entry() -> None:
    """A generic name that maps to a list entry yields that entry's class."""
    # Arrange: the judgment says discretionary but names a necessary entry.
    description = "synthetic morning oval carton"
    answer = JudgmentResult(
        classification=GroceryClass.DISCRETIONARY, generic_name="Eggs"
    )
    run = harness(
        [make_item(description, line_total="4.50")],
        answers={description: answer},
        prices={"eggs": EGGS_PRICE},
    )

    # Act
    run.service.run()

    # Assert
    line = run.line()
    assert line.classification is GroceryClass.NECESSARY
    assert line.class_source is ClassSource.JUDGMENT
    assert line.canonical == "eggs"
    assert line.baseline_source is BaselineSource.BLS


def test_judgment_generic_name_without_entry_keeps_judged_class() -> None:
    """A generic name that maps to no entry leaves the judged class."""
    # Arrange
    answer = JudgmentResult(
        classification=GroceryClass.NECESSARY, generic_name="synthetic unknown"
    )
    run = harness([make_item(UNLISTED)], answers={UNLISTED: answer})

    # Act
    run.service.run()

    # Assert
    line = run.line()
    assert line.classification is GroceryClass.NECESSARY
    assert line.canonical is None
    assert line.baseline_source is BaselineSource.ESTIMATED
    assert [query.name for query in run.prices.queries] == [UNLISTED]


def test_low_confidence_judgment_sets_review_flag() -> None:
    """A low-confidence judgment flags its line and is not cached."""
    # Arrange
    answer = JudgmentResult(classification=GroceryClass.NECESSARY, low_confidence=True)
    run = harness([make_item(UNLISTED)], answers={UNLISTED: answer})

    # Act
    result = run.service.run()

    # Assert
    assert run.line().flags == ("review", "low_confidence")
    assert result.flagged_count == 1
    assert run.repository.judgments == {}


def test_necessary_item_with_price_is_split_at_baseline() -> None:
    """A priced necessary item is split into necessary and premium."""
    # Arrange
    run = harness(
        [make_item("eggs", line_total="4.50", quantity="1")],
        prices={"eggs": EGGS_PRICE},
    )

    # Act
    run.service.run()

    # Assert
    line = run.line()
    assert line.buckets == LineBuckets(
        actual=d("4.50"), necessary=d("3.00"), premium=d("1.50"), discretionary=d("0")
    )
    assert (line.baseline_source, line.baseline_unit_price) == (
        BaselineSource.BLS,
        d("3.00"),
    )
    assert (line.baseline_unit, line.baseline_period) == ("dozen", "2026-01")
    assert line.pack_size == d("1")
    assert line.flags == ()
    assert line.list_version == _VERSION


def test_price_without_unit_is_estimated_without_flag() -> None:
    """A price that names no unit cannot be applied; the line is estimated."""
    # Arrange
    unitless = BaselinePrice(source=BaselineSource.OVERRIDE, unit_price=d("1.00"))
    run = harness([make_item("eggs", line_total="4.50")], prices={"eggs": unitless})

    # Act
    run.service.run()

    # Assert
    line = run.line()
    assert line.baseline_source is BaselineSource.ESTIMATED
    assert line.baseline_unit_price is None
    assert line.buckets.necessary == d("4.50")
    assert line.flags == ()


@pytest.mark.parametrize(
    ("description", "quantity", "reason"),
    [
        ("grape tomatoes", "1", "size_unparsed"),
        ("grape tomatoes 64 fl oz", "1", "unit_mismatch"),
        ("grape tomatoes", "1.5", "weight_unit_unknown"),
    ],
)
def test_unit_fallback_line_is_estimated_flagged_with_reason(
    description: str, quantity: str, reason: str
) -> None:
    """A price that cannot be applied gives an estimated, flagged line."""
    # Arrange: the price source has a BLS price, so the fallback decides.
    run = harness(
        [make_item(description, line_total="5.25", quantity=quantity)],
        prices={"tomatoes, field grown": _TOMATO_PRICE},
    )

    # Act
    result = run.service.run()

    # Assert
    line = run.line()
    assert [query.name for query in run.prices.queries] == ["tomatoes, field grown"]
    assert line.baseline_source is BaselineSource.ESTIMATED
    assert line.buckets.premium == Decimal("0")
    assert line.buckets.necessary == d("5.25")
    assert "review" in line.flags
    assert reason in line.flags
    assert result.flagged_count == 1


def test_inherited_necessary_deposit_is_valued_at_price_paid() -> None:
    """A deposit after a necessary item is necessary with zero premium."""
    # Arrange
    run = harness(
        [
            make_item("eggs", line_total="4.50"),
            make_item("bottle deposit", sequence=1, line_total="0.10"),
        ],
        prices={"eggs": EGGS_PRICE},
    )

    # Act
    run.service.run()

    # Assert
    deposit = run.line(1)
    assert deposit.buckets == LineBuckets(
        actual=d("0.10"), necessary=d("0.10"), premium=d("0"), discretionary=d("0")
    )
    assert deposit.class_source is ClassSource.LIST
    assert deposit.baseline_source is BaselineSource.ESTIMATED
    assert deposit.flags == ()
    assert len(run.prices.queries) == 1


def test_inherited_discretionary_deposit_has_no_baseline() -> None:
    """A deposit after a judged discretionary item inherits class and tag."""
    # Arrange
    low = JudgmentResult(classification=GroceryClass.DISCRETIONARY, low_confidence=True)
    run = harness(
        [
            make_item(UNLISTED),
            make_item("CRV", sequence=1, line_total="0.05"),
        ],
        answers={UNLISTED: low},
    )

    # Act
    result = run.service.run()

    # Assert
    deposit = run.line(1)
    assert deposit.classification is GroceryClass.DISCRETIONARY
    assert deposit.class_source is ClassSource.JUDGMENT
    assert deposit.baseline_source is None
    assert deposit.buckets.discretionary == d("0.05")
    assert deposit.flags == ()
    assert result.flagged_count == 1


def test_orphan_deposit_is_flagged_necessary_at_price_paid() -> None:
    """A deposit with no preceding item is necessary, flagged for review."""
    # Arrange
    run = harness([make_item("container deposit", line_total="0.10")])

    # Act
    result = run.service.run()

    # Assert
    line = run.line()
    assert line.classification is GroceryClass.NECESSARY
    assert line.class_source is ClassSource.LIST
    assert line.buckets.necessary == d("0.10")
    assert line.flags == ("review", "orphan_deposit")
    assert result.flagged_count == 1
    assert run.judge.calls == []
