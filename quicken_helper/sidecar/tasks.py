"""Long-running task model of the sidecar: registry, progress, and outcomes.

Spec ``### Task model`` and SD4 to SD6, SD8:

- At most one task is registered at a time; the dispatcher rejects a second
  long-running request with -32007 while ``TaskManager.is_busy`` is true.
- A long-running handler returns ``TaskManager.begin(operation)``, a
  ``DeferredStart`` whose ``result`` is ``{"task_id": ...}``. The dispatcher
  writes that response first and then calls ``start()``, so the response
  precedes every notification of the task under any executor (SD4).
- ``start()`` creates the ``CancellationToken`` and registers the task before
  ``TaskRunner.submit``, so a ``task.cancel`` sent from inside an inline
  operation finds the task and sets its token.
- The done callback removes the task from the registry (clearing busy state)
  and then writes the single ``task.finished`` notification.
- ``NotificationProgressReporter`` turns ``ProgressReporter`` calls into
  ``task.progress`` notifications (SD6).
- ``finished_params`` maps a ``TaskOutcome`` to the notification params, with
  the SD8 mapping of exceptions to D4 error objects.

No lock, token, or executor is created at import time.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass

from quicken_helper.controllers.pipeline import PipelineStepError
from quicken_helper.controllers.task_runner import TaskHandle, TaskOutcome, TaskRunner
from quicken_helper.sidecar.framing import (
    INPUT_PARSE_ERROR,
    INTERNAL_ERROR,
    IO_ERROR,
    TASK_CANCELLED,
    TASK_NOT_FOUND,
    JsonObject,
    MessageWriter,
    RpcError,
    notification,
)
from quicken_helper.utilities.progress import CancellationToken, ProgressReporter

log = logging.getLogger(__name__)

# The callable a long-running handler runs; its return value is the
# ``task.finished`` result.
type TaskOperation = Callable[[ProgressReporter, CancellationToken], JsonObject]


@dataclass(frozen=True)
class DeferredStart:
    """A method result whose side effect starts only after the response is written.

    Attributes:
        result: The response result, written first by the dispatcher.
        start: Called by the dispatcher after the response is written.
    """

    result: JsonObject
    start: Callable[[], None]


class NotificationProgressReporter:
    """``ProgressReporter`` that emits ``task.progress`` notifications (SD6).

    Purpose:
        Report the progress of one task to the client without reading a clock.

    Flow:
        ``start`` emits once (``fraction`` 0.0, or ``None`` for an unknown
        total); ``advance`` emits only when the integer percentage changes;
        ``finish`` emits nothing, so no progress follows ``task.finished``.

    Thread safety:
        Called on the operation's thread; the shared ``MessageWriter`` is
        locked, and the reporter's own state is used by that thread only.

    Attributes:
        _task_id: The task the notifications belong to.
        _writer: The message writer.
        _label: The label given to ``start``, sent as ``message``.
        _total: The item count, or ``None`` when unknown.
        _completed: Items completed since ``start``.
        _last_percent: The integer percentage of the last emission.
    """

    def __init__(self, task_id: str, writer: MessageWriter) -> None:
        """Create a reporter for ``task_id`` that writes through ``writer``.

        Args:
            task_id: The task identifier.
            writer: The message writer.

        Returns:
            None.
        """
        self._task_id = task_id
        self._writer = writer
        self._label = ""
        self._total: int | None = None
        self._completed = 0
        self._last_percent: int | None = None

    def start(self, total: int | None, *, label: str = "") -> None:
        """Begin a run and emit the first notification.

        Args:
            total: The item count, or ``None`` when unknown.
            label: The text sent as ``message``.

        Returns:
            None.
        """
        self._label = label
        self._total = total
        self._completed = 0
        self._emit()

    def advance(self, count: int = 1) -> None:
        """Add ``count`` completed items; emit when the integer percentage changes.

        Args:
            count: Items completed since the last call.

        Returns:
            None.
        """
        self._completed += count
        # An unknown total has no percentage, so it emits on ``start`` only.
        if self._total is None:
            return
        if self._percent() != self._last_percent:
            self._emit()

    def finish(self) -> None:
        """End the run without a notification.

        Returns:
            None.
        """

    def _fraction(self) -> float | None:
        """Return completed / total clamped to 0..1, ``1.0`` for an empty total, or ``None``.

        Returns:
            float | None: The fraction, or ``None`` when the total is unknown.
        """
        # Decide by total: unknown has no fraction, and an empty run is complete.
        if self._total is None:
            return None
        if self._total <= 0:
            return 1.0
        return min(max(self._completed / self._total, 0.0), 1.0)

    def _percent(self) -> int | None:
        """Return the integer percentage of the current fraction, or ``None``."""
        fraction = self._fraction()
        return None if fraction is None else int(fraction * 100)

    def _emit(self) -> None:
        """Write one ``task.progress`` notification and remember its percentage.

        Returns:
            None.
        """
        self._last_percent = self._percent()
        params: JsonObject = {
            "task_id": self._task_id,
            "fraction": self._fraction(),
            "message": self._label,
        }
        self._writer.write(notification("task.progress", params))


def error_for_exception(error: BaseException) -> RpcError:
    """Return the D4 error of a failed task's exception (SD8).

    Mapping, in order: an ``RpcError`` is used as raised; a
    ``PipelineStepError`` with an ``OSError`` cause is -32003, and one from
    the ``load`` step with any other cause is -32004; an ``OSError`` is
    -32003; anything else is -32603 with ``data.exception_type`` and its
    traceback logged to standard error.

    Args:
        error: The exception the operation raised.

    Returns:
        RpcError: The error to report in ``task.finished``.
    """
    # Errors raised deliberately by handlers already carry their D4 code.
    if isinstance(error, RpcError):
        return error
    unexpected: BaseException = error
    # A pipeline failure is classified by its original exception and step.
    if isinstance(error, PipelineStepError):
        cause = error.__cause__
        if isinstance(cause, OSError):
            return RpcError(
                IO_ERROR, data={"detail": str(cause), "step": error.step_name}
            )
        if error.step_name == "load":
            return RpcError(
                INPUT_PARSE_ERROR, data={"detail": str(cause), "step": error.step_name}
            )
        unexpected = cause if cause is not None else error
    elif isinstance(error, OSError):
        return RpcError(IO_ERROR, data={"detail": str(error)})
    log.error("Task failed with an unexpected exception", exc_info=error)
    return RpcError(INTERNAL_ERROR, data={"exception_type": type(unexpected).__name__})


def finished_params(task_id: str, outcome: TaskOutcome[JsonObject]) -> JsonObject:
    """Return the ``task.finished`` params of one outcome.

    Args:
        task_id: The task identifier.
        outcome: The task's terminal outcome.

    Returns:
        JsonObject: ``{"task_id", "outcome"}`` plus ``result`` for a success
        or ``error`` (a D4 error object) for a failure or cancellation.
    """
    params: JsonObject = {"task_id": task_id, "outcome": outcome.status}
    # Routing table: succeeded carries the result; cancelled carries -32006;
    # failed carries the SD8 mapping of its exception.
    if outcome.status == "succeeded":
        params["result"] = outcome.value
    elif outcome.status == "cancelled":
        params["error"] = RpcError(TASK_CANCELLED).to_error_object()
    else:
        failure = outcome.error or RuntimeError("task failed without an exception")
        params["error"] = error_for_exception(failure).to_error_object()
    return params


@dataclass
class _Task:
    """One registered task: identifier, token, and handle once submitted."""

    task_id: str
    token: CancellationToken
    handle: TaskHandle[JsonObject] | None = None


class TaskManager:
    """Registry of the running long-running task and writer of its notifications.

    Purpose:
        Own task identifiers, busy state, cancellation, and the terminal
        ``task.finished`` notification for every task the sidecar starts.

    Usage:
        Handlers return ``begin(operation)``; the dispatcher writes the
        response and calls ``start()``. ``task.cancel`` uses ``cancel``;
        shutdown uses ``cancel_all``.

    Invariants:
        Identifiers are ``task-<n>`` with ``n`` counting from 1 per manager
        (SD5). A task is registered from ``start()`` until its done callback
        runs, which removes it before writing ``task.finished``.

    Thread safety:
        The registry is guarded by a lock; the done callback may run on a
        worker thread. No lock is held while a handle is cancelled, because a
        pending cancel runs the done callback on the cancelling thread.

    Attributes:
        _runner: The task runner.
        _writer: The message writer.
        _lock: Guards ``_tasks`` and ``_next_number``.
        _next_number: Number of the next identifier.
        _tasks: Registered tasks by identifier.
    """

    def __init__(self, runner: TaskRunner, writer: MessageWriter) -> None:
        """Create an empty registry over ``runner`` and ``writer``.

        Args:
            runner: Runs the task operations.
            writer: Writes the task notifications.

        Returns:
            None.
        """
        self._runner = runner
        self._writer = writer
        self._lock = threading.Lock()
        self._next_number = 1
        self._tasks: dict[str, _Task] = {}

    @property
    def is_busy(self) -> bool:
        """Return whether a task is registered (D4 -32007 applies)."""
        with self._lock:
            return bool(self._tasks)

    def begin(self, operation: TaskOperation) -> DeferredStart:
        """Allocate a task identifier and return the deferred start of ``operation``.

        Args:
            operation: The task body; it receives the progress reporter and the
                cancellation token, and returns the ``task.finished`` result.

        Returns:
            DeferredStart: ``result`` is ``{"task_id": ...}``; ``start`` registers
            and submits the task.
        """
        with self._lock:
            task_id = f"task-{self._next_number}"
            self._next_number += 1

        def start() -> None:
            """Register and submit the task after its response was written."""
            self._start(task_id, operation)

        return DeferredStart({"task_id": task_id}, start)

    def _start(self, task_id: str, operation: TaskOperation) -> None:
        """Register ``task_id``, submit ``operation``, and attach the done callback.

        Args:
            task_id: The allocated identifier.
            operation: The task body.

        Returns:
            None.

        Side effects:
            Registers the task (busy state) before submission; under an inline
            executor the operation runs and the done callback writes
            ``task.finished`` before this method returns.
        """
        task = _Task(task_id, CancellationToken())
        with self._lock:
            self._tasks[task_id] = task
        reporter = NotificationProgressReporter(task_id, self._writer)
        handle = self._runner.submit(
            operation, progress=reporter, cancellation=task.token
        )
        with self._lock:
            task.handle = handle

        def on_done(outcome: TaskOutcome[JsonObject]) -> None:
            """Clear the registry entry, then write ``task.finished``."""
            with self._lock:
                self._tasks.pop(task_id, None)
            self._writer.write(
                notification("task.finished", finished_params(task_id, outcome))
            )

        handle.add_done_callback(on_done)

    def cancel(self, task_id: str) -> DeferredStart:
        """Return the deferred cancellation of a registered task.

        The response ``{"task_id", "cancel_requested": true}`` is written first;
        ``start()`` then sets the token and cancels the future, and the outcome
        is reported by ``task.finished``.

        Args:
            task_id: The identifier to cancel.

        Returns:
            DeferredStart: The response result and the cancellation.

        Raises:
            RpcError: -32005 when ``task_id`` is unknown or already finished.
        """
        with self._lock:
            registered = task_id in self._tasks
        if not registered:
            raise RpcError(TASK_NOT_FOUND, data={"task_id": task_id})

        def start() -> None:
            """Cancel the task unless it finished after the check."""
            self._cancel_registered(task_id)

        return DeferredStart({"task_id": task_id, "cancel_requested": True}, start)

    def cancel_all(self) -> None:
        """Cancel every registered task (used at shutdown and end of input).

        Returns:
            None.
        """
        with self._lock:
            task_ids = list(self._tasks)
        # Cancel each task outside the lock; a pending cancel finishes it here.
        for task_id in task_ids:
            self._cancel_registered(task_id)

    def _cancel_registered(self, task_id: str) -> None:
        """Set the token of ``task_id`` and cancel its handle, if still registered.

        Args:
            task_id: The identifier to cancel.

        Returns:
            None.
        """
        with self._lock:
            task = self._tasks.get(task_id)
        # A task that finished since the request needs no cancellation.
        if task is None:
            return
        task.token.cancel()
        # The handle is absent while ``submit`` is still running the operation
        # inline; the token alone stops it at its next check point.
        if task.handle is not None:
            task.handle.cancel()
