"""Tests for ``quicken_helper.sidecar.tasks``.

Covers task identifiers, the response-independent notification order of one
task (progress, then a single ``task.finished`` written after busy state is
cleared), progress fractions (known, unknown, clamped, empty total) and
emission on integer-percentage change, cancellation (unknown, finished,
pending, inline, all), and the SD8 outcome-to-error mapping. Executors are
``InlineExecutor`` and the harness ``QueuedExecutor``; no thread or wait.
"""

from __future__ import annotations

from typing import Any

import pytest
from sidecar_harness import QueuedExecutor, RecordingWriter

from quicken_helper.controllers.pipeline import PipelineStepError
from quicken_helper.controllers.task_runner import (
    InlineExecutor,
    TaskOutcome,
    TaskRunner,
)
from quicken_helper.sidecar.framing import JsonObject, MessageWriter, RpcError
from quicken_helper.sidecar.tasks import (
    NotificationProgressReporter,
    TaskManager,
    finished_params,
)
from quicken_helper.utilities.progress import (
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)


class BusyProbeWriter(RecordingWriter):
    """Recording sink that also records the manager's busy state at each write."""

    def __init__(self) -> None:
        """Create the sink; ``manager`` is attached after the manager exists."""
        super().__init__()
        self.manager: TaskManager | None = None
        self.busy_at_write: list[bool] = []

    def write(self, data: bytes) -> int:
        """Record the busy state, then record and parse ``data``."""
        manager = self.manager
        self.busy_at_write.append(manager.is_busy if manager is not None else False)
        return super().write(data)


def make_manager(
    executor: InlineExecutor | QueuedExecutor | None = None,
) -> tuple[TaskManager, RecordingWriter]:
    """Return a manager over ``executor`` (inline by default) and its sink."""
    sink = RecordingWriter()
    runner = TaskRunner(executor if executor is not None else InlineExecutor())
    return TaskManager(runner, MessageWriter(sink)), sink


def params_of(sink: RecordingWriter, method: str) -> list[JsonObject]:
    """Return the params of every written notification named ``method``."""
    # Keep the notifications of one name, in write order.
    return [m["params"] for m in sink.messages if m.get("method") == method]


def returning(result: JsonObject) -> Any:
    """Return an operation that reports nothing and returns ``result``."""

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Return the fixed result."""
        return result

    return operation


def test_task_ids_increment_from_one() -> None:
    """Identifiers are ``task-1``, ``task-2``, ... in allocation order."""
    # Arrange
    manager, _ = make_manager()

    # Act
    first = manager.begin(returning({}))
    second = manager.begin(returning({}))

    # Assert
    assert first.result == {"task_id": "task-1"}
    assert second.result == {"task_id": "task-2"}


def test_finished_follows_progress_and_clears_busy_first() -> None:
    """Progress precedes one ``task.finished``, written after busy state is cleared."""
    # Arrange
    sink = BusyProbeWriter()
    manager = TaskManager(TaskRunner(InlineExecutor()), MessageWriter(sink))
    sink.manager = manager

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Report two items, then return a result."""
        progress.start(2, label="Loading")
        progress.advance(1)
        progress.advance(1)
        progress.finish()
        return {"count": 2}

    # Act
    manager.begin(operation).start()

    # Assert
    methods = [m["method"] for m in sink.messages]
    assert methods == ["task.progress"] * 3 + ["task.finished"]
    assert sink.busy_at_write == [True, True, True, False]
    assert sink.messages[-1]["params"] == {
        "task_id": "task-1",
        "outcome": "succeeded",
        "result": {"count": 2},
    }
    assert manager.is_busy is False


def test_progress_fraction_known_total() -> None:
    """With a known total each notification carries completed / total and the label."""
    # Arrange
    sink = RecordingWriter()
    reporter = NotificationProgressReporter("task-1", MessageWriter(sink))

    # Act
    reporter.start(4, label="Parsing")
    # Advance one item at a time; each step changes the integer percentage.
    for _ in range(4):
        reporter.advance(1)
    reporter.finish()

    # Assert
    progress = params_of(sink, "task.progress")
    assert [p["fraction"] for p in progress] == [0.0, 0.25, 0.5, 0.75, 1.0]
    assert {p["message"] for p in progress} == {"Parsing"}
    assert {p["task_id"] for p in progress} == {"task-1"}


def test_progress_fraction_unknown_total_is_null() -> None:
    """With an unknown total only ``start`` emits, with ``fraction`` ``None``."""
    # Arrange
    sink = RecordingWriter()
    reporter = NotificationProgressReporter("task-3", MessageWriter(sink))

    # Act
    reporter.start(None, label="Reading")
    reporter.advance(5)
    reporter.advance(5)
    reporter.finish()

    # Assert
    assert params_of(sink, "task.progress") == [
        {"task_id": "task-3", "fraction": None, "message": "Reading"}
    ]


def test_progress_fraction_clamped_to_one() -> None:
    """Completed above total gives ``fraction`` 1.0; an empty total is complete."""
    # Arrange
    sink = RecordingWriter()
    reporter = NotificationProgressReporter("task-1", MessageWriter(sink))
    empty_sink = RecordingWriter()
    empty = NotificationProgressReporter("task-2", MessageWriter(empty_sink))

    # Act
    reporter.start(2, label="Matching")
    reporter.advance(5)
    empty.start(0, label="Nothing")

    # Assert
    assert [p["fraction"] for p in params_of(sink, "task.progress")] == [0.0, 1.0]
    assert [p["fraction"] for p in params_of(empty_sink, "task.progress")] == [1.0]


def test_progress_emits_only_on_percentage_change() -> None:
    """Per-item advances emit only when the integer percentage changes."""
    # Arrange
    sink = RecordingWriter()
    reporter = NotificationProgressReporter("task-1", MessageWriter(sink))

    # Act
    reporter.start(1000, label="Parsing")
    # Advance 25 single items: the percentage changes at items 10 and 20 only.
    for _ in range(25):
        reporter.advance(1)

    # Assert
    fractions = [p["fraction"] for p in params_of(sink, "task.progress")]
    assert fractions == [0.0, 0.01, 0.02]


def test_cancel_unknown_task_returns_32005() -> None:
    """Cancelling an identifier that was never started raises -32005."""
    # Arrange
    manager, _ = make_manager()

    # Act / Assert
    with pytest.raises(RpcError) as caught:
        manager.cancel("task-9")
    assert caught.value.code == -32005
    assert caught.value.message == "task_not_found"
    assert caught.value.data == {"task_id": "task-9"}


def test_cancel_finished_task_returns_32005() -> None:
    """Cancelling a task whose ``task.finished`` was written raises -32005."""
    # Arrange
    manager, sink = make_manager()
    deferred = manager.begin(returning({"ok": True}))
    deferred.start()
    assert params_of(sink, "task.finished")[0]["outcome"] == "succeeded"

    # Act / Assert
    with pytest.raises(RpcError) as caught:
        manager.cancel("task-1")
    assert caught.value.code == -32005


def test_deferred_cancel_after_finish_is_a_no_op() -> None:
    """A cancel accepted before the task finished does nothing once it has finished."""
    # Arrange
    executor = QueuedExecutor()
    manager, sink = make_manager(executor)
    manager.begin(returning({"ok": True})).start()
    cancel = manager.cancel("task-1")
    executor.run_next()

    # Act
    cancel.start()

    # Assert
    assert cancel.result == {"task_id": "task-1", "cancel_requested": True}
    assert [p["outcome"] for p in params_of(sink, "task.finished")] == ["succeeded"]


def test_cancel_pending_task_finishes_cancelled() -> None:
    """A task cancelled before it starts finishes ``cancelled`` with -32006 and never runs."""
    # Arrange
    executor = QueuedExecutor()
    manager, sink = make_manager(executor)
    manager.begin(returning({"ok": True})).start()
    busy_while_pending = manager.is_busy

    # Act
    manager.cancel("task-1").start()
    ran = executor.run_next()

    # Assert
    assert busy_while_pending is True
    assert ran is False
    assert manager.is_busy is False
    assert params_of(sink, "task.finished") == [
        {
            "task_id": "task-1",
            "outcome": "cancelled",
            "error": {"code": -32006, "message": "task_cancelled"},
        }
    ]


def test_cancel_inside_inline_operation_finishes_cancelled() -> None:
    """A cancel issued from inside an inline operation stops it at its next check."""
    # Arrange
    manager, sink = make_manager()

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Cancel this task, then reach a check point."""
        manager.cancel("task-1").start()
        check_cancelled(token)
        return {"unreachable": True}

    # Act
    manager.begin(operation).start()

    # Assert
    finished = params_of(sink, "task.finished")
    assert len(finished) == 1
    assert finished[0]["outcome"] == "cancelled"
    assert finished[0]["error"]["code"] == -32006


def test_cancel_all_cancels_registered_tasks() -> None:
    """``cancel_all`` finishes every registered task as cancelled."""
    # Arrange
    executor = QueuedExecutor()
    manager, sink = make_manager(executor)
    manager.begin(returning({})).start()

    # Act
    manager.cancel_all()

    # Assert
    assert manager.is_busy is False
    assert [p["outcome"] for p in params_of(sink, "task.finished")] == ["cancelled"]


def pipeline_error(step: str, cause: BaseException | None) -> PipelineStepError:
    """Return a ``PipelineStepError`` of ``step`` chained to ``cause``."""
    error = PipelineStepError(f"step {step!r} failed", step_name=step)
    error.__cause__ = cause
    return error


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (
            RpcError(-32004, data={"stats": {}}),
            {"code": -32004, "message": "input_parse_error", "data": {"stats": {}}},
        ),
        (
            pipeline_error("write", OSError("disk full")),
            {
                "code": -32003,
                "message": "io_error",
                "data": {"detail": "disk full", "step": "write"},
            },
        ),
        (
            pipeline_error("load", ValueError("bad")),
            {
                "code": -32004,
                "message": "input_parse_error",
                "data": {"detail": "bad", "step": "load"},
            },
        ),
        (
            pipeline_error("write", TypeError("bad record")),
            {
                "code": -32603,
                "message": "internal error",
                "data": {"exception_type": "TypeError"},
            },
        ),
        (
            pipeline_error("filter_payees", None),
            {
                "code": -32603,
                "message": "internal error",
                "data": {"exception_type": "PipelineStepError"},
            },
        ),
        (
            FileNotFoundError("missing.qif"),
            {"code": -32003, "message": "io_error", "data": {"detail": "missing.qif"}},
        ),
        (
            KeyError("x"),
            {
                "code": -32603,
                "message": "internal error",
                "data": {"exception_type": "KeyError"},
            },
        ),
        (
            None,
            {
                "code": -32603,
                "message": "internal error",
                "data": {"exception_type": "RuntimeError"},
            },
        ),
    ],
    ids=[
        "rpc-error",
        "pipeline-oserror",
        "pipeline-load",
        "pipeline-other-step",
        "pipeline-no-cause",
        "oserror",
        "unexpected",
        "no-exception",
    ],
)
def test_outcome_error_mapping(
    error: BaseException | None, expected: JsonObject
) -> None:
    """Each SD8 row maps a failed outcome's exception to its D4 error object."""
    # Arrange
    outcome: TaskOutcome[JsonObject] = TaskOutcome(status="failed", error=error)

    # Act
    params = finished_params("task-4", outcome)

    # Assert
    assert params == {"task_id": "task-4", "outcome": "failed", "error": expected}
