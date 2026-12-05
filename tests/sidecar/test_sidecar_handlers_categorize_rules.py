"""Tests for ``quicken_helper.sidecar.handlers_categorize``: corrections, rules, costs.

Every test drives the handlers over the seeded scenario of
``categorize_harness.make_rig``: in-memory storage, a scripted model client,
and the in-memory credential store. No test opens a file, a network
connection, or a child process, and every value is synthetic. The run,
result, and error tests are in ``test_sidecar_handlers_categorize.py``.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from decimal import Decimal

import pytest
from categorize_handler_support import (
    DECIMAL_TEXT,
    RigFactory,
    items_by_ref,
    rig_factory,
    rpc_error,
)
from categorize_harness import (
    GADGET,
    REFUND_REF,
    SECOND_WIDGET_REF,
    TRANSFER_REF,
    WIDGET,
    WIDGET_REF,
    answers,
)

from quicken_helper.categorization.settings import CategorizationSettings
from quicken_helper.sidecar import handlers_categorize


@pytest.fixture
def rigs() -> Iterator[RigFactory]:
    """Yield ``make_rig`` and dispose the database of every rig it built."""
    yield from rig_factory()


def test_correction_creates_rule_that_later_run_applies(
    rigs: RigFactory, caplog: pytest.LogCaptureFixture
) -> None:
    """A correction decides its item as ``manual`` and similar items by ``rule``."""
    # Arrange
    model_category, corrected = rigs().categories[:2]
    rig = rigs(answers(model_category))
    caplog.set_level(logging.INFO, logger=handlers_categorize.__name__)

    # Act
    record = rig.call(
        "categorize.correction.record", {"item_ref": WIDGET_REF, "category": corrected}
    )
    rules = rig.call("categorize.rules.list")["rules"]
    finished = rig.run()

    # Assert
    assert set(record) == {"correction_id", "rule_id", "category"}
    assert record["category"] == corrected
    assert len(rules) == 1
    assert set(rules[0]) == {
        "rule_id",
        "description_key",
        "merchant_key",
        "category",
        "created_at",
    }
    assert rules[0]["rule_id"] == record["rule_id"]
    assert rules[0]["category"] == corrected
    assert finished["result"]["decided"] == {
        "manual": 1,
        "rule": 1,
        "date_rule": 0,
        "cache": 0,
        "llm": 1,
    }
    assert rig.llm.sent_descriptions() == [GADGET]
    assert items_by_ref(rig, rig.key_a)[WIDGET_REF]["category"] == corrected
    assert items_by_ref(rig, rig.key_second)[SECOND_WIDGET_REF]["source"] == "rule"
    assert items_by_ref(rig, rig.key_refund)[REFUND_REF]["category"] == corrected
    # The log names identifiers only: no description and no category.
    assert record["correction_id"] in caplog.text
    assert WIDGET not in caplog.text
    assert corrected not in caplog.text


def test_second_correction_replaces_the_rule_of_the_same_keys(rigs: RigFactory) -> None:
    """A new correction for the same description and merchant replaces the rule."""
    # Arrange
    rig = rigs()
    first, second = rig.categories[:2]
    rig.call(
        "categorize.correction.record", {"item_ref": WIDGET_REF, "category": first}
    )

    # Act
    record = rig.call(
        "categorize.correction.record",
        {"item_ref": SECOND_WIDGET_REF, "category": second},
    )
    rules = rig.call("categorize.rules.list")["rules"]

    # Assert
    assert len(rules) == 1
    assert rules[0]["rule_id"] == record["rule_id"]
    assert rules[0]["category"] == second


def test_rules_delete_removes_the_rule_and_keeps_the_correction(
    rigs: RigFactory,
) -> None:
    """After a rule is deleted, only the corrected item is decided without the model."""
    # Arrange
    model_category, corrected = rigs().categories[:2]
    rig = rigs(answers(model_category))
    record = rig.call(
        "categorize.correction.record", {"item_ref": WIDGET_REF, "category": corrected}
    )

    # Act
    deleted = rig.call("categorize.rules.delete", {"rule_id": record["rule_id"]})
    rules = rig.call("categorize.rules.list")
    finished = rig.run()
    again = rpc_error(rig, "categorize.rules.delete", {"rule_id": record["rule_id"]})

    # Assert
    assert deleted == {"deleted": True}
    assert rules == {"rules": []}
    assert finished["result"]["decided"]["manual"] == 1
    assert finished["result"]["decided"]["rule"] == 0
    assert finished["result"]["decided"]["llm"] == 2
    assert rig.llm.sent_descriptions() == [GADGET, WIDGET]
    assert again.code == -32602
    assert again.data == {"param": "rule_id", "reason": "unknown_rule"}


@pytest.mark.parametrize(
    ("item_ref", "known_category", "expected"),
    [
        ("example-retailer:SYN-ORDER-9999:item:0", True, ("item_ref", "unknown_item")),
        (WIDGET_REF, False, ("category", "unknown_category")),
        (TRANSFER_REF, True, ("item_ref", "excluded_item")),
        (REFUND_REF, True, ("item_ref", "excluded_item")),
    ],
    ids=["unknown-item", "unknown-category", "transfer-item", "refund-item"],
)
def test_correction_rejections_are_invalid_params(
    rigs: RigFactory, item_ref: str, known_category: bool, expected: tuple[str, str]
) -> None:
    """An unknown item or category and an excluded item are -32602; no rule is stored."""
    # Arrange
    rig = rigs()
    category = rig.categories[0] if known_category else "Synthetic: Not Defined"

    # Act
    error = rpc_error(
        rig,
        "categorize.correction.record",
        {"item_ref": item_ref, "category": category},
    )

    # Assert
    assert error.code == -32602
    assert error.data == {"param": expected[0], "reason": expected[1]}
    assert rig.call("categorize.rules.list") == {"rules": []}


def test_cost_summary_lists_runs_newest_first_with_total(rigs: RigFactory) -> None:
    """The summary lists the newest runs up to the limit and totals every run."""
    # Arrange
    category = rigs().categories[0]
    rig = rigs(answers(category))
    first = rig.run()["result"]
    second = rig.run({"transaction_ids": [rig.key_a]})["result"]

    # Act
    summary = rig.call("categorize.cost.summary")
    limited = rig.call("categorize.cost.summary", {"limit": 1})

    # Assert
    # Compare the run identifiers in listed order.
    assert [run["run_id"] for run in summary["runs"]] == [
        second["run_id"],
        first["run_id"],
    ]
    assert set(summary["runs"][0]) == {
        "run_id",
        "started_at",
        "finished_at",
        "status",
        "model_id",
        "usage",
        "cost",
    }
    assert summary["runs"][1]["usage"] == {
        "input_tokens": 10,
        "output_tokens": 5,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
    }
    # The stored cost has a fixed scale, so the values are compared exactly.
    assert DECIMAL_TEXT.match(summary["runs"][1]["cost"])
    assert Decimal(summary["runs"][1]["cost"]) == Decimal(first["usage"]["cost"])
    assert summary["runs"][1]["started_at"].endswith("+00:00")
    total = summary["total"]
    assert total["input_tokens"] == 10
    assert total["output_tokens"] == 5
    assert total["unpriced_run_count"] == 0
    assert Decimal(total["cost"]) == Decimal("0.00028")
    assert DECIMAL_TEXT.match(total["cost"])
    assert len(limited["runs"]) == 1
    assert limited["runs"][0]["run_id"] == second["run_id"]
    assert limited["total"] == total


def test_cost_summary_counts_unpriced_runs(rigs: RigFactory) -> None:
    """A run of a model without a price has a ``null`` cost and is counted."""
    # Arrange
    category = rigs().categories[0]
    settings = CategorizationSettings(model="synthetic-unpriced-model")
    rig = rigs(answers(category), settings=settings)
    finished = rig.run()["result"]

    # Act
    summary = rig.call("categorize.cost.summary")

    # Assert
    assert finished["usage"]["cost"] is None
    assert summary["runs"][0]["cost"] is None
    assert summary["runs"][0]["model_id"] == "synthetic-unpriced-model"
    assert summary["total"]["unpriced_run_count"] == 1
    assert summary["total"]["input_tokens"] == 10
