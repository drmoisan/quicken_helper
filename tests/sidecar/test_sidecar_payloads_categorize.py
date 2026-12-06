"""Tests for ``quicken_helper.sidecar.payloads_categorize``.

The readers are checked for each valid and invalid param shape, and the
serializers for the D12 result shapes. Cost values are asserted as exact
strings, so a float conversion or an exponent would fail the test. Every value
is synthetic.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from quicken_helper.categorization.costing import TokenUsage
from quicken_helper.categorization.records import (
    CorrectionRecord,
    CostSummary,
    ItemResult,
    LearnedRule,
    RunRecord,
)
from quicken_helper.categorization.service import RunResult, RunStatus
from quicken_helper.sidecar import payloads_categorize as payloads
from quicken_helper.sidecar.framing import JsonObject, RpcError

STARTED = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
FINISHED = datetime(2026, 1, 2, 3, 5, 5, tzinfo=UTC)
USAGE = TokenUsage(
    input_tokens=100,
    output_tokens=50,
    cache_creation_input_tokens=30,
    cache_read_input_tokens=20,
)
USAGE_FIELDS: JsonObject = {
    "input_tokens": 100,
    "output_tokens": 50,
    "cache_creation_input_tokens": 30,
    "cache_read_input_tokens": 20,
}


def invalid_params_of(
    reader: Callable[[JsonObject], object], params: JsonObject
) -> object:
    """Return the error data of the -32602 that ``reader`` raises for ``params``."""
    with pytest.raises(RpcError) as caught:
        reader(params)
    assert caught.value.code == -32602
    return caught.value.data


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("0.00028"), "0.00028"),
        (Decimal("1E-7"), "0.0000001"),
        (Decimal("1.2E+3"), "1200"),
        (
            Decimal("12345678901234567890.123456789012345678"),
            "12345678901234567890.123456789012345678",
        ),
        (Decimal(0), "0"),
    ],
)
def test_serialize_cost_gives_positional_text(value: Decimal, expected: str) -> None:
    """A cost is serialized as exact positional text without an exponent or float."""
    # Arrange / Act
    text = payloads.serialize_cost(value)

    # Assert
    assert text == expected
    assert isinstance(text, str)


def test_serialize_cost_of_unpriced_run_is_null() -> None:
    """An unpriced cost is serialized as ``None`` (JSON ``null``)."""
    # Arrange / Act
    text = payloads.serialize_cost(None)

    # Assert
    assert text is None


def test_read_run_params_omitted_list_and_values() -> None:
    """``transaction_ids`` is ``None`` when omitted and a tuple when given."""
    # Arrange / Act
    omitted = payloads.read_run_params({})
    listed = payloads.read_run_params({"transaction_ids": ["txn-1", "txn-2"]})
    empty = payloads.read_run_params({"transaction_ids": []})

    # Assert
    assert omitted is None
    assert listed == ("txn-1", "txn-2")
    assert empty == ()


@pytest.mark.parametrize(
    ("params", "param"),
    [
        ({"transaction_ids": "txn-1"}, "transaction_ids"),
        ({"transaction_ids": ["txn-1", 2]}, "transaction_ids"),
        ({"transaction_ids": None}, "transaction_ids"),
        ({"other": 1}, "other"),
    ],
    ids=["non-list", "non-string-member", "null", "unknown-key"],
)
def test_read_run_params_rejects_malformed(params: JsonObject, param: str) -> None:
    """A non-list, a list with a non-string, and an unknown key are -32602."""
    # Arrange / Act
    data = invalid_params_of(payloads.read_run_params, params)

    # Assert
    assert isinstance(data, dict)
    assert data["param"] == param


def test_text_readers_return_their_values() -> None:
    """The three text readers return the values of their keys."""
    # Arrange / Act
    transaction_id = payloads.read_results_list_params({"transaction_id": "txn-1"})
    correction = payloads.read_correction_params(
        {"item_ref": "item-0001", "category": "Example Group: Example Category"}
    )
    rule_id = payloads.read_rule_delete_params({"rule_id": "rule-0001"})

    # Assert
    assert transaction_id == "txn-1"
    assert correction == ("item-0001", "Example Group: Example Category")
    assert rule_id == "rule-0001"


@pytest.mark.parametrize(
    ("reader", "params", "param"),
    [
        (payloads.read_results_list_params, {}, "transaction_id"),
        (payloads.read_results_list_params, {"transaction_id": 5}, "transaction_id"),
        (payloads.read_correction_params, {"item_ref": "item-0001"}, "category"),
        (
            payloads.read_correction_params,
            {"item_ref": 1, "category": "Example"},
            "item_ref",
        ),
        (
            payloads.read_correction_params,
            {"item_ref": "i", "category": "c", "extra": 1},
            "extra",
        ),
        (payloads.read_rule_delete_params, {}, "rule_id"),
        (payloads.read_rule_delete_params, {"rule_id": ["rule-0001"]}, "rule_id"),
        (payloads.read_rules_list_params, {"limit": 1}, "limit"),
    ],
)
def test_text_readers_reject_malformed(
    reader: Callable[[JsonObject], object], params: JsonObject, param: str
) -> None:
    """A missing, mistyped, or unknown key is -32602 naming the key."""
    # Arrange / Act
    data = invalid_params_of(reader, params)

    # Assert
    assert isinstance(data, dict)
    assert data["param"] == param


def test_read_rules_list_params_accepts_no_params() -> None:
    """``categorize.rules.list`` takes an empty params object."""
    # Arrange / Act
    result = payloads.read_rules_list_params({})

    # Assert
    assert result is None


def test_cost_summary_limit_boundaries() -> None:
    """The limit is 1 to 100 with default 20; 0 and 101 are -32602."""
    # Arrange
    rejected: list[object] = []

    # Act
    # Collect the error data of each value outside the range.
    for value in (0, 101):
        rejected.append(
            invalid_params_of(payloads.read_cost_summary_params, {"limit": value})
        )
    lowest = payloads.read_cost_summary_params({"limit": 1})
    highest = payloads.read_cost_summary_params({"limit": 100})
    omitted = payloads.read_cost_summary_params({})

    # Assert
    assert rejected == [
        {"param": "limit", "reason": "out of range"},
        {"param": "limit", "reason": "out of range"},
    ]
    assert (lowest, highest, omitted) == (1, 100, 20)


@pytest.mark.parametrize("value", ["20", 2.5, True, None, -1])
def test_cost_summary_limit_rejects_non_integer_and_negative(value: object) -> None:
    """A non-integer or negative limit is -32602."""
    # Arrange / Act
    data = invalid_params_of(payloads.read_cost_summary_params, {"limit": value})

    # Assert
    assert isinstance(data, dict)
    assert data["param"] == "limit"


def test_serialize_run_result_gives_finished_result() -> None:
    """The finished result holds the counts and the usage with a string cost."""
    # Arrange
    result = RunResult(
        run_id="run-0001",
        status=RunStatus.COMPLETED,
        items_total=7,
        decided={"manual": 1, "rule": 1, "date_rule": 0, "cache": 1, "llm": 2},
        flagged=1,
        excluded={"transfer": 1, "income": 0, "refund_inherited": 1},
        usage=USAGE,
        cost=Decimal("0.001230"),
    )

    # Act
    payload = payloads.serialize_run_result(result)

    # Assert
    assert payload == {
        "run_id": "run-0001",
        "status": "completed",
        "items_total": 7,
        "decided": {"manual": 1, "rule": 1, "date_rule": 0, "cache": 1, "llm": 2},
        "flagged": 1,
        "excluded": {"transfer": 1, "income": 0, "refund_inherited": 1},
        "usage": {**USAGE_FIELDS, "cost": "0.001230"},
    }


def test_serialize_item_result_of_decided_and_excluded_items() -> None:
    """A decided item has a numeric confidence; an excluded item has nulls."""
    # Arrange
    decided = ItemResult(
        item_ref="item-0001",
        definition_version="v1",
        run_id="run-0001",
        transaction_id="txn-1",
        category="Example Group: Example Category",
        source="llm",
        confidence=Decimal("0.5"),
        flag_reason="low_confidence",
        explanation="Synthetic explanation",
    )
    excluded = ItemResult(
        item_ref="item-0002",
        definition_version="v1",
        run_id="run-0001",
        transaction_id="txn-2",
        excluded_reason="transfer",
    )

    # Act
    first = payloads.serialize_item_result(decided, "Synthetic widget")
    second = payloads.serialize_item_result(excluded, "Synthetic gadget")

    # Assert
    assert first == {
        "item_ref": "item-0001",
        "description": "Synthetic widget",
        "category": "Example Group: Example Category",
        "source": "llm",
        "confidence": 0.5,
        "flagged": True,
        "flag_reason": "low_confidence",
        "explanation": "Synthetic explanation",
        "excluded_reason": None,
    }
    assert second == {
        "item_ref": "item-0002",
        "description": "Synthetic gadget",
        "category": None,
        "source": None,
        "confidence": None,
        "flagged": False,
        "flag_reason": None,
        "explanation": "",
        "excluded_reason": "transfer",
    }


def test_serialize_correction_and_rule() -> None:
    """A correction gives its three identifiers; a rule its keys and ISO time."""
    # Arrange
    record = CorrectionRecord("corr-0001", "rule-0001", "item-0001", "Example", STARTED)
    rule = LearnedRule(
        "rule-0001", "synthetic widget", "example retailer", "Example", "c1", STARTED
    )

    # Act
    correction_payload = payloads.serialize_correction(record)
    rule_payload = payloads.serialize_rule(rule)

    # Assert
    assert correction_payload == {
        "correction_id": "corr-0001",
        "rule_id": "rule-0001",
        "category": "Example",
    }
    assert rule_payload == {
        "rule_id": "rule-0001",
        "description_key": "synthetic widget",
        "merchant_key": "example retailer",
        "category": "Example",
        "created_at": "2026-01-02T03:04:05+00:00",
    }


def test_serialize_cost_summary_with_priced_and_unpriced_runs() -> None:
    """Run costs and the total are strings; an unpriced run has a ``null`` cost."""
    # Arrange
    priced = RunRecord(
        "run-0002", STARTED, FINISHED, "completed", "model-a", USAGE, 2, Decimal("1E-7")
    )
    unpriced = RunRecord(
        "run-0001", STARTED, FINISHED, "api_key_missing", "model-b", USAGE, 0, None
    )
    summary = CostSummary((priced, unpriced), USAGE, Decimal("0.0000001"), 1)

    # Act
    payload = payloads.serialize_cost_summary(summary)

    # Assert
    assert payload == {
        "runs": [
            {
                "run_id": "run-0002",
                "started_at": "2026-01-02T03:04:05+00:00",
                "finished_at": "2026-01-02T03:05:05+00:00",
                "status": "completed",
                "model_id": "model-a",
                "usage": USAGE_FIELDS,
                "cost": "0.0000001",
            },
            {
                "run_id": "run-0001",
                "started_at": "2026-01-02T03:04:05+00:00",
                "finished_at": "2026-01-02T03:05:05+00:00",
                "status": "api_key_missing",
                "model_id": "model-b",
                "usage": USAGE_FIELDS,
                "cost": None,
            },
        ],
        "total": {**USAGE_FIELDS, "cost": "0.0000001", "unpriced_run_count": 1},
    }
