"""Tests for ``quicken_helper.sidecar.handlers_categorize``.

Every test drives the handlers over the seeded scenario of
``categorize_harness.make_rig``: in-memory storage, a scripted model client,
and the in-memory credential store. No test opens a file, a network
connection, or a child process, and every value is synthetic.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Iterator
from decimal import Decimal
from typing import Any, cast

import pytest
from categories_fakes import storage_unavailable_error
from categorize_harness import (
    GADGET,
    GADGET_REF,
    REFUND_REF,
    SECOND_WIDGET_REF,
    TRANSFER_ITEM,
    TRANSFER_REF,
    WIDGET,
    WIDGET_REF,
    CategorizeRig,
    answers,
    make_rig,
)

from quicken_helper.categorization.llm_client import LlmResponse
from quicken_helper.categorization.request_builder import ClassificationRequest
from quicken_helper.categorization.settings import CategorizationSettings
from quicken_helper.sidecar import handlers_categorize
from quicken_helper.sidecar.framing import RpcError

DECIMAL_TEXT = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
RigFactory = Callable[..., CategorizeRig]


@pytest.fixture
def rigs() -> Iterator[RigFactory]:
    """Yield ``make_rig`` and dispose the database of every rig it built."""
    built: list[CategorizeRig] = []

    def build(*script: Any, **options: Any) -> CategorizeRig:
        """Build one rig and remember it for disposal."""
        rig = make_rig(*script, **options)
        built.append(rig)
        return rig

    yield build
    # Dispose every in-memory engine the test opened.
    for rig in built:
        rig.close()


def rpc_error(rig: CategorizeRig, method: str, params: dict[str, Any]) -> RpcError:
    """Return the ``RpcError`` that the handler of ``method`` raises."""
    with pytest.raises(RpcError) as caught:
        rig.call(method, params)
    return caught.value


def progress_fractions(rig: CategorizeRig) -> list[float]:
    """Return the fraction of every ``task.progress`` notification written."""
    # Keep the progress notifications in write order.
    return [
        message["params"]["fraction"]
        for message in rig.sink.messages
        if message.get("method") == "task.progress"
    ]


def items_by_ref(rig: CategorizeRig, transaction_id: str) -> dict[str, dict[str, Any]]:
    """Return the ``categorize.results.list`` items of a transaction by reference."""
    listed = rig.call("categorize.results.list", {"transaction_id": transaction_id})
    assert listed["transaction_id"] == transaction_id
    # Index the listed items by their reference.
    return {item["item_ref"]: item for item in listed["items"]}


def test_run_reports_progress_and_finished_result(rigs: RigFactory) -> None:
    """A run emits progress and finishes with the D12 result object."""
    # Arrange
    category = rigs().categories[0]
    rig = rigs(answers(category))

    # Act
    finished = rig.run()

    # Assert
    result = finished["result"]
    assert finished["outcome"] == "succeeded"
    assert set(result) == {
        "run_id",
        "status",
        "items_total",
        "decided",
        "flagged",
        "excluded",
        "usage",
    }
    assert isinstance(result["run_id"], str)
    assert result["status"] == "completed"
    assert result["items_total"] == 5
    assert result["decided"] == {
        "manual": 0,
        "rule": 0,
        "date_rule": 0,
        "cache": 0,
        "llm": 3,
    }
    assert result["flagged"] == 0
    assert result["excluded"] == {"transfer": 1, "income": 0, "refund_inherited": 1}
    cost = result["usage"].pop("cost")
    assert result["usage"] == {
        "input_tokens": 10,
        "output_tokens": 5,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
    }
    assert isinstance(cost, str)
    assert DECIMAL_TEXT.match(cost)
    assert Decimal(cost) == Decimal("0.00028")
    assert progress_fractions(rig) == [0.0, 1.0]
    assert rig.llm.sent_descriptions() == [WIDGET, GADGET, WIDGET]


def test_run_without_api_key_reports_status_and_sends_nothing(rigs: RigFactory) -> None:
    """A missing key is the result status ``api_key_missing``, not an error."""
    # Arrange
    rig = rigs(key=None)

    # Act
    finished = rig.run()

    # Assert
    assert finished["outcome"] == "succeeded"
    assert finished["result"]["status"] == "api_key_missing"
    assert finished["result"]["decided"]["llm"] == 0
    assert finished["result"]["excluded"]["transfer"] == 1
    assert rig.llm.calls == []


@pytest.mark.parametrize(
    ("method", "params"),
    [
        ("categorize.run", {}),
        ("categorize.correction.record", {"item_ref": WIDGET_REF, "category": "x"}),
    ],
)
def test_methods_that_need_transactions_require_loaded_qif(
    rigs: RigFactory, method: str, params: dict[str, Any]
) -> None:
    """Without a loaded QIF the method is -32002 with ``required`` ``qif_loaded``."""
    # Arrange
    rig = rigs(qif_loaded=False)

    # Act
    error = rpc_error(rig, method, params)

    # Assert
    assert error.code == -32002
    assert error.data == {"required": "qif_loaded"}
    assert rig.llm.calls == []
    assert not rig.context.tasks.is_busy


def test_run_cancelled_between_requests_keeps_earlier_results(rigs: RigFactory) -> None:
    """``task.cancel`` stops the run before the next request; results are kept."""
    # Arrange
    holder: list[CategorizeRig] = []
    category = rigs().categories[0]

    def cancel_then_answer(request: ClassificationRequest) -> LlmResponse:
        """Cancel the running task, then answer the first request."""
        holder[0].context.tasks.cancel("task-1").start()
        return answers(category)(request)

    settings = CategorizationSettings(items_per_request=1)
    rig = rigs(cancel_then_answer, settings=settings)
    holder.append(rig)

    # Act
    finished = rig.run()
    listed = items_by_ref(rig, rig.key_a)

    # Assert
    assert finished["outcome"] == "succeeded"
    assert finished["result"]["status"] == "cancelled"
    assert finished["result"]["decided"]["llm"] == 1
    assert finished["result"]["flagged"] == 2
    assert len(rig.llm.calls) == 1
    assert listed[WIDGET_REF]["category"] == category
    assert listed[WIDGET_REF]["source"] == "llm"
    assert listed[GADGET_REF]["flag_reason"] == "run_stopped"
    assert listed[GADGET_REF]["category"] is None


def test_run_passes_transaction_ids_to_the_service(rigs: RigFactory) -> None:
    """Listed transactions are evaluated again; an omitted list skips stored items."""
    # Arrange
    category = rigs().categories[0]
    rig = rigs(answers(category))
    rig.run()
    before = len(progress_fractions(rig))

    # Act
    listed = rig.run({"transaction_ids": [rig.key_a]})
    default = rig.run()

    # Assert
    assert listed["result"]["items_total"] == 2
    assert listed["result"]["decided"]["cache"] == 2
    assert default["result"]["items_total"] == 0
    assert len(rig.llm.calls) == 1
    # A run that needs no request starts no progress run.
    assert len(progress_fractions(rig)) == before


def test_run_with_unknown_transaction_id_is_invalid_params(rigs: RigFactory) -> None:
    """A transaction that no matched item names is -32602 and starts no task."""
    # Arrange
    rig = rigs()

    # Act
    error = rpc_error(
        rig, "categorize.run", {"transaction_ids": [rig.key_a, "txn-unknown"]}
    )

    # Assert
    assert error.code == -32602
    assert error.data == {"param": "transaction_ids", "reason": "unknown_transaction"}
    assert not rig.context.tasks.is_busy
    assert rig.llm.calls == []


def test_results_list_returns_decided_flagged_and_excluded_items(
    rigs: RigFactory,
) -> None:
    """Decided, flagged, excluded, and refund items are all listed with their fields."""
    # Arrange
    category = rigs().categories[0]
    rig = rigs(answers(category, {GADGET: {"confidence": 0.1}}))
    rig.run()

    # Act
    first = items_by_ref(rig, rig.key_a)
    transfer = items_by_ref(rig, rig.key_transfer)
    refund = items_by_ref(rig, rig.key_refund)

    # Assert
    assert set(first) == {WIDGET_REF, GADGET_REF}
    assert first[WIDGET_REF] == {
        "item_ref": WIDGET_REF,
        "description": WIDGET,
        "category": category,
        "source": "llm",
        "confidence": 0.9,
        "flagged": False,
        "flag_reason": None,
        "explanation": "Synthetic explanation",
        "excluded_reason": None,
    }
    assert first[GADGET_REF]["description"] == GADGET
    assert first[GADGET_REF]["flagged"] is True
    assert first[GADGET_REF]["flag_reason"] == "low_confidence"
    assert first[GADGET_REF]["confidence"] == 0.1
    assert transfer == {
        TRANSFER_REF: {
            "item_ref": TRANSFER_REF,
            "description": TRANSFER_ITEM,
            "category": None,
            "source": None,
            "confidence": None,
            "flagged": False,
            "flag_reason": None,
            "explanation": "",
            "excluded_reason": "transfer",
        }
    }
    assert set(refund) == {REFUND_REF}
    assert refund[REFUND_REF]["description"] == WIDGET
    assert refund[REFUND_REF]["category"] == category
    assert refund[REFUND_REF]["source"] == "refund_inherited"
    listed = {**first, **transfer, **refund}
    # Every listed item equals its stored row in the fields the row holds.
    for row in rig.service.repository.item_results(rig.version):
        if row.item_ref in listed:
            item = listed[row.item_ref]
            assert (
                item["category"],
                item["source"],
                item["flag_reason"],
                item["excluded_reason"],
                item["explanation"],
            ) == (
                row.category,
                row.source,
                row.flag_reason,
                row.excluded_reason,
                row.explanation,
            )


def test_results_list_before_any_run_is_empty(rigs: RigFactory) -> None:
    """A matched transaction without stored results lists no item."""
    # Arrange
    rig = rigs()

    # Act
    listed = rig.call("categorize.results.list", {"transaction_id": rig.key_a})

    # Assert
    assert listed == {"transaction_id": rig.key_a, "items": []}


def test_results_list_unknown_transaction_is_invalid_params(rigs: RigFactory) -> None:
    """A transaction that no stored match names is -32602."""
    # Arrange
    rig = rigs()

    # Act
    error = rpc_error(rig, "categorize.results.list", {"transaction_id": "txn-unknown"})

    # Assert
    assert error.code == -32602
    assert error.data == {"param": "transaction_id", "reason": "unknown_transaction"}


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


@pytest.mark.parametrize(
    ("method", "params", "param"),
    [
        ("categorize.run", {"transaction_ids": "txn-1"}, "transaction_ids"),
        ("categorize.results.list", {}, "transaction_id"),
        ("categorize.correction.record", {"item_ref": WIDGET_REF}, "category"),
        ("categorize.rules.list", {"extra": 1}, "extra"),
        ("categorize.rules.delete", {"rule_id": 5}, "rule_id"),
        ("categorize.cost.summary", {"limit": 0}, "limit"),
        ("categorize.cost.summary", {"limit": 101}, "limit"),
    ],
)
def test_malformed_params_are_invalid_params(
    rigs: RigFactory, method: str, params: dict[str, Any], param: str
) -> None:
    """A malformed param of any method is -32602 naming the param."""
    # Arrange
    rig = rigs()

    # Act
    error = rpc_error(rig, method, params)

    # Assert
    assert error.code == -32602
    assert cast("dict[str, Any]", error.data)["param"] == param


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


def test_storage_outage_is_invalid_state(
    rigs: RigFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A storage outage while reading is -32002 with ``required`` ``storage``."""
    # Arrange
    rig = rigs()

    def unavailable(*args: object) -> None:
        """Raise the synthetic storage outage."""
        del args
        raise storage_unavailable_error()

    monkeypatch.setattr(handlers_categorize, "matched_items", unavailable)

    # Act
    error = rpc_error(rig, "categorize.results.list", {"transaction_id": rig.key_a})

    # Assert
    assert error.code == -32002
    assert cast("dict[str, Any]", error.data)["required"] == "storage"


def test_unreadable_definition_is_io_error_without_path(
    rigs: RigFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A file failure is -32003 with the exception type and no message text."""
    # Arrange
    rig = rigs()

    def unreadable(context: object) -> None:
        """Raise a file error whose message holds a synthetic path."""
        del context
        raise PermissionError("synthetic/path/definition.md")

    monkeypatch.setattr(handlers_categorize, "category_services", unreadable)

    # Act
    error = rpc_error(rig, "categorize.run", {})

    # Assert
    assert error.code == -32003
    assert error.data == {"reason": "PermissionError"}
    assert not rig.context.tasks.is_busy
