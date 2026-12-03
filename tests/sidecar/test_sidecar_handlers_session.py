"""Tests for ``quicken_helper.sidecar.handlers_session``.

Every service is an injected fake; the task runner is inline, so a started
operation writes its ``task.finished`` before ``start()`` returns. Covers the
load result shapes and failure codes (SD9, SD23), session invalidation
(SD10), the two save targets (SD20), the synchronous -32002 and -32003
checks that start no task (SD11, SD21), and ``convert.run`` errors.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from sidecar_harness import (
    RecordingWriter,
    SaveRecorder,
    bank_rows,
    excel_loader,
    finished_of,
    make_handler_context,
    qif_loader_returning,
)

from quicken_helper.controllers.category_match_session import CategoryMatchSession
from quicken_helper.controllers.conversion_pipeline import (
    ConversionContext,
    ConversionRequest,
)
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.controllers.pipeline import PipelineStepError
from quicken_helper.data_model.excel import ExcelTransaction
from quicken_helper.sidecar.context import HandlerContext, SidecarServices
from quicken_helper.sidecar.framing import JsonObject, RpcError
from quicken_helper.sidecar.handlers_session import (
    SESSION_HANDLERS,
    handle_convert,
    handle_load_excel,
    handle_load_qif,
    handle_save,
)
from quicken_helper.utilities.progress import CancellationToken, ProgressReporter


def single_finished(sink: RecordingWriter) -> JsonObject:
    """Return the only ``task.finished`` params written to ``sink``."""
    finished = finished_of(sink)
    assert len(finished) == 1, finished
    return finished[0]


def run(
    context: HandlerContext, sink: RecordingWriter, handler: Any, params: JsonObject
) -> JsonObject:
    """Call ``handler``, start the deferred task, and return its ``task.finished`` params."""
    deferred = handler(context, params)
    deferred.start()
    return single_finished(sink)


def with_sessions(context: HandlerContext) -> None:
    """Give ``context`` a match session and a category session."""
    context.state.match_session = MatchSession(bank_rows(), [])
    context.state.category_session = CategoryMatchSession(["Food"], ["Groceries"])


def test_session_handler_table_names_four_methods() -> None:
    """The module's table maps the four D3 method names to their handlers."""
    assert SESSION_HANDLERS == {
        "session.load_qif": handle_load_qif,
        "session.load_excel": handle_load_excel,
        "session.save": handle_save,
        "convert.run": handle_convert,
    }


def test_load_qif_success_result_and_drops_sessions() -> None:
    """A QIF load reports its count and statistics and drops both match sessions."""
    # Arrange
    stats = ParseStats(lines_read=8, transactions_parsed=2)
    context, sink = make_handler_context(
        SidecarServices(load_qif=qif_loader_returning(bank_rows(), stats))
    )
    with_sessions(context)

    # Act
    deferred = handle_load_qif(context, {"path": "a.qif", "encoding": "cp1252"})
    deferred.start()

    # Assert
    assert deferred.result == {"task_id": "task-1"}
    assert single_finished(sink)["result"] == {
        "path": "a.qif",
        "transaction_count": 2,
        "stats": {
            "lines_read": 8,
            "transactions_parsed": 2,
            "transactions_skipped": 0,
            "errors": [],
        },
    }
    assert context.state.match_session is None
    assert context.state.category_session is None


def test_load_qif_parse_failure_finishes_32004() -> None:
    """Errors with no transaction finish -32004 with the statistics, and reset the QIF side."""
    # Arrange
    stats = ParseStats(lines_read=3)
    stats.add_error("Parse error: no header")
    context, sink = make_handler_context(
        SidecarServices(load_qif=qif_loader_returning([], stats))
    )

    # Act
    finished = run(context, sink, handle_load_qif, {"path": "bad.qif"})

    # Assert
    assert finished["outcome"] == "failed"
    assert finished["error"] == {
        "code": -32004,
        "message": "input_parse_error",
        "data": {
            "stats": {
                "lines_read": 3,
                "transactions_parsed": 0,
                "transactions_skipped": 0,
                "errors": ["Parse error: no header"],
            }
        },
    }
    assert context.state.data.qif_path is None
    assert context.state.data.qif_stats is None


def test_load_qif_partial_parse_succeeds_with_stats() -> None:
    """Errors with at least one transaction succeed and report the errors."""
    # Arrange
    stats = ParseStats(lines_read=9, transactions_parsed=2, transactions_skipped=1)
    stats.add_error("Parse error: bad amount")
    context, sink = make_handler_context(
        SidecarServices(load_qif=qif_loader_returning(bank_rows(), stats))
    )

    # Act
    finished = run(context, sink, handle_load_qif, {"path": "a.qif"})

    # Assert
    assert finished["outcome"] == "succeeded"
    assert finished["result"]["stats"]["errors"] == ["Parse error: bad amount"]
    assert context.state.data.qif_path == Path("a.qif")


def test_load_qif_empty_file_without_errors_succeeds() -> None:
    """An empty list without errors, or without statistics, is a successful empty load."""
    # Arrange
    context, sink = make_handler_context(
        SidecarServices(load_qif=qif_loader_returning([], ParseStats()))
    )

    # Act
    finished = run(context, sink, handle_load_qif, {"path": "empty.qif"})

    # Assert
    assert finished["outcome"] == "succeeded"
    assert finished["result"]["transaction_count"] == 0


def test_load_excel_success_result_and_drops_sessions() -> None:
    """An Excel load reports row, group, and transaction counts and drops both sessions."""
    # Arrange
    context, sink = make_handler_context(SidecarServices(load_excel=excel_loader))
    with_sessions(context)

    # Act
    finished = run(context, sink, handle_load_excel, {"path": "b.xlsx"})

    # Assert
    assert finished["result"] == {
        "path": "b.xlsx",
        "row_count": 3,
        "group_count": 2,
        "transaction_count": 2,
    }
    assert context.state.match_session is None
    assert context.state.category_session is None


def test_load_excel_missing_column_finishes_32004() -> None:
    """A ``ValueError`` from the Excel load finishes -32004 with its detail."""

    # Arrange
    def missing_column(*args: object) -> list[ExcelTransaction]:
        """Raise the controller's missing-column error."""
        raise ValueError("Missing required column: Amount")

    context, sink = make_handler_context(SidecarServices(load_excel=missing_column))
    with_sessions(context)

    # Act
    finished = run(context, sink, handle_load_excel, {"path": "b.xlsx"})

    # Assert
    assert finished["error"] == {
        "code": -32004,
        "message": "input_parse_error",
        "data": {"detail": "Missing required column: Amount"},
    }
    assert context.state.match_session is not None


def raise_missing(*args: object) -> list[Any]:
    """Raise the ``OSError`` of a missing input file."""
    raise FileNotFoundError(2, "No such file or directory", "missing")


@pytest.mark.parametrize(
    ("services", "handler"),
    [
        (SidecarServices(load_qif=raise_missing), handle_load_qif),
        (SidecarServices(load_excel=raise_missing), handle_load_excel),
    ],
    ids=["load_qif", "load_excel"],
)
def test_load_missing_file_finishes_32003(
    services: SidecarServices, handler: Any
) -> None:
    """An ``OSError`` during a load finishes ``failed`` with -32003."""
    # Arrange
    context, sink = make_handler_context(services)

    # Act
    finished = run(context, sink, handler, {"path": "missing"})

    # Assert
    assert finished["outcome"] == "failed"
    assert finished["error"]["code"] == -32003
    assert finished["error"]["message"] == "io_error"


@pytest.mark.parametrize("only_matched", [False, True])
def test_save_merged_qif_writes_through_services(only_matched: bool) -> None:
    """``merged_qif`` applies splits, selects rows by ``only_matched``, and writes QIF."""
    # Arrange
    rows = bank_rows()
    recorder = SaveRecorder(matched=rows[:1])
    context, sink = make_handler_context(recorder.services(exists=True))
    with_sessions(context)
    match = context.state.match_session
    params: JsonObject = {
        "target": "merged_qif",
        "output_path": "m.qif",
        "only_matched": only_matched,
        "overwrite": True,
    }

    # Act
    finished = run(context, sink, handle_save, params)

    # Assert
    assert match is not None
    expected_rows = rows[:1] if only_matched else match.bank_txns
    selection = [("build_matched_only_txns", (match,))] if only_matched else []
    assert recorder.calls == [
        ("apply_excel_splits", (match,)),
        *selection,
        ("write_qif", (expected_rows, Path("m.qif"))),
    ]
    assert finished["result"] == {
        "target": "merged_qif",
        "output_path": "m.qif",
        "transactions_written": len(expected_rows),
        "transfers_skipped": 0,
    }


def test_save_normalized_excel_writes_through_services() -> None:
    """``normalized_excel`` writes the workbook through the category session."""
    # Arrange
    recorder = SaveRecorder(matched=[])
    context, sink = make_handler_context(recorder.services())
    with_sessions(context)
    context.state.data.excel_path = Path("b.xlsx")
    categories = context.state.category_session

    # Act
    finished = run(
        context,
        sink,
        handle_save,
        {"target": "normalized_excel", "output_path": "n.xlsx"},
    )

    # Assert
    assert recorder.calls == [
        ("apply_categories_to_excel", (categories, Path("b.xlsx"), Path("n.xlsx")))
    ]
    assert finished["result"] == {
        "target": "normalized_excel",
        "output_path": "n.xlsx",
        "transactions_written": None,
        "transfers_skipped": None,
    }


@pytest.mark.parametrize(
    ("handler", "params", "path"),
    [
        (handle_convert, {"input_path": "in.qif", "output_path": "o.csv"}, "o.csv"),
        (handle_save, {"target": "merged_qif", "output_path": "m.qif"}, "m.qif"),
        (
            handle_save,
            {"target": "normalized_excel", "output_path": "n.xlsx"},
            "n.xlsx",
        ),
    ],
    ids=["convert.run", "merged_qif", "normalized_excel"],
)
def test_existing_output_without_overwrite_returns_32003_before_task(
    handler: Any, params: JsonObject, path: str
) -> None:
    """An existing output without ``overwrite`` returns -32003 and starts no task."""
    # Arrange
    recorder = SaveRecorder(matched=[])
    context, sink = make_handler_context(recorder.services(exists=True))
    with_sessions(context)
    context.state.data.excel_path = Path("b.xlsx")

    # Act
    with pytest.raises(RpcError) as caught:
        handler(context, params)

    # Assert
    assert caught.value.code == -32003
    assert caught.value.data == {"path": path, "reason": "exists"}
    assert context.tasks.is_busy is False
    assert sink.messages == []
    assert recorder.calls == []


def refuse(*args: object) -> Any:
    """Fail the test: no service may be called before a precondition passes."""
    raise AssertionError("service called before the precondition check")


@pytest.mark.parametrize(
    ("target", "setup", "required"),
    [
        ("merged_qif", None, "match_session"),
        ("normalized_excel", None, "category_session"),
        ("normalized_excel", "categories", "excel_loaded"),
    ],
)
def test_save_without_required_session_returns_32002(
    target: str, setup: str | None, required: str
) -> None:
    """A save without its session or workbook returns -32002 with no task and no service call."""
    # Arrange
    context, sink = make_handler_context(SidecarServices(path_exists=refuse))
    if setup == "categories":
        context.state.category_session = CategoryMatchSession(["Food"], ["Food"])

    # Act
    with pytest.raises(RpcError) as caught:
        handle_save(context, {"target": target, "output_path": "x"})

    # Assert
    assert caught.value.code == -32002
    assert caught.value.data == {"required": required}
    assert context.tasks.is_busy is False
    assert sink.messages == []


def converter(
    result: Callable[[ConversionRequest], ConversionContext],
    seen: list[ConversionRequest],
) -> Callable[[ConversionRequest, ProgressReporter, CancellationToken], Any]:
    """Return a fake ``run_conversion`` that records its request."""

    def convert(
        request: ConversionRequest, progress: ProgressReporter, token: CancellationToken
    ) -> ConversionContext:
        """Record ``request`` and return or raise through ``result``."""
        seen.append(request)
        return result(request)

    return convert


def test_convert_run_success_builds_request_and_reports_counts() -> None:
    """``convert.run`` passes the supplied options and reports count and statistics."""
    # Arrange
    seen: list[ConversionRequest] = []
    stats = ParseStats(lines_read=4, transactions_parsed=2)
    rows: tuple[dict[str, Any], ...] = ({"payee": "a"}, {"payee": "b"})
    services = SidecarServices(
        run_conversion=converter(lambda r: ConversionContext(r, rows, stats), seen),
        path_exists=lambda path: True,
    )
    context, sink = make_handler_context(services)
    params: JsonObject = {
        "input_path": "in.qif",
        "output_path": "o.qif",
        "output_format": "qif",
        "overwrite": True,
    }

    # Act
    finished = run(context, sink, handle_convert, params)

    # Assert
    assert seen == [
        ConversionRequest(
            input_path=Path("in.qif"), output_path=Path("o.qif"), output_format="qif"
        )
    ]
    assert finished["result"] == {
        "output_path": "o.qif",
        "transactions_written": 2,
        "stats": {
            "lines_read": 4,
            "transactions_parsed": 2,
            "transactions_skipped": 0,
            "errors": [],
        },
    }


def test_convert_value_error_returns_32602() -> None:
    """An option value outside its enumeration returns -32602 naming that option."""
    # Arrange
    context, sink = make_handler_context(SidecarServices(path_exists=refuse))

    # Act
    with pytest.raises(RpcError) as caught:
        handle_convert(
            context,
            {"input_path": "in.qif", "output_path": "o.csv", "csv_profile": "bogus"},
        )

    # Assert
    assert caught.value.code == -32602
    assert caught.value.data["param"] == "csv_profile"
    assert "bogus" in caught.value.data["reason"]
    assert context.tasks.is_busy is False
    assert sink.messages == []


def failing_step(step: str, cause: BaseException) -> Callable[[ConversionRequest], Any]:
    """Return a conversion result function that raises a step error with ``cause``."""

    def fail(request: ConversionRequest) -> ConversionContext:
        """Raise the pipeline's error of ``step``."""
        raise PipelineStepError(f"step {step!r} failed", step_name=step) from cause

    return fail


@pytest.mark.parametrize(
    ("step", "cause", "code"),
    [
        ("write", PermissionError("denied"), -32003),
        ("load", UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad"), -32004),
        ("filter_dates", ValueError("bad date"), -32603),
    ],
    ids=["oserror", "load", "other"],
)
def test_convert_pipeline_step_error_mapping(
    step: str, cause: BaseException, code: int
) -> None:
    """Pipeline step failures finish ``failed`` with the SD8 code."""
    # Arrange
    seen: list[ConversionRequest] = []
    services = replace(
        SidecarServices(path_exists=lambda path: False),
        run_conversion=converter(failing_step(step, cause), seen),
    )
    context, sink = make_handler_context(services)

    # Act
    finished = run(
        context, sink, handle_convert, {"input_path": "i", "output_path": "o"}
    )

    # Assert
    assert finished["outcome"] == "failed"
    assert finished["error"]["code"] == code
