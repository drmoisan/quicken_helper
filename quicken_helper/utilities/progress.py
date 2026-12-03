"""Toolkit-independent progress reporting and cooperative cancellation.

This module holds the primitives that long-running operations (QIF parsing,
Excel row loading, and automatic matching) use to report progress and to
observe a cancellation request, without depending on a GUI toolkit:

- ``ProgressReporter``: the output channel an operation reports to.
- ``NullProgressReporter`` and ``NULL_PROGRESS``: the stateless no-op default.
- ``CancellationToken``: the one-way input signal a caller sets to request
  cancellation.
- ``check_cancelled``: the helper an operation calls at each check point.
- ``OperationCancelledError``: raised when an operation observes cancellation.

The module uses only the standard library and creates no thread, executor, or
token at import time; ``NULL_PROGRESS`` is a stateless object.
"""

from __future__ import annotations

import threading
from typing import Protocol


class OperationCancelledError(Exception):
    """Raised when an operation observes a cancelled ``CancellationToken``.

    The error derives from ``Exception`` so that it travels through ordinary
    exception handling. Callers that convert errors into results (for example
    ``load_transactions_with_stats``) re-raise it explicitly so that a
    cancellation is not reported as a failure.
    """


class ProgressReporter(Protocol):
    """Receiver of progress calls from one operation run.

    Purpose:
        Decouple long-running operations from any display. An operation calls
        ``start`` once before its first item, ``advance`` once after each item,
        and ``finish`` exactly once on every exit path after ``start``.

    Contract:
        - ``start(total, label=...)`` is called once per run. ``total`` is the
          item count when known before the loop, otherwise ``None``; ``label``
          names the operation.
        - ``advance(count)`` is called after each processed item.
        - ``finish()`` is called once for each ``start``: on success, when the
          operation or the reporter raises, and on cancellation. It is never
          called without ``start``, and no call follows it.

    Thread safety:
        An operation calls its reporter on the thread that runs the operation,
        which is a worker thread under a thread-pool runner, and holds no lock
        while doing so. An implementation must therefore be thread-safe or must
        marshal each call to its own event loop. Reporters are called once per
        item; a reporter that forwards to a UI or a socket is responsible for
        its own throttling. Exceptions raised by a reporter are not caught by
        the operation and propagate like any other error.
    """

    def start(self, total: int | None, *, label: str = "") -> None:
        """Announce the start of an operation run.

        Args:
            total: Number of items when known before the loop, otherwise ``None``.
            label: Non-empty text naming the operation; its wording is not part
                of the contract.

        Returns:
            None.
        """
        ...

    def advance(self, count: int = 1) -> None:
        """Report that ``count`` further items have been processed.

        Args:
            count: Number of items completed since the last call.

        Returns:
            None.
        """
        ...

    def finish(self) -> None:
        """Report that the operation run has ended, whatever the outcome.

        Returns:
            None.
        """
        ...


class NullProgressReporter:
    """No-op ``ProgressReporter`` used when a caller supplies no reporter.

    The class holds no state, so one shared instance (``NULL_PROGRESS``) is safe
    to use from any number of threads at once. Every method accepts its
    arguments and returns ``None``.
    """

    def start(self, total: int | None, *, label: str = "") -> None:
        """Ignore the start of an operation run.

        Args:
            total: Item count or ``None``; ignored.
            label: Operation name; ignored.

        Returns:
            None.
        """

    def advance(self, count: int = 1) -> None:
        """Ignore progress on processed items.

        Args:
            count: Number of items completed; ignored.

        Returns:
            None.
        """

    def finish(self) -> None:
        """Ignore the end of an operation run.

        Returns:
            None.
        """


# Shared, stateless default reporter for every hooked operation.
NULL_PROGRESS: ProgressReporter = NullProgressReporter()


class CancellationToken:
    """One-way, thread-safe cancellation flag for cooperative cancellation.

    Purpose:
        Carry a cancellation request from a caller (for example a task handle
        or a UI) to a running operation. The operation checks the token at its
        documented check points and raises ``OperationCancelledError`` when the
        flag is set; nothing interrupts the operation between check points.

    Usage:
        Create one token per operation run, pass it as the ``cancellation``
        keyword argument, and call ``cancel()`` from any thread.

    Invariants:
        The flag starts unset and, once set, is never cleared. Each token owns
        its own ``threading.Event``, so tokens are independent.

    Attributes:
        _event: The ``threading.Event`` that stores the flag.
    """

    def __init__(self) -> None:
        """Create an uncancelled token backed by a new ``threading.Event``.

        Returns:
            None.
        """
        self._event = threading.Event()

    def cancel(self) -> None:
        """Set the cancellation flag; repeated calls have no further effect.

        Returns:
            None.

        Side effects:
            Sets the underlying event; safe to call from any thread.
        """
        self._event.set()

    @property
    def is_cancelled(self) -> bool:
        """Return whether ``cancel()`` has been called.

        Returns:
            bool: ``True`` after ``cancel()``; ``False`` before it.
        """
        return self._event.is_set()

    def raise_if_cancelled(self) -> None:
        """Raise ``OperationCancelledError`` when the flag is set.

        Returns:
            None when the token is not cancelled.

        Raises:
            OperationCancelledError: When ``cancel()`` has been called.
        """
        if self._event.is_set():
            raise OperationCancelledError("operation cancelled")


def check_cancelled(token: CancellationToken | None) -> None:
    """Raise ``OperationCancelledError`` when ``token`` is cancelled.

    This is the single check-point helper of the hooked operations; an omitted
    token (``None``) means the caller cannot cancel the operation.

    Args:
        token: The operation's cancellation token, or ``None``.

    Returns:
        None when ``token`` is ``None`` or not cancelled.

    Raises:
        OperationCancelledError: When ``token`` is cancelled.
    """
    if token is not None:
        token.raise_if_cancelled()
