"""Run cancellable operations on an injected executor and report their outcome.

This module is the foundation for running loads and matching off a caller's
request loop (the planned Python sidecar of the replacement GUI). It has no
production caller yet and does not marshal anything onto a GUI thread; the
caller's event loop is responsible for that.

Contents:
    - ``TaskStatus`` and ``TaskOutcome``: the terminal state of a task.
    - ``TaskHandle``: cancellation, completion checks, outcome, and callbacks.
    - ``InlineExecutor``: runs each callable synchronously inside ``submit``.
    - ``TaskRunner``: submits ``operation(progress, token)`` to an executor.
    - ``create_thread_pool_runner``: a ``TaskRunner`` over a ``ThreadPoolExecutor``.

State model: ``pending`` to ``running`` to one of ``succeeded``, ``failed``, or
``cancelled``; ``pending`` to ``cancelled`` when cancellation precedes the
start. No executor, thread, or token is created at import time.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import Executor, Future, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Literal

from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    OperationCancelledError,
    ProgressReporter,
)

type TaskStatus = Literal["succeeded", "failed", "cancelled"]

# Prefix of the worker thread names created by ``create_thread_pool_runner``.
_THREAD_NAME_PREFIX = "quicken_helper_task"


@dataclass(frozen=True)
class TaskOutcome[T]:
    """Terminal result of one task.

    Attributes:
        status: ``"succeeded"`` when the operation returned, ``"failed"`` when it
            raised an exception other than ``OperationCancelledError``, and
            ``"cancelled"`` when it raised ``OperationCancelledError`` or was
            cancelled before it started.
        value: The operation's return value for ``"succeeded"``; otherwise
            ``None``.
        error: The original exception object for ``"failed"`` (identity is
            preserved); otherwise ``None``.
    """

    status: TaskStatus
    value: T | None = None
    error: BaseException | None = None


def _outcome_of[T](future: Future[T]) -> TaskOutcome[T]:
    """Map a completed future to its ``TaskOutcome``.

    Args:
        future: A future that is done (completed or cancelled).

    Returns:
        TaskOutcome[T]: ``cancelled`` for a cancelled future or an
        ``OperationCancelledError``; ``failed`` with the same exception object
        for any other exception; ``succeeded`` with the result otherwise.
    """
    # A future cancelled before it started holds no result or exception, so it
    # is decided first; ``exception()`` on it would raise ``CancelledError``.
    if future.cancelled():
        return TaskOutcome(status="cancelled")
    error = future.exception()
    # Cooperative cancellation surfaces as an exception and is reported as a
    # cancellation, not a failure; every other exception is a failure.
    if isinstance(error, OperationCancelledError):
        return TaskOutcome(status="cancelled")
    if error is not None:
        return TaskOutcome(status="failed", error=error)
    return TaskOutcome(status="succeeded", value=future.result())


class TaskHandle[T]:
    """Handle of one submitted task: cancellation, completion, and outcome.

    Purpose:
        Give the caller control over a task submitted through ``TaskRunner``
        without exposing the underlying ``Future``.

    Usage:
        Obtain a handle from ``TaskRunner.submit``; call ``cancel()`` to request
        cancellation, ``done()`` to poll, ``outcome()`` to read the result of a
        done task, and ``add_done_callback`` to be notified once.

    Invariants:
        ``outcome()`` never blocks; the outcome of a done task never changes.

    Attributes:
        _future: The executor future of the task.
        _token: The cancellation token passed to the operation.
    """

    def __init__(self, future: Future[T], token: CancellationToken) -> None:
        """Wrap ``future`` and the ``token`` passed to its operation.

        Args:
            future: The future returned by the executor.
            token: The token the operation observes.

        Returns:
            None.
        """
        self._future = future
        self._token = token

    def cancel(self) -> None:
        """Request cancellation of the task.

        Sets the token and calls ``future.cancel()``. Before the operation
        starts, the future is cancelled and the outcome is ``cancelled``. While
        the operation runs, ``future.cancel()`` has no effect and the operation
        observes the token at its next check point; an operation that returns
        without reaching another check yields ``succeeded``. After completion
        the outcome does not change.

        Returns:
            None.
        """
        self._token.cancel()
        self._future.cancel()

    def done(self) -> bool:
        """Return whether the task has completed or been cancelled.

        Returns:
            bool: ``True`` once the future is done.
        """
        return self._future.done()

    def outcome(self) -> TaskOutcome[T]:
        """Return the task's outcome without blocking.

        Returns:
            TaskOutcome[T]: The terminal outcome of a done task.

        Raises:
            RuntimeError: When the task is not done.
        """
        if not self._future.done():
            raise RuntimeError("task is not done; its outcome is not available")
        return _outcome_of(self._future)

    def add_done_callback(self, callback: Callable[[TaskOutcome[T]], object]) -> None:
        """Call ``callback`` once with the task's outcome.

        When the task is already done, ``callback`` runs immediately on the
        calling thread. Otherwise it runs on the thread that completes the
        future: the worker thread under a thread-pool runner, or the thread
        that calls ``cancel()`` for a task cancelled before it started. This
        wraps ``Future.add_done_callback``, so an exception raised by
        ``callback`` is handled as ``concurrent.futures.Future`` handles it:
        the standard library logs it and does not propagate it.

        Args:
            callback: Receiver of the ``TaskOutcome``; its return value is
                ignored.

        Returns:
            None.
        """

        def relay(future: Future[T]) -> None:
            """Convert the completed future to an outcome and pass it on.

            Args:
                future: The completed future of this task.

            Returns:
                None.
            """
            callback(_outcome_of(future))

        self._future.add_done_callback(relay)


class InlineExecutor(Executor):
    """Executor that runs each callable synchronously inside ``submit``.

    Purpose:
        Run tasks deterministically on the calling thread, for callers without
        a worker thread and for tests.

    Usage:
        ``TaskRunner(InlineExecutor())``; every task is done when ``submit``
        returns. ``shutdown`` is the inherited no-op.
    """

    def submit[**P, T](
        self, fn: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs
    ) -> Future[T]:
        """Run ``fn(*args, **kwargs)`` now and return its completed future.

        The steps follow ``concurrent.futures.thread._WorkItem.run``: the future
        is moved to running, the callable runs, and its result or exception is
        stored. The handler is the executor boundary and catches
        ``BaseException``, as the standard-library worker does, so every
        exception raised by ``fn`` is stored in the future and none propagates
        from ``submit``.

        Args:
            fn: The callable to run.
            *args: Positional arguments for ``fn``.
            **kwargs: Keyword arguments for ``fn``.

        Returns:
            Future[T]: A done future holding the result or the exception.
        """
        future: Future[T] = Future()
        # A new future is pending and cannot have been cancelled, so the move
        # to running always succeeds.
        future.set_running_or_notify_cancel()
        try:
            result = fn(*args, **kwargs)
        except BaseException as exc:
            future.set_exception(exc)
        else:
            future.set_result(result)
        return future


class TaskRunner:
    """Submit cancellable, progress-reporting operations to an executor.

    Purpose:
        Run ``operation(progress, token)`` on an injected
        ``concurrent.futures.Executor`` and hand back a ``TaskHandle``.

    Responsibilities:
        Creates a token when none is supplied and wraps the future. It does
        not marshal reporter calls or outcomes onto any event loop and holds no
        lock.

    Thread safety:
        The operation and its reporter run on the executor's thread (a worker
        thread under ``create_thread_pool_runner``). A reporter must be
        thread-safe or marshal its calls; a session object passed into an
        operation must be owned by at most one in-flight task.

    Attributes:
        _executor: The injected executor.
    """

    def __init__(self, executor: Executor) -> None:
        """Hold ``executor`` for later submissions.

        Args:
            executor: The executor that runs submitted operations.

        Returns:
            None.
        """
        self._executor = executor

    def submit[T](
        self,
        operation: Callable[[ProgressReporter, CancellationToken], T],
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> TaskHandle[T]:
        """Submit ``operation(progress, token)`` and return its handle.

        Args:
            operation: The callable to run; it receives the reporter and the
                token and should check the token at its check points.
            progress: Reporter passed to ``operation``.
            cancellation: Token passed to ``operation``; a new uncancelled
                ``CancellationToken`` is created when omitted.

        Returns:
            TaskHandle[T]: The handle of the submitted task.
        """
        token = cancellation if cancellation is not None else CancellationToken()
        future = self._executor.submit(operation, progress, token)
        return TaskHandle(future, token)

    def shutdown(self) -> None:
        """Shut down the injected executor with its default arguments.

        Returns:
            None.
        """
        self._executor.shutdown()


def create_thread_pool_runner(*, max_workers: int = 1) -> TaskRunner:
    """Return a ``TaskRunner`` over a new ``ThreadPoolExecutor``.

    The executor is created inside this function, never at import; it starts
    no thread until the first submission.

    Args:
        max_workers: Maximum number of worker threads.

    Returns:
        TaskRunner: A runner over the new thread pool.

    Raises:
        ValueError: When ``max_workers`` is below 1 (raised by
            ``ThreadPoolExecutor``).
    """
    executor = ThreadPoolExecutor(
        max_workers=max_workers, thread_name_prefix=_THREAD_NAME_PREFIX
    )
    return TaskRunner(executor)
