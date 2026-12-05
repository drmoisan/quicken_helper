"""Tests for ``quicken_helper.categorization.pipeline``."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import date
from decimal import Decimal

import pytest
from categorization_storage_support import make_repository
from fakes import (
    HOME,
    PURCHASE_DATE,
    TOYS,
    FakeCategorizerLlm,
    answer_all,
    candidate,
    refund_candidate,
    txn,
)
from pipeline_support import context_hash, make_context, pipeline_item, resolve

from quicken_helper.categories.model import BIRTHDAY_CATEGORY
from quicken_helper.categorization.llm_client import LlmFailure, LlmFailureStatus
from quicken_helper.categorization.pipeline import (
    DecisionSource,
    PendingItem,
    Resolution,
    resolve_items,
)
from quicken_helper.categorization.response_parser import FlagReason

BIRTHDAY_WINDOW = date(2025, 6, 10)
PRE_CHRISTMAS = date(2025, 12, 10)
OTHER_YEAR = date(2026, 3, 4)
RULE_KEY = ("synthetic widget", "example retailer")
ITEM_REF = candidate().item_ref
ABSENT = "Removed: Category"
SENTINEL_DESCRIPTION = "SENTINEL-DESCRIPTION-0001"
LOGGER_NAME = "quicken_helper.categorization.pipeline"


@pytest.mark.parametrize(
    ("corrections", "rules", "expected_category", "expected_source", "calls"),
    [
        ({ITEM_REF: HOME}, {RULE_KEY: TOYS}, HOME, DecisionSource.MANUAL, 0),
        ({}, {RULE_KEY: HOME}, HOME, DecisionSource.RULE, 0),
        ({}, {}, BIRTHDAY_CATEGORY, DecisionSource.DATE_RULE, 1),
    ],
    ids=["manual-over-all", "rule-over-date-rule-and-llm", "date-rule-over-llm"],
)
def test_each_higher_step_wins_over_every_lower_step(
    corrections: dict[str, str],
    rules: dict[tuple[str, str], str],
    expected_category: str,
    expected_source: DecisionSource,
    calls: int,
) -> None:
    """Manual beats rule, rule beats date rule, and date rule beats the LLM category."""
    # Arrange
    llm = FakeCategorizerLlm(answer_all(category=TOYS, targeted_child="child-1"))
    items = [pipeline_item(candidate(), purchase_date=BIRTHDAY_WINDOW)]
    context = make_context(corrections=corrections, rules=rules)

    # Act
    (result,) = resolve(items, llm, context)

    # Assert
    assert result.category == expected_category
    assert result.source == expected_source
    assert result.flag_reason is None
    assert result.transaction_id == "txn-1"
    assert len(llm.calls) == calls


def test_llm_category_is_used_when_no_date_rule_applies() -> None:
    """Outside every window the LLM category, confidence, and explanation are kept."""
    # Arrange
    llm = FakeCategorizerLlm(answer_all(category=TOYS, targeted_child="child-1"))
    items = [pipeline_item(candidate())]

    # Act
    (result,) = resolve(items, llm, make_context())

    # Assert
    assert result == Resolution(
        ITEM_REF,
        "txn-1",
        TOYS,
        DecisionSource.LLM,
        Decimal("0.9"),
        None,
        "Synthetic explanation",
    )


def test_date_rule_review_keeps_the_llm_category_and_flags_the_item() -> None:
    """A review outcome keeps the LLM category with the flag ``date_rule_review``."""
    # Arrange
    llm = FakeCategorizerLlm(
        answer_all(category=HOME, event_hosting_candidate=True, confidence=0.2)
    )
    items = [pipeline_item(candidate(), purchase_date=PRE_CHRISTMAS)]

    # Act
    (result,) = resolve(items, llm, make_context())

    # Assert
    assert result.category == HOME
    assert result.source == DecisionSource.LLM
    assert result.flag_reason == FlagReason.DATE_RULE_REVIEW


def test_date_rule_category_below_threshold_is_not_flagged_low_confidence() -> None:
    """A date-rule category is not flagged even when the LLM confidence is low."""
    # Arrange
    llm = FakeCategorizerLlm(
        answer_all(category=TOYS, targeted_child="child-1", confidence=0.1)
    )
    items = [pipeline_item(candidate(), purchase_date=BIRTHDAY_WINDOW)]

    # Act
    (result,) = resolve(items, llm, make_context())

    # Assert
    assert result.category == BIRTHDAY_CATEGORY
    assert result.source == DecisionSource.DATE_RULE
    assert result.flag_reason is None


@pytest.mark.parametrize(
    ("confidence", "expected_flag"),
    [(0.84, FlagReason.LOW_CONFIDENCE), (0.85, None), (0.86, None)],
    ids=["below", "equal", "above"],
)
def test_low_confidence_is_flagged_strictly_below_the_threshold(
    confidence: float, expected_flag: FlagReason | None
) -> None:
    """Only a confidence strictly below a non-default threshold is flagged."""
    # Arrange
    llm = FakeCategorizerLlm(answer_all(category=TOYS, confidence=confidence))
    items = [pipeline_item(candidate())]

    # Act
    (result,) = resolve(items, llm, make_context(threshold="0.85"))

    # Assert
    assert result.category == TOYS
    assert result.source == DecisionSource.LLM
    assert result.flag_reason == expected_flag


def test_correction_and_rule_with_absent_category_are_skipped_with_a_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Absent categories are not applied; the item continues to the LLM step."""
    # Arrange
    llm = FakeCategorizerLlm(answer_all(category=TOYS))
    items = [pipeline_item(candidate(description=SENTINEL_DESCRIPTION))]
    rule_key = (SENTINEL_DESCRIPTION.casefold(), RULE_KEY[1])
    context = make_context(
        corrections={items[0].candidate.item_ref: ABSENT}, rules={rule_key: ABSENT}
    )

    # Act
    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        (result,) = resolve(items, llm, context)

    # Assert
    assert result.category == TOYS
    assert result.source == DecisionSource.LLM
    assert len(llm.calls) == 1
    warnings = [record.getMessage() for record in caplog.records]
    assert len(warnings) == 2
    assert "manual correction" in warnings[0]
    assert "learned rule" in warnings[1]
    assert all(SENTINEL_DESCRIPTION not in message for message in warnings)
    assert all(ABSENT not in message for message in warnings)


def test_excluded_items_never_reach_the_model() -> None:
    """Transfer and income items are excluded and absent from every fake call."""
    # Arrange
    llm = FakeCategorizerLlm(answer_all(category=TOYS))
    items = [
        pipeline_item(candidate(0, "Eligible widget")),
        pipeline_item(
            candidate(1, "Transfer widget"),
            transaction=txn(category="[Savings]"),
            transaction_id="txn-2",
        ),
        pipeline_item(
            candidate(2, "Income widget"),
            transaction=txn(category="Salary"),
            transaction_id="txn-3",
        ),
        pipeline_item(
            candidate(3, "Inflow widget"),
            transaction=txn("25.00"),
            transaction_id="txn-4",
        ),
    ]
    context = make_context(income=frozenset({"Salary"}))

    # Act
    results = resolve(items, llm, context)

    # Assert
    assert [result.excluded_reason for result in results] == [
        None,
        "transfer",
        "income",
        "income",
    ]
    assert [result.transaction_id for result in results[1:]] == [
        "txn-2",
        "txn-3",
        "txn-4",
    ]
    assert all(result.category is None for result in results[1:])
    assert all(result.source is None for result in results[1:])
    assert llm.sent_descriptions() == ["Eligible widget"]


def test_all_excluded_items_make_no_resolver_call() -> None:
    """When no item is eligible the resolver is not called."""
    # Arrange
    llm = FakeCategorizerLlm()
    items = [pipeline_item(candidate(), transaction=txn(category="[Savings]"))]

    # Act
    (result,) = resolve(items, llm, make_context())

    # Assert
    assert result.excluded_reason == "transfer"
    assert llm.calls == []


def test_refund_inherits_the_category_of_its_returned_item() -> None:
    """A refund takes the category resolved for its returned item in the same call."""
    # Arrange
    llm = FakeCategorizerLlm(answer_all(category=TOYS))
    refund = pipeline_item(
        refund_candidate(), transaction=txn("25.00"), transaction_id="txn-refund"
    )
    items = [refund, pipeline_item(candidate())]

    # Act
    refund_result, item_result = resolve(items, llm, make_context())

    # Assert
    assert item_result.category == TOYS
    assert refund_result == Resolution(
        refund.candidate.item_ref,
        "txn-refund",
        TOYS,
        DecisionSource.REFUND_INHERITED,
    )
    assert llm.sent_descriptions() == ["Synthetic widget"]


def test_refund_inherits_a_stored_category_of_an_item_outside_the_call() -> None:
    """A refund whose returned item is not selected uses the stored category."""
    # Arrange
    llm = FakeCategorizerLlm()
    items = [pipeline_item(refund_candidate(), transaction=txn("25.00"))]
    context = make_context(stored={ITEM_REF: HOME})

    # Act
    (result,) = resolve(items, llm, context)

    # Assert
    assert result.category == HOME
    assert result.source == DecisionSource.REFUND_INHERITED
    assert llm.calls == []


@pytest.mark.parametrize(
    "stored", [{}, {ITEM_REF: None}], ids=["no-result", "undecided-result"]
)
def test_refund_without_a_returned_category_is_flagged_unresolved(
    stored: dict[str, str | None],
) -> None:
    """A refund whose returned item has no category is flagged, not sent."""
    # Arrange
    llm = FakeCategorizerLlm()
    items = [pipeline_item(refund_candidate(), transaction=txn("25.00"))]

    # Act
    (result,) = resolve(items, llm, make_context(stored=stored))

    # Assert
    assert result.category is None
    assert result.source is None
    assert result.flag_reason == FlagReason.REFUND_UNRESOLVED
    assert llm.calls == []


def test_refund_of_an_undecided_item_in_the_same_call_is_unresolved() -> None:
    """An undecided returned item of the same call overrides a stored category."""
    # Arrange
    llm = FakeCategorizerLlm(LlmFailure(LlmFailureStatus.SERVICE_UNAVAILABLE))
    items = [
        pipeline_item(candidate()),
        pipeline_item(refund_candidate(), transaction=txn("25.00")),
    ]

    # Act
    item_result, refund_result = resolve(
        items, llm, make_context(stored={ITEM_REF: HOME})
    )

    # Assert
    assert item_result.flag_reason == FlagReason.RUN_STOPPED
    assert item_result.category is None
    assert refund_result.flag_reason == FlagReason.REFUND_UNRESOLVED


def test_resolver_flag_reason_leaves_the_item_undecided() -> None:
    """An unknown category flags the item and assigns no default category."""
    # Arrange
    llm = FakeCategorizerLlm(answer_all(category="Other"))
    items = [pipeline_item(candidate())]

    # Act
    (result,) = resolve(items, llm, make_context())

    # Assert
    assert result.category is None
    assert result.source is None
    assert result.confidence is None
    assert result.flag_reason == FlagReason.INVALID_RESPONSE


def test_item_the_resolver_omits_is_flagged_run_stopped() -> None:
    """An item without a resolver outcome is undecided with ``run_stopped``."""
    # Arrange
    repository, _ = make_repository()
    seen: list[Sequence[PendingItem]] = []

    def resolver(pending: Sequence[PendingItem]) -> dict[str, FlagReason]:
        """Record the pending items and answer none of them."""
        seen.append(pending)
        return {}

    items = [pipeline_item(candidate(0)), pipeline_item(candidate(1, "Second widget"))]

    # Act
    results = resolve_items(
        items, make_context(), cache_lookup=repository.get_cached, resolver=resolver
    )

    # Assert
    assert len(seen) == 1
    assert [need.item.description for need in seen[0]] == [
        "Synthetic widget",
        "Second widget",
    ]
    assert [need.context_hash for need in seen[0]] == [context_hash(PURCHASE_DATE)] * 2
    assert [result.flag_reason for result in results] == [FlagReason.RUN_STOPPED] * 2


def test_results_keep_the_input_order() -> None:
    """Results are returned in input order whatever step decided each item."""
    # Arrange
    llm = FakeCategorizerLlm(answer_all(category=TOYS))
    items = [
        pipeline_item(refund_candidate(0, 2), transaction=txn("25.00")),
        pipeline_item(candidate(1, "Model widget")),
        pipeline_item(candidate(2, "Manual widget")),
        pipeline_item(candidate(3), transaction=txn(category="[Savings]")),
    ]
    context = make_context(corrections={items[2].candidate.item_ref: HOME})

    # Act
    results = resolve(items, llm, context)

    # Assert
    assert [result.item_ref for result in results] == [
        entry.candidate.item_ref for entry in items
    ]
    assert [result.source for result in results] == [
        DecisionSource.REFUND_INHERITED,
        DecisionSource.LLM,
        DecisionSource.MANUAL,
        None,
    ]
    assert results[0].category == HOME
