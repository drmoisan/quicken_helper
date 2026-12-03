"""Tests for ``quicken_helper.utilities.progress``.

The module holds the toolkit-independent progress and cancellation primitives:
the ``ProgressReporter`` protocol, the no-op ``NullProgressReporter`` and its
shared ``NULL_PROGRESS`` instance, the ``CancellationToken`` flag, the
``check_cancelled`` helper, and ``OperationCancelledError``. Every test builds
its own token, so no state is shared between tests.
"""

from __future__ import annotations

import pytest

from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    NullProgressReporter,
    OperationCancelledError,
    check_cancelled,
)


@pytest.mark.parametrize("total", [0, 3, None])
@pytest.mark.parametrize("label", [None, "Parsing QIF"])
def test_null_progress_accepts_every_call(total: int | None, label: str | None) -> None:
    """Each ``NULL_PROGRESS`` method returns ``None`` and raises nothing."""
    # Arrange
    reporter = NULL_PROGRESS

    # Act: call start with and without a label, then advance and finish.
    if label is None:
        started = reporter.start(total)
    else:
        started = reporter.start(total, label=label)
    advanced_default = reporter.advance()
    advanced_count = reporter.advance(2)
    finished = reporter.finish()

    # Assert
    assert started is None, "start must return None"
    assert advanced_default is None, "advance() must return None"
    assert advanced_count is None, "advance(2) must return None"
    assert finished is None, "finish must return None"


def test_null_progress_is_null_progress_reporter() -> None:
    """The shared ``NULL_PROGRESS`` object is a ``NullProgressReporter``."""
    # Arrange / Act
    reporter = NULL_PROGRESS

    # Assert
    assert isinstance(reporter, NullProgressReporter)


def test_operation_cancelled_error_is_exception() -> None:
    """``OperationCancelledError`` derives from ``Exception``."""
    # Arrange / Act
    error = OperationCancelledError("stopped")

    # Assert
    assert issubclass(OperationCancelledError, Exception)
    assert isinstance(error, Exception)
    assert str(error) == "stopped"


def test_token_starts_uncancelled() -> None:
    """A new token reports that it is not cancelled."""
    # Arrange / Act
    token = CancellationToken()

    # Assert
    assert token.is_cancelled is False


def test_cancel_sets_flag_and_is_idempotent() -> None:
    """``cancel()`` sets the flag; a second call keeps it set and raises nothing."""
    # Arrange
    token = CancellationToken()

    # Act
    token.cancel()
    after_first = token.is_cancelled
    token.cancel()

    # Assert
    assert after_first is True
    assert token.is_cancelled is True


def test_raise_if_cancelled_only_when_set() -> None:
    """``raise_if_cancelled`` returns ``None`` before ``cancel()`` and raises after it."""
    # Arrange
    token = CancellationToken()

    # Act: an uncancelled token returns normally.
    before = token.raise_if_cancelled()
    token.cancel()

    # Assert
    assert before is None
    with pytest.raises(OperationCancelledError):
        token.raise_if_cancelled()


@pytest.mark.parametrize("cancel_flag", [None, False])
def test_check_cancelled_ignores_none_and_uncancelled(cancel_flag: bool | None) -> None:
    """``check_cancelled`` returns ``None`` for no token and for an uncancelled token."""
    # Arrange: ``None`` stands for an omitted token.
    token = None if cancel_flag is None else CancellationToken()

    # Act
    result = check_cancelled(token)

    # Assert
    assert result is None


def test_check_cancelled_raises_for_cancelled_token() -> None:
    """``check_cancelled`` raises ``OperationCancelledError`` for a cancelled token."""
    # Arrange
    token = CancellationToken()
    token.cancel()

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        check_cancelled(token)


def test_tokens_are_independent() -> None:
    """Cancelling one token leaves a second token unset."""
    # Arrange
    first = CancellationToken()
    second = CancellationToken()

    # Act
    first.cancel()

    # Assert
    assert first.is_cancelled is True
    assert second.is_cancelled is False
