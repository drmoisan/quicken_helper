"""Tests for ``quicken_helper.controllers.task_runner``.

The runner is exercised through the production ``InlineExecutor`` (every task is
done when ``submit`` returns) and through ``ManualExecutor``, a test double that
queues work until ``run_next()`` runs it in the order of
``concurrent.futures.thread._WorkItem.run``. The thread-pool factory is only
constructed and shut down; no work is submitted to it, so no thread starts.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import Executor, Future, ThreadPoolExecutor

import pytest

from quicken_helper.controllers import task_runner
from quicken_helper.controllers.task_runner import (
    InlineExecutor,
    TaskHandle,
    TaskOutcome,
    TaskRunner,
    create_thread_pool_runner,
)
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)

type Event = tuple[object, ...]


class RecordingReporter:
    """Progress reporter that records one ordered event list.

    Events are ``("start", total, label)``, ``("advance", count)``, and
    ``("finish",)``. When ``cancel_on_advance`` is set, the reporter cancels the
    given token after the k-th ``advance`` call.
    """

    def __init__(
        self, cancel_on_advance: tuple[int, CancellationToken] | None = None
    ) -> None:
        """Create an empty recorder.

        Args:
            cancel_on_advance: Optional ``(k, token)``: cancel ``token`` after
                the k-th ``advance``.
        """
        self.events: list[Event] = []
        self._cancel_on_advance = cancel_on_advance
        self._advances = 0

    def start(self, total: int | None, *, label: str = "") -> None:
        """Record the start event.

        Args:
            total: Item count or ``None``.
            label: Operation name.
        """
        self.events.append(("start", total, label))

    def advance(self, count: int = 1) -> None:
        """Record an advance event and cancel the token after the k-th call.

        Args:
            count: Items completed.
        """
        self.events.append(("advance", count))
        self._advances += 1
        # Cancel exactly once, after the configured number of advances.
        if (
            self._cancel_on_advance is not None
            and self._advances == self._cancel_on_advance[0]
        ):
            self._cancel_on_advance[1].cancel()

    def finish(self) -> None:
        """Record the finish event."""
        self.events.append(("finish",))


class ManualExecutor(Executor):
    """Executor double that queues work and runs it only on ``run_next()``.

    Each queued work item follows ``concurrent.futures.thread._WorkItem.run``:
    ``set_running_or_notify_cancel()`` (skipping a cancelled future), the call,
    then ``set_result`` or ``set_exception``. ``shutdown`` calls are recorded.
    """

    def __init__(self) -> None:
        """Create an executor with an empty queue and no recorded shutdown."""
        self.queue: list[Callable[[], None]] = []
        self.shutdown_calls: list[tuple[bool, bool]] = []

    def submit[**P, T](
        self, fn: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs
    ) -> Future[T]:
        """Queue ``fn(*args, **kwargs)`` and return its pending future.

        Args:
            fn: The callable to queue.
            *args: Positional arguments for ``fn``.
            **kwargs: Keyword arguments for ``fn``.

        Returns:
            Future[T]: The pending future of the queued work.
        """
        future: Future[T] = Future()

        def work_item() -> None:
            """Run the queued callable unless its future was cancelled."""
            # A future cancelled before it started is skipped, as the standard
            # library worker skips it.
            if not future.set_running_or_notify_cancel():
                return
            try:
                result = fn(*args, **kwargs)
            except BaseException as exc:
                future.set_exception(exc)
            else:
                future.set_result(result)

        self.queue.append(work_item)
        return future

    def run_next(self) -> None:
        """Run the oldest queued work item."""
        self.queue.pop(0)()

    def shutdown(self, wait: bool = True, *, cancel_futures: bool = False) -> None:
        """Record the shutdown arguments.

        Args:
            wait: Recorded ``wait`` argument.
            cancel_futures: Recorded ``cancel_futures`` argument.
        """
        self.shutdown_calls.append((wait, cancel_futures))


def _return_value(value: int) -> Callable[[ProgressReporter, CancellationToken], int]:
    """Return an operation that returns ``value``.

    Args:
        value: The value the operation returns.

    Returns:
        Callable: The operation.
    """

    def operation(progress: ProgressReporter, token: CancellationToken) -> int:
        """Return the configured value."""
        return value

    return operation


def test_submit_returns_succeeded_outcome() -> None:
    """A returning operation yields ``succeeded`` with its value and no error."""
    # Arrange
    runner = TaskRunner(InlineExecutor())

    # Act
    handle = runner.submit(_return_value(42))

    # Assert
    assert handle.done() is True
    assert handle.outcome() == TaskOutcome(status="succeeded", value=42, error=None)


def test_raised_error_yields_failed_with_same_object() -> None:
    """A non-cancellation exception yields ``failed`` with the same exception object."""
    # Arrange
    error = ValueError("bad input")

    def operation(progress: ProgressReporter, token: CancellationToken) -> int:
        """Raise the prepared error."""
        raise error

    runner = TaskRunner(InlineExecutor())

    # Act
    outcome = runner.submit(operation).outcome()

    # Assert
    assert outcome.status == "failed"
    assert outcome.value is None
    assert outcome.error is error


def test_cancellation_during_run_yields_cancelled() -> None:
    """A token cancelled by the reporter mid-run yields ``cancelled`` and one ``finish``."""
    # Arrange: the reporter cancels the token after the second item.
    token = CancellationToken()
    reporter = RecordingReporter(cancel_on_advance=(2, token))

    def operation(progress: ProgressReporter, token: CancellationToken) -> int:
        """Process five items under the hook shape, checking before each."""
        progress.start(5, label="items")
        try:
            # Check the token before each item and report it afterwards.
            for _ in range(5):
                check_cancelled(token)
                progress.advance(1)
        finally:
            progress.finish()
        return 5

    runner = TaskRunner(InlineExecutor())

    # Act
    outcome = runner.submit(operation, progress=reporter, cancellation=token).outcome()

    # Assert
    assert outcome == TaskOutcome(status="cancelled", value=None, error=None)
    assert reporter.events == [
        ("start", 5, "items"),
        ("advance", 1),
        ("advance", 1),
        ("finish",),
    ]


def test_cancel_before_start_never_runs_operation() -> None:
    """``cancel()`` on a pending task cancels it; running the queue skips the operation."""
    # Arrange
    calls: list[int] = []

    def operation(progress: ProgressReporter, token: CancellationToken) -> int:
        """Record that the operation ran."""
        calls.append(1)
        return 1

    executor = ManualExecutor()
    runner = TaskRunner(executor)
    token = CancellationToken()
    handle = runner.submit(operation, cancellation=token)

    # Act
    handle.cancel()
    done_before_run = handle.done()
    outcome = handle.outcome()
    executor.run_next()

    # Assert
    assert token.is_cancelled is True
    assert done_before_run is True
    assert outcome == TaskOutcome(status="cancelled", value=None, error=None)
    assert calls == [], "a task cancelled before start must not run"
    assert handle.outcome() == outcome


def test_outcome_on_pending_task_raises_runtime_error() -> None:
    """``outcome()`` on a pending task raises ``RuntimeError`` without blocking."""
    # Arrange
    runner = TaskRunner(ManualExecutor())
    handle = runner.submit(_return_value(1))

    # Act / Assert
    assert handle.done() is False
    with pytest.raises(RuntimeError, match="not done"):
        handle.outcome()


def test_cancel_after_completion_keeps_outcome() -> None:
    """``cancel()`` after completion leaves the ``succeeded`` outcome unchanged."""
    # Arrange
    token = CancellationToken()
    handle = TaskRunner(InlineExecutor()).submit(_return_value(3), cancellation=token)

    # Act
    handle.cancel()

    # Assert
    assert handle.done() is True
    assert handle.outcome() == TaskOutcome(status="succeeded", value=3, error=None)


def test_operation_returning_after_cancel_without_check_succeeds() -> None:
    """A cancel while running has no effect on an operation that never checks again."""
    # Arrange: the operation cancels its own handle while it runs.
    holder: list[TaskHandle[str]] = []

    def operation(progress: ProgressReporter, token: CancellationToken) -> str:
        """Cancel the running task, then return without checking the token."""
        holder[0].cancel()
        return "done"

    executor = ManualExecutor()
    token = CancellationToken()
    holder.append(TaskRunner(executor).submit(operation, cancellation=token))

    # Act
    executor.run_next()

    # Assert
    assert token.is_cancelled is True
    assert holder[0].outcome() == TaskOutcome(
        status="succeeded", value="done", error=None
    )


def test_callback_registered_before_completion_runs_once() -> None:
    """A callback registered on a pending task runs once when the task completes."""
    # Arrange
    executor = ManualExecutor()
    handle = TaskRunner(executor).submit(_return_value(7))
    received: list[TaskOutcome[int]] = []
    handle.add_done_callback(received.append)
    before_run = list(received)

    # Act
    executor.run_next()

    # Assert
    assert before_run == []
    assert received == [TaskOutcome(status="succeeded", value=7, error=None)]


def test_callback_registered_after_completion_runs_immediately() -> None:
    """A callback registered on a done task runs once, immediately."""
    # Arrange
    handle = TaskRunner(InlineExecutor()).submit(_return_value(9))
    received: list[TaskOutcome[int]] = []

    # Act
    handle.add_done_callback(received.append)

    # Assert
    assert received == [TaskOutcome(status="succeeded", value=9, error=None)]


def test_supplied_token_is_passed_through() -> None:
    """A supplied token reaches the operation as the same object."""
    # Arrange
    seen: list[CancellationToken] = []

    def operation(progress: ProgressReporter, token: CancellationToken) -> int:
        """Record the received token."""
        seen.append(token)
        return 0

    token = CancellationToken()

    # Act
    TaskRunner(InlineExecutor()).submit(operation, cancellation=token)

    # Assert
    assert len(seen) == 1
    assert seen[0] is token


def test_omitted_token_is_new_and_uncancelled() -> None:
    """Without a supplied token each task receives its own new, uncancelled token."""
    # Arrange
    seen: list[CancellationToken] = []

    def operation(progress: ProgressReporter, token: CancellationToken) -> int:
        """Record the received token."""
        seen.append(token)
        return 0

    runner = TaskRunner(InlineExecutor())

    # Act
    runner.submit(operation)
    runner.submit(operation)

    # Assert
    assert len(seen) == 2
    assert all(isinstance(t, CancellationToken) for t in seen)
    assert seen[0] is not seen[1]
    assert seen[0].is_cancelled is False
    assert seen[1].is_cancelled is False


@pytest.mark.parametrize("supplied", [True, False])
def test_progress_is_passed_to_operation(supplied: bool) -> None:
    """The supplied reporter, or ``NULL_PROGRESS`` by default, reaches the operation."""
    # Arrange
    seen: list[ProgressReporter] = []

    def operation(progress: ProgressReporter, token: CancellationToken) -> int:
        """Record the received reporter."""
        seen.append(progress)
        return 0

    runner = TaskRunner(InlineExecutor())
    reporter = RecordingReporter()

    # Act: submit with or without an explicit reporter.
    if supplied:
        runner.submit(operation, progress=reporter)
    else:
        runner.submit(operation)

    # Assert
    expected: ProgressReporter = reporter if supplied else NULL_PROGRESS
    assert len(seen) == 1
    assert seen[0] is expected
    assert reporter.events == []


def test_shutdown_delegates_to_executor() -> None:
    """``shutdown()`` calls the executor's ``shutdown`` once with its defaults."""
    # Arrange
    executor = ManualExecutor()
    runner = TaskRunner(executor)

    # Act
    runner.shutdown()

    # Assert
    assert executor.shutdown_calls == [(True, False)]


def test_thread_pool_factory_builds_thread_pool_executor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The factory builds a ``ThreadPoolExecutor`` with ``max_workers`` and shuts it down."""
    # Arrange: a recording subclass replaces the class on the runner module.
    instances: list[ThreadPoolExecutor] = []
    worker_counts: list[int | None] = []
    prefixes: list[str] = []
    shutdowns: list[bool] = []

    class RecordingPool(ThreadPoolExecutor):
        """Thread pool that records construction and shutdown."""

        def __init__(
            self, max_workers: int | None = None, thread_name_prefix: str = ""
        ) -> None:
            """Record the arguments and build the real pool.

            Args:
                max_workers: Worker count passed by the factory.
                thread_name_prefix: Thread name prefix passed by the factory.
            """
            super().__init__(
                max_workers=max_workers, thread_name_prefix=thread_name_prefix
            )
            instances.append(self)
            worker_counts.append(max_workers)
            prefixes.append(thread_name_prefix)

        def shutdown(self, wait: bool = True, *, cancel_futures: bool = False) -> None:
            """Record the call and shut the real pool down.

            Args:
                wait: Passed to the base class.
                cancel_futures: Passed to the base class.
            """
            shutdowns.append(wait)
            super().shutdown(wait, cancel_futures=cancel_futures)

    monkeypatch.setattr(task_runner, "ThreadPoolExecutor", RecordingPool)

    # Act
    runner = create_thread_pool_runner(max_workers=2)
    runner.shutdown()

    # Assert
    assert isinstance(runner, TaskRunner)
    assert len(instances) == 1
    assert isinstance(instances[0], ThreadPoolExecutor)
    assert worker_counts == [2]
    assert prefixes[0] != ""
    assert shutdowns == [True]


def test_thread_pool_factory_default_constructs_and_shuts_down() -> None:
    """The default factory call returns a runner that shuts down without work."""
    # Arrange / Act
    runner = create_thread_pool_runner()
    runner.shutdown()

    # Assert
    assert isinstance(runner, TaskRunner)


def test_thread_pool_factory_rejects_zero_workers() -> None:
    """``max_workers=0`` raises ``ValueError``."""
    # Act / Assert
    with pytest.raises(ValueError):
        create_thread_pool_runner(max_workers=0)
