"""Tests for ``quicken_helper.sidecar.handlers_categorize``: runs, results, errors.

Every test drives the handlers over the seeded scenario of
``categorize_harness.make_rig``: in-memory storage, a scripted model client,
and the in-memory credential store. No test opens a file, a network
connection, or a child process, and every value is synthetic. The correction,
rule, and cost tests are in ``test_sidecar_handlers_categorize_rules.py``.
"""

from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal
from typing import Any, cast

import pytest
from categories_fakes import storage_unavailable_error
from categorize_handler_support import (
    DECIMAL_TEXT,
    RigFactory,
    items_by_ref,
    progress_fractions,
    rig_factory,
    rpc_error,
)
from categorize_harness import (
    GADGET,
    GADGET_REF,
    REFUND_REF,
    TRANSFER_ITEM,
    TRANSFER_REF,
    WIDGET,
    WIDGET_REF,
    CategorizeRig,
    answers,
)

from quicken_helper.categorization.llm_client import LlmResponse
from quicken_helper.categorization.request_builder import ClassificationRequest
from quicken_helper.categorization.settings import CategorizationSettings
from quicken_helper.sidecar import handlers_categorize


@pytest.fixture
def rigs() -> Iterator[RigFactory]:
    """Yield ``make_rig`` and dispose the database of every rig it built."""
    yield from rig_factory()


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
