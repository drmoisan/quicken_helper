"""Tests for ``quicken_helper.categorization.service``: selection, cache, records."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from categorization_storage_support import VERSION_ONE, VERSION_TWO, tick
from fakes import (
    HOME,
    MERCHANT,
    PURCHASE_DATE,
    TOYS,
    answer_all,
    candidate,
    llm_response,
    refund_candidate,
    txn,
)
from pipeline_support import cached_decision, context_hash, pipeline_item
from service_support import (
    answer_by_description,
    descriptions_per_call,
    make_rig,
    run_inputs,
    widgets,
)

from quicken_helper.categories.model import BIRTHDAY_CATEGORY
from quicken_helper.categorization.costing import TokenUsage
from quicken_helper.categorization.pipeline import DecisionSource
from quicken_helper.categorization.records import ItemResult
from quicken_helper.categorization.response_parser import FlagReason
from quicken_helper.categorization.service import RunStatus
from quicken_helper.categorization.settings import CategorizationSettings

BIRTHDAY_WINDOW = date(2025, 6, 10)


def test_run_without_transaction_ids_selects_only_items_without_stored_result() -> None:
    """An item stored for the active version is skipped; an older version is not."""
    # Arrange
    rig = make_rig(answer_all(category=TOYS))
    items = widgets(3)
    rig.repository.save_item_results(
        [
            ItemResult(
                items[0].candidate.item_ref,
                VERSION_TWO,
                "run-0",
                "txn-0",
                category=HOME,
            ),
            ItemResult(
                items[1].candidate.item_ref,
                VERSION_ONE,
                "run-0",
                "txn-1",
                category=HOME,
            ),
        ]
    )

    # Act
    result = rig.service.run(run_inputs(items, version=VERSION_TWO))

    # Assert
    assert result.items_total == 2
    assert descriptions_per_call(rig.llm) == [["Widget 1", "Widget 2"]]
    stored = rig.repository.item_results(VERSION_TWO)
    assert [(row.category, row.run_id) for row in stored] == [
        (HOME, "run-0"),
        (TOYS, result.run_id),
        (TOYS, result.run_id),
    ]


def test_run_with_transaction_ids_reevaluates_every_item() -> None:
    """Listed transactions are evaluated again; manual, rule, and cache need no call."""
    # Arrange
    rig = make_rig(answer_all(category=TOYS))
    items = [
        pipeline_item(candidate(0, "Manual widget"), transaction_id="txn-a"),
        pipeline_item(candidate(1, "Rule widget"), transaction_id="txn-a"),
        pipeline_item(candidate(2, "Model widget"), transaction_id="txn-b"),
        pipeline_item(candidate(3, "Other widget"), transaction_id="txn-c"),
    ]
    rig.repository.record_correction(
        items[0].candidate.item_ref, "Manual widget", MERCHANT, HOME
    )
    rig.repository.record_correction(
        "synthetic:other:item:0", "Rule widget", MERCHANT, HOME
    )
    first = rig.service.run(run_inputs(items[:3]))

    # Act
    second = rig.service.run(run_inputs(items), transaction_ids=["txn-a", "txn-b"])

    # Assert
    assert [item.source for item in first.resolutions] == [
        DecisionSource.MANUAL,
        DecisionSource.RULE,
        DecisionSource.LLM,
    ]
    assert second.items_total == 3
    assert [item.source for item in second.resolutions] == [
        DecisionSource.MANUAL,
        DecisionSource.RULE,
        DecisionSource.CACHE,
    ]
    assert len(rig.llm.calls) == 1
    assert descriptions_per_call(rig.llm) == [["Model widget"]]
    stored = rig.repository.item_results(VERSION_ONE)
    assert [row.run_id for row in stored] == [second.run_id] * 3


def test_unknown_transaction_ids_select_nothing() -> None:
    """A listed transaction without items gives an empty, completed run."""
    # Arrange
    rig = make_rig()

    # Act
    result = rig.service.run(run_inputs(widgets(2)), transaction_ids=["txn-unknown"])

    # Assert
    assert result.items_total == 0
    assert result.status == RunStatus.COMPLETED
    assert rig.llm.calls == []


def test_valid_result_is_cached_with_the_model_and_the_context_hash() -> None:
    """A validated result is written to the cache under the active version."""
    # Arrange
    rig = make_rig(answer_all(category=TOYS, targeted_child="child-1"))

    # Act
    rig.service.run(run_inputs(widgets(1)))
    cached = rig.repository.get_cached("Widget 0", MERCHANT, VERSION_ONE)

    # Assert
    assert cached is not None
    assert cached.category == TOYS
    assert cached.targeted_child == "child-1"
    assert cached.context_hash == context_hash(PURCHASE_DATE)
    assert cached.model_id == rig.settings.model_id
    assert rig.repository.get_cached("Widget 0", MERCHANT, VERSION_TWO) is None


def test_refusal_and_invalid_response_are_not_cached() -> None:
    """A refused item and an item with an unknown category leave no cache entry."""
    # Arrange
    rig = make_rig(
        llm_response(stop_reason="refusal"),
        answer_all(category="Other"),
        settings=CategorizationSettings(items_per_request=1),
    )

    # Act
    result = rig.service.run(run_inputs(widgets(2)))

    # Assert
    assert [item.flag_reason for item in result.resolutions] == [
        FlagReason.REFUSAL,
        FlagReason.INVALID_RESPONSE,
    ]
    assert [item.category for item in result.resolutions] == [None, None]
    assert rig.repository.get_cached("Widget 0", MERCHANT, VERSION_ONE) is None
    assert rig.repository.get_cached("Widget 1", MERCHANT, VERSION_ONE) is None


def test_run_record_sums_usage_and_cost_over_requests() -> None:
    """The run record holds the summed tokens, the request count, and the exact cost."""
    # Arrange
    usages = [
        TokenUsage(input_tokens=100, output_tokens=10),
        TokenUsage(input_tokens=200, output_tokens=20, cache_read_input_tokens=1000),
        TokenUsage(input_tokens=300, output_tokens=30),
    ]
    rig = make_rig(
        answer_all(usage=usages[0]),
        answer_all(usage=usages[1]),
        answer_all(usage=usages[2]),
        settings=CategorizationSettings(items_per_request=1),
    )
    expected_usage = TokenUsage(
        input_tokens=600,
        output_tokens=60,
        cache_creation_input_tokens=0,
        cache_read_input_tokens=1000,
        ephemeral_5m_input_tokens=0,
        ephemeral_1h_input_tokens=0,
    )
    # Default prices of the default model: input 8, cache read 0.20, output 40.
    expected_cost = Decimal("0.0074")

    # Act
    result = rig.service.run(run_inputs(widgets(3)))
    run = rig.repository.cost_summary(1).runs[0]

    # Assert
    assert result.run_id == "id-1"
    assert result.usage == expected_usage
    assert result.cost == expected_cost
    assert run.run_id == "id-1"
    assert run.usage == expected_usage
    assert run.request_count == 3
    assert isinstance(run.cost, Decimal)
    assert run.cost == expected_cost
    assert run.model_id == rig.settings.model_id
    assert run.status == "completed"
    # The clock is read at the start, once per cache write, and at the finish.
    assert run.started_at == tick(0)
    assert run.finished_at == tick(4)


def test_unpriced_model_records_tokens_without_a_cost() -> None:
    """A model absent from the price table gives cost ``None`` and keeps the tokens."""
    # Arrange
    rig = make_rig(
        answer_all(usage=TokenUsage(input_tokens=7, output_tokens=3)),
        settings=CategorizationSettings(model="synthetic-unpriced-model"),
    )

    # Act
    result = rig.service.run(run_inputs(widgets(1)))
    summary = rig.repository.cost_summary(1)

    # Assert
    assert result.cost is None
    assert result.usage.input_tokens == 7
    assert summary.runs[0].cost is None
    assert summary.runs[0].usage.output_tokens == 3
    assert summary.unpriced_run_count == 1
    assert rig.llm.calls[0].kwargs["model"] == "synthetic-unpriced-model"


def test_finished_result_counts_equal_scenario() -> None:
    """Counts per source, flags, and excluded reasons equal the scenario."""
    # Arrange
    rig = make_rig(
        answer_by_description(
            {
                "Birthday widget": {"targeted_child": "child-1"},
                "Invalid widget": {"category": "Other"},
            }
        )
    )
    items = [
        pipeline_item(candidate(0, "Manual widget"), transaction_id="txn-0"),
        pipeline_item(candidate(1, "Rule widget"), transaction_id="txn-1"),
        pipeline_item(candidate(2, "Cache widget"), transaction_id="txn-2"),
        pipeline_item(candidate(3, "Model widget"), transaction_id="txn-3"),
        pipeline_item(
            candidate(4, "Birthday widget"),
            transaction_id="txn-4",
            purchase_date=BIRTHDAY_WINDOW,
        ),
        pipeline_item(candidate(5, "Invalid widget"), transaction_id="txn-5"),
        pipeline_item(
            refund_candidate(0, 5), transaction=txn("9.00"), transaction_id="txn-6"
        ),
        pipeline_item(
            candidate(6, "Transfer widget"),
            transaction=txn(category="[Savings]"),
            transaction_id="txn-7",
        ),
        pipeline_item(
            candidate(7, "Income widget"),
            transaction=txn(category="Salary"),
            transaction_id="txn-8",
        ),
        pipeline_item(
            refund_candidate(1, 0), transaction=txn("9.00"), transaction_id="txn-9"
        ),
    ]
    rig.repository.record_correction(
        items[0].candidate.item_ref, "Manual widget", MERCHANT, HOME
    )
    rig.repository.record_correction(
        "synthetic:other:item:0", "Rule widget", MERCHANT, HOME
    )
    rig.repository.put_cached(
        "Cache widget",
        MERCHANT,
        VERSION_ONE,
        cached_decision(TOYS, context_hash(PURCHASE_DATE)),
    )

    # Act
    result = rig.service.run(run_inputs(items, income=frozenset({"Salary"})))

    # Assert
    assert result.status == RunStatus.COMPLETED
    assert result.items_total == 10
    assert result.decided == {
        "manual": 1,
        "rule": 1,
        "date_rule": 1,
        "cache": 1,
        "llm": 1,
    }
    assert result.flagged == 2
    assert result.excluded == {"transfer": 1, "income": 1, "refund_inherited": 1}
    assert [item.flag_reason for item in result.resolutions if item.flag_reason] == [
        FlagReason.INVALID_RESPONSE,
        FlagReason.REFUND_UNRESOLVED,
    ]
    assert result.resolutions[4].category == BIRTHDAY_CATEGORY
    assert result.resolutions[9].category == HOME
    assert descriptions_per_call(rig.llm) == [
        ["Model widget", "Birthday widget", "Invalid widget"]
    ]


def test_stored_results_equal_the_run_resolutions() -> None:
    """Every selected item, flagged or excluded, is stored with its result."""
    # Arrange
    rig = make_rig(answer_all(category=TOYS, confidence=0.25))
    items = [
        pipeline_item(candidate(0, "Model widget"), transaction_id="txn-0"),
        pipeline_item(
            candidate(1, "Transfer widget"),
            transaction=txn(category="[Savings]"),
            transaction_id="txn-1",
        ),
    ]

    # Act
    result = rig.service.run(run_inputs(items))
    stored = rig.repository.item_results(VERSION_ONE)

    # Assert
    assert stored == (
        ItemResult(
            item_ref=items[0].candidate.item_ref,
            definition_version=VERSION_ONE,
            run_id=result.run_id,
            transaction_id="txn-0",
            category=TOYS,
            source="llm",
            confidence=Decimal("0.25"),
            flag_reason="low_confidence",
            explanation="Synthetic explanation",
        ),
        ItemResult(
            item_ref=items[1].candidate.item_ref,
            definition_version=VERSION_ONE,
            run_id=result.run_id,
            transaction_id="txn-1",
            excluded_reason="transfer",
        ),
    )
