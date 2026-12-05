"""Tests for ``quicken_helper.sidecar.handlers_grocery``.

The handlers are called through ``make_handler_context`` with the
``grocery_service`` factory injected: a recording fake service for the
forwarding, shape, and error tests, and a real ``GroceryAnalysisService`` whose
setting is off for the ``disabled`` result. Covers the params (-32602), the
forwarded arguments, the result shape of each method, the storage outage
mapping (-32002), and the loaded QIF transactions passed by key. No test reads
a file, a database, or the network.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

import pytest
from categories_fakes import storage_unavailable_error
from grocery_handler_support import (
    METHOD_PARAMS,
    STATUS,
    SYNC_METHODS,
    FakeGroceryService,
    call,
    grocery_context,
    run_to_finish,
)
from sidecar_harness import (
    QueuedExecutor,
    finished_of,
    make_dispatch_harness,
    make_handler_context,
)

from quicken_helper.data_model.q_wrapper import QTransaction
from quicken_helper.grocery.analysis import GroceryAnalysisService
from quicken_helper.grocery.lists import CorrectionError
from quicken_helper.grocery.model import GroceryClass
from quicken_helper.orders.qif_source import QifTransactionSource
from quicken_helper.sidecar.context import Handler, SidecarServices, SidecarState
from quicken_helper.sidecar.framing import JsonObject, RpcError
from quicken_helper.sidecar.handlers_grocery import (
    GROCERY_HANDLERS,
    handle_analysis_run,
    handle_lists_correct,
    handle_lists_get,
    handle_overrides_status,
    handle_report_get,
)
from quicken_helper.utilities.progress import OperationCancelledError


def test_grocery_handler_table_names_the_five_methods() -> None:
    """The module's table maps each grocery method to its handler."""
    # Arrange
    expected: dict[str, Handler] = {
        "grocery.analysis.run": handle_analysis_run,
        "grocery.report.get": handle_report_get,
        "grocery.lists.get": handle_lists_get,
        "grocery.lists.correct": handle_lists_correct,
        "grocery.overrides.status": handle_overrides_status,
    }

    # Assert
    assert expected == GROCERY_HANDLERS


@pytest.mark.parametrize("method", list(METHOD_PARAMS))
def test_grocery_methods_reject_unknown_params(method: str) -> None:
    """An extra key ``other`` is -32602 for every grocery method; no service call."""
    # Arrange
    service = FakeGroceryService()
    context, sink = grocery_context(service)
    params: JsonObject = {**METHOD_PARAMS[method], "other": 1}

    # Act
    with pytest.raises(RpcError) as caught:
        GROCERY_HANDLERS[method](context, params)

    # Assert
    assert caught.value.code == -32602
    assert caught.value.data == {"param": "other", "reason": "unknown param"}
    assert service.calls == []
    assert not context.tasks.is_busy
    assert sink.messages == []


@pytest.mark.parametrize(
    ("method", "params", "param"),
    [
        ("grocery.analysis.run", {"date_from": "05/01/2026"}, "date_from"),
        ("grocery.analysis.run", {"date_to": "2026-02-30"}, "date_to"),
        ("grocery.report.get", {"date_from": "2026-13-01"}, "date_from"),
        ("grocery.report.get", {"date_to": "next week"}, "date_to"),
        ("grocery.analysis.run", {"reanalyze": "true"}, "reanalyze"),
        (
            "grocery.lists.correct",
            {"description": "synthetic item", "classification": "premium"},
            "classification",
        ),
        ("grocery.lists.correct", {"classification": "necessary"}, "description"),
    ],
    ids=[
        "run_date_from",
        "run_date_to",
        "report_date_from",
        "report_date_to",
        "non_boolean_reanalyze",
        "other_classification",
        "missing_description",
    ],
)
def test_grocery_methods_reject_malformed_params(
    method: str, params: JsonObject, param: str
) -> None:
    """A malformed date, flag, or correction param is -32602 and reaches no service."""
    # Arrange
    service = FakeGroceryService()
    context, _ = grocery_context(service)

    # Act
    with pytest.raises(RpcError) as caught:
        GROCERY_HANDLERS[method](context, params)

    # Assert
    assert caught.value.code == -32602
    assert cast("dict[str, Any]", caught.value.data)["param"] == param
    assert service.calls == []
    assert not context.tasks.is_busy


def test_analysis_run_finished_result_shape() -> None:
    """The finished result holds exactly the status and the four counts, unchanged."""
    # Arrange
    service = FakeGroceryService()
    context, sink = grocery_context(service)

    # Act
    deferred = handle_analysis_run(context, {})
    deferred.start()

    # Assert
    assert deferred.result == {"task_id": "task-1"}
    finished = finished_of(sink)
    assert len(finished) == 1
    assert finished[0]["outcome"] == "succeeded"
    assert finished[0]["result"] == {
        "status": "completed",
        "items_analyzed": 7,
        "transactions_analyzed": 3,
        "flagged_count": 2,
        "mismatch_count": 1,
    }
    assert not context.tasks.is_busy


def test_analysis_run_reports_progress_from_the_service() -> None:
    """The service's (done, total) reports become task progress notifications."""
    # Arrange
    service = FakeGroceryService()
    context, sink = grocery_context(service)

    # Act
    run_to_finish(context, sink, {})

    # Assert
    progress = [
        m["params"] for m in sink.messages if m.get("method") == "task.progress"
    ]
    assert progress != []
    assert all(entry["task_id"] == "task-1" for entry in progress)


def test_analysis_run_disabled_finishes_with_status_disabled() -> None:
    """With the setting off, a real service finishes ``disabled`` with zero counts."""
    # Arrange
    unused = cast("Any", object())
    real = GroceryAnalysisService(
        item_source=unused,
        judge=unused,
        repository=unused,
        list_store=unused,
        resolver=unused,
        enabled=lambda: False,
        overrides_status=lambda: STATUS,
    )
    context, sink = make_handler_context(SidecarServices(grocery_service=lambda: real))

    # Act
    finished = run_to_finish(context, sink, {})

    # Assert
    assert finished["outcome"] == "succeeded"
    assert finished["result"] == {
        "status": "disabled",
        "items_analyzed": 0,
        "transactions_analyzed": 0,
        "flagged_count": 0,
        "mismatch_count": 0,
    }


def test_analysis_run_defaults_reanalyze_false() -> None:
    """Without ``reanalyze`` the service receives ``False`` and no dates."""
    # Arrange
    service = FakeGroceryService()
    context, sink = grocery_context(service)

    # Act
    run_to_finish(context, sink, {})

    # Assert
    assert [name for name, _ in service.calls] == ["run"]
    arguments = service.calls[0][1]
    assert arguments["reanalyze"] is False
    assert arguments["date_from"] is None
    assert arguments["date_to"] is None


def test_analysis_run_forwards_reanalyze_true() -> None:
    """``{"reanalyze": true}`` reaches the service's run operation exactly once."""
    # Arrange
    service = FakeGroceryService()
    context, sink = grocery_context(service)

    # Act
    run_to_finish(context, sink, {"reanalyze": True})

    # Assert
    assert [name for name, _ in service.calls] == ["run"]
    assert service.calls[0][1]["reanalyze"] is True


def test_analysis_run_forwards_parsed_date_range() -> None:
    """Both ISO dates reach the run operation as dates, in their own positions."""
    # Arrange
    service = FakeGroceryService()
    context, sink = grocery_context(service)

    # Act
    run_to_finish(context, sink, {"date_from": "2026-01-05", "date_to": "2026-01-20"})

    # Assert
    arguments = service.calls[0][1]
    assert arguments["date_from"] == date(2026, 1, 5)
    assert arguments["date_to"] == date(2026, 1, 20)


def test_analysis_run_passes_loaded_qif_transactions_by_key() -> None:
    """A loaded QIF transaction reaches the service under its source key."""
    # Arrange
    transaction = QTransaction(
        date=date(2026, 1, 5), amount=Decimal("-21.82"), payee="Synthetic Grocer"
    )
    state = SidecarState()
    state.data.qif_path = Path("synthetic.qif")
    state.data.qif_txns = [transaction]
    keyed = QifTransactionSource.from_transactions([transaction], lines_read=0).read()
    expected_key = keyed.transactions[0].key
    service = FakeGroceryService()
    context, sink = grocery_context(service, state=state)

    # Act
    run_to_finish(context, sink, {})

    # Assert
    received = service.calls[0][1]["transactions"]
    assert list(received) == [expected_key]
    assert received[expected_key] is transaction


def test_analysis_run_without_loaded_qif_passes_empty_mapping() -> None:
    """Without a loaded QIF a task id is returned and the mapping is empty."""
    # Arrange
    service = FakeGroceryService()
    context, sink = grocery_context(service)

    # Act
    deferred = handle_analysis_run(context, {})
    deferred.start()

    # Assert
    assert deferred.result == {"task_id": "task-1"}
    assert service.calls[0][1]["transactions"] == {}
    assert finished_of(sink)[0]["outcome"] == "succeeded"


def test_analysis_run_cancel_before_a_transaction_ends_cancelled() -> None:
    """A cancel seen by the service's cancellation check ends the task ``cancelled``."""
    # Arrange
    cancelled: list[bool] = []

    def cancel_then_check(check: Callable[[], None]) -> None:
        """Request the cancel, then run the check the service was given."""
        context.tasks.cancel("task-1").start()
        try:
            check()
        except OperationCancelledError:
            cancelled.append(True)
            raise

    service = FakeGroceryService(before_run=cancel_then_check)
    context, sink = grocery_context(service)

    # Act
    finished = run_to_finish(context, sink, {})

    # Assert
    assert cancelled == [True]
    assert finished["outcome"] == "cancelled"
    assert finished["error"]["code"] == -32006


def test_report_get_result_shape() -> None:
    """The report result has exactly the totals and rows, amounts as fixed-point text."""
    # Arrange
    service = FakeGroceryService()
    context, _ = grocery_context(service)

    # Act
    result = call(context, "grocery.report.get", {})

    # Assert
    assert result == {
        "totals": {
            "subtotal": "21.82",
            "necessary": "15.28",
            "premium": "2.45",
            "discretionary": "4.09",
        },
        "transactions": [
            {
                "transaction_key": "synthetic-key-1",
                "date": "2026-01-05",
                "merchant": "Synthetic Grocer",
                "subtotal": "100",
                "necessary": "60.10",
                "premium": "30.20",
                "discretionary": "9.70",
                "status": "ok",
                "items": [
                    {
                        "description": "synthetic eggs 12 ct",
                        "classification": "necessary",
                        "source_tag": "List",
                        "baseline_source": "override",
                        "flags": ["review"],
                    }
                ],
            }
        ],
    }


def test_report_get_forwards_parsed_date_range() -> None:
    """Two distinct ISO dates reach the report operation in their own positions."""
    # Arrange
    service = FakeGroceryService()
    context, _ = grocery_context(service)

    # Act
    call(
        context,
        "grocery.report.get",
        {"date_from": "2026-02-03", "date_to": "2026-03-17"},
    )

    # Assert
    assert service.calls == [
        ("report", {"date_from": date(2026, 2, 3), "date_to": date(2026, 3, 17)})
    ]


def test_report_get_forwards_none_when_dates_omitted() -> None:
    """Without params the report operation receives ``None`` for both ends."""
    # Arrange
    service = FakeGroceryService()
    context, _ = grocery_context(service)

    # Act
    call(context, "grocery.report.get", {})

    # Assert
    assert service.calls == [("report", {"date_from": None, "date_to": None})]


def test_lists_get_result_shape() -> None:
    """The lists result has exactly the version and the two entry lists."""
    # Arrange
    service = FakeGroceryService()
    context, _ = grocery_context(service)

    # Act
    result = call(context, "grocery.lists.get", {})

    # Assert
    assert result == {
        "version": "synthetic-version-1",
        "necessary": [{"canonical": "eggs", "aliases": ["large eggs"]}],
        "discretionary": [{"canonical": "candy", "aliases": []}],
    }
    assert service.calls == [("lists", {})]


def test_lists_correct_result_shape() -> None:
    """The correction result has exactly ``version`` and ``applied``."""
    # Arrange
    service = FakeGroceryService()
    context, _ = grocery_context(service)

    # Act
    result = call(
        context, "grocery.lists.correct", METHOD_PARAMS["grocery.lists.correct"]
    )

    # Assert
    assert result == {"version": "synthetic-version-2", "applied": True}


@pytest.mark.parametrize(
    ("extra", "canonical"),
    [({"canonical": "candy"}, "candy"), ({}, None)],
    ids=["with_canonical", "without_canonical"],
)
def test_lists_correct_forwards_canonical_or_none(
    extra: JsonObject, canonical: str | None
) -> None:
    """The correction reaches the service with the named canonical entry or ``None``."""
    # Arrange
    service = FakeGroceryService()
    context, _ = grocery_context(service)
    params: JsonObject = {
        "description": "synthetic item",
        "classification": "discretionary",
        **extra,
    }

    # Act
    call(context, "grocery.lists.correct", params)

    # Assert
    assert service.calls == [
        (
            "correct",
            {
                "description": "synthetic item",
                "classification": GroceryClass.DISCRETIONARY,
                "canonical": canonical,
            },
        )
    ]


def test_lists_correct_maps_refused_correction_to_32602() -> None:
    """A correction the lists refuse is -32602 carrying the rule that refused it."""
    # Arrange
    service = FakeGroceryService(
        error=CorrectionError("the canonical entry belongs to the other list")
    )
    context, _ = grocery_context(service)

    # Act
    with pytest.raises(RpcError) as caught:
        call(context, "grocery.lists.correct", METHOD_PARAMS["grocery.lists.correct"])

    # Assert
    assert caught.value.code == -32602
    assert caught.value.data == {
        "param": "",
        "reason": "the canonical entry belongs to the other list",
    }


def test_overrides_status_result_shape() -> None:
    """The status result has exactly its five fields, unchanged."""
    # Arrange
    service = FakeGroceryService()
    context, _ = grocery_context(service)

    # Act
    result = call(context, "grocery.overrides.status", {})

    # Assert
    assert result == {
        "path": "data/grocery/baseline-overrides.json",
        "present": True,
        "valid": True,
        "entry_count": 4,
        "errors": [],
    }
    assert service.calls == [("overrides_status", {})]


@pytest.mark.parametrize("method", list(METHOD_PARAMS))
def test_grocery_methods_map_storage_unavailable_to_32002(method: str) -> None:
    """A storage outage from the service is -32002 ``storage`` for every method."""
    # Arrange
    service = FakeGroceryService(error=storage_unavailable_error())
    context, sink = grocery_context(service)
    params = METHOD_PARAMS[method]

    # Act
    # The long-running method reports the outage in ``task.finished``; the
    # synchronous methods raise it as their error response.
    if method == "grocery.analysis.run":
        finished = run_to_finish(context, sink, params)
        code, data = finished["error"]["code"], finished["error"]["data"]
        outcome = finished["outcome"]
    else:
        with pytest.raises(RpcError) as caught:
            GROCERY_HANDLERS[method](context, params)
        code, data, outcome = caught.value.code, caught.value.data, "failed"

    # Assert
    assert code == -32002
    assert data == {"required": "storage"}
    assert outcome == "failed"
    assert not context.tasks.is_busy


def test_analysis_run_maps_storage_unavailable_at_start_to_32002() -> None:
    """A factory that cannot reach storage is a synchronous -32002; no task starts."""
    # Arrange

    def factory() -> GroceryAnalysisService:
        """Raise the storage outage in place of building a service."""
        raise storage_unavailable_error()

    context, sink = make_handler_context(SidecarServices(grocery_service=factory))

    # Act
    with pytest.raises(RpcError) as caught:
        handle_analysis_run(context, {})

    # Assert
    assert caught.value.code == -32002
    assert caught.value.data == {"required": "storage"}
    assert not context.tasks.is_busy
    assert sink.messages == []


@pytest.mark.parametrize("method", SYNC_METHODS)
def test_grocery_sync_methods_map_os_error_to_32003(method: str) -> None:
    """A file that cannot be read or written is -32003 naming the exception type only."""
    # Arrange
    service = FakeGroceryService(error=PermissionError("synthetic/path denied"))
    context, _ = grocery_context(service)

    # Act
    with pytest.raises(RpcError) as caught:
        GROCERY_HANDLERS[method](context, METHOD_PARAMS[method])

    # Assert
    assert caught.value.code == -32003
    assert caught.value.data == {"reason": "PermissionError"}


def test_grocery_sync_method_is_busy_while_task_runs() -> None:
    """While the analysis task is pending, each synchronous grocery method is -32007."""
    # Arrange
    service = FakeGroceryService()
    executor = QueuedExecutor()
    harness = make_dispatch_harness(
        SidecarServices(
            grocery_service=lambda: cast("GroceryAnalysisService", service)
        ),
        executor,
    )
    started = harness.send("grocery.analysis.run", request_id=1)
    busy_before = harness.context.tasks.is_busy

    # Act
    # Each synchronous method is sent with its own request id while the task
    # stays queued.
    answers = [
        harness.send(method, METHOD_PARAMS[method] or None, request_id=index)
        for index, method in enumerate(SYNC_METHODS, start=2)
    ]

    # Assert
    assert started["result"] == {"task_id": "task-1"}
    assert busy_before is True
    assert len(answers) == 4
    # Every answer is the busy error; none carries a result.
    for answer in answers:
        assert "result" not in answer
        assert answer["error"]["code"] == -32007
        assert answer["error"]["message"] == "busy"
    assert service.calls == []
    assert harness.context.tasks.is_busy
