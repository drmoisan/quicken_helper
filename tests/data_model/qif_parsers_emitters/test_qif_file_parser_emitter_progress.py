"""Tests for the progress and cancellation hooks of ``QifFileParserEmitter``.

Each test builds an in-memory QIF string with the account header form
``!Account / N<name> / T<type> / ^ / !Type:<type>`` (the form the transaction
pattern requires) and parses it with a parser constructed with a recording
reporter and, where relevant, a cancellation token. No file is read or written.
"""

from __future__ import annotations

import pytest

from quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter import (
    QifFileParserEmitter,
)
from quicken_helper.utilities.progress import (
    CancellationToken,
    OperationCancelledError,
)

type Event = tuple[object, ...]


class RecordingReporter:
    """Progress reporter that records one ordered event list.

    Events are ``("start", total, label)``, ``("advance", count)``, and
    ``("finish",)``. Optional hooks run after the k-th ``advance`` is recorded
    (cancel a token or raise an error) or after ``finish`` is recorded (raise).
    """

    def __init__(
        self,
        *,
        cancel_on_advance: tuple[int, CancellationToken] | None = None,
        raise_on_advance: tuple[int, Exception] | None = None,
        raise_on_finish: Exception | None = None,
    ) -> None:
        """Create an empty recorder with optional hooks.

        Args:
            cancel_on_advance: ``(k, token)``: cancel ``token`` after advance k.
            raise_on_advance: ``(k, error)``: raise ``error`` on advance k.
            raise_on_finish: Error raised by ``finish``.
        """
        self.events: list[Event] = []
        self._cancel_on_advance = cancel_on_advance
        self._raise_on_advance = raise_on_advance
        self._raise_on_finish = raise_on_finish
        self._advances = 0

    def start(self, total: int | None, *, label: str = "") -> None:
        """Record the start event.

        Args:
            total: Item count or ``None``.
            label: Operation name.
        """
        self.events.append(("start", total, label))

    def advance(self, count: int = 1) -> None:
        """Record an advance event, then run the configured advance hook.

        Args:
            count: Items completed.

        Raises:
            Exception: The configured error on the configured advance.
        """
        self.events.append(("advance", count))
        self._advances += 1
        # Cancel the token, or raise, exactly on the configured advance.
        if (
            self._cancel_on_advance is not None
            and self._advances == self._cancel_on_advance[0]
        ):
            self._cancel_on_advance[1].cancel()
        if (
            self._raise_on_advance is not None
            and self._advances == self._raise_on_advance[0]
        ):
            raise self._raise_on_advance[1]

    def finish(self) -> None:
        """Record the finish event, then raise the configured error if any.

        Raises:
            Exception: The configured finish error.
        """
        self.events.append(("finish",))
        if self._raise_on_finish is not None:
            raise self._raise_on_finish


def _assert_events(events: list[Event], total: int, advances: int) -> None:
    """Assert the whole event list: one start, ``advances`` advances, one finish.

    Args:
        events: The recorded event list.
        total: Expected ``start`` total.
        advances: Expected number of ``advance(1)`` events.
    """
    assert events, "the reporter must receive start"
    first = events[0]
    assert first[:2] == ("start", total), f"unexpected start event {first}"
    label = first[2]
    assert isinstance(label, str), "the label must be a str"
    assert label != "", "the label must be non-empty"
    advance_events: list[Event] = [("advance", 1)] * advances
    expected_tail: list[Event] = [*advance_events, ("finish",)]
    assert events[1:] == expected_tail, f"unexpected events after start: {events}"


def _header() -> str:
    """Return an account header block followed by its ``!Type:Bank`` line."""
    return "!Account\nNChecking\nTBank\n^\n!Type:Bank\n"


def _qif_with_entries(count: int) -> str:
    """Return QIF text with an account header and ``count`` transaction entries.

    Args:
        count: Number of transaction entries.

    Returns:
        str: The QIF text.
    """
    # Build one distinct entry per index so the parse result is order-sensitive.
    entries = "".join(
        f"D01/0{i + 1}/2024\nT-{i + 1}.00\nPShop {i + 1}\n^\n" for i in range(count)
    )
    return _header() + entries


@pytest.mark.parametrize("count", [1, 3])
def test_parse_reports_start_advance_finish(count: int) -> None:
    """``start(n)``, then ``n`` advances, then one ``finish`` for ``n`` entries."""
    # Arrange
    reporter = RecordingReporter()
    parser = QifFileParserEmitter(progress=reporter)

    # Act
    result = parser.parse(_qif_with_entries(count))

    # Assert
    assert len(result.transactions) == count
    _assert_events(reporter.events, total=count, advances=count)


def test_parse_with_zero_entries_reports_start_zero_and_finish() -> None:
    """A transaction section without entries reports ``start(0)`` and ``finish``."""
    # Arrange
    reporter = RecordingReporter()
    parser = QifFileParserEmitter(progress=reporter)

    # Act
    result = parser.parse("!Type:Bank\n")

    # Assert
    assert result.transactions == []
    _assert_events(reporter.events, total=0, advances=0)


def test_parse_result_equals_unhooked_parse() -> None:
    """A hooked parse yields the same transactions as a parse without hook parameters."""
    # Arrange
    text = _qif_with_entries(3)
    hooked = QifFileParserEmitter(
        progress=RecordingReporter(), cancellation=CancellationToken()
    )
    plain = QifFileParserEmitter()

    # Act
    hooked_txns = hooked.parse(text).transactions
    plain_txns = plain.parse(text).transactions

    # Assert: compare the plain-data form of each transaction, in order.
    assert len(hooked_txns) == 3
    assert [t.to_dict() for t in hooked_txns] == [t.to_dict() for t in plain_txns]
    assert hooked_txns == plain_txns


def test_text_without_transaction_section_makes_no_reporter_call() -> None:
    """Control: text without a transaction section never reaches the hooked loop."""
    # Arrange
    reporter = RecordingReporter()
    parser = QifFileParserEmitter(progress=reporter)

    # Act
    result = parser.parse("!Type:Tag\nNVacation\n^\n")

    # Assert
    assert [t.name for t in result.tags] == ["Vacation"]
    assert reporter.events == []


def test_cancel_after_k_entries_raises_and_finishes_once() -> None:
    """A token cancelled after entry 1 of 3 raises before entry 2 with one finish."""
    # Arrange
    token = CancellationToken()
    reporter = RecordingReporter(cancel_on_advance=(1, token))
    parser = QifFileParserEmitter(progress=reporter, cancellation=token)

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        parser.parse(_qif_with_entries(3))
    _assert_events(reporter.events, total=3, advances=1)


def test_pre_cancelled_token_raises_after_start() -> None:
    """An already-cancelled token raises after ``start`` with no advance and one finish."""
    # Arrange
    token = CancellationToken()
    token.cancel()
    reporter = RecordingReporter()
    parser = QifFileParserEmitter(progress=reporter, cancellation=token)

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        parser.parse(_qif_with_entries(3))
    _assert_events(reporter.events, total=3, advances=0)


def test_advance_error_propagates_and_finishes_once() -> None:
    """An error raised by ``advance`` propagates and ``finish`` is still called once."""
    # Arrange
    error = RuntimeError("display failed")
    reporter = RecordingReporter(raise_on_advance=(2, error))
    parser = QifFileParserEmitter(progress=reporter)

    # Act / Assert
    with pytest.raises(RuntimeError) as raised:
        parser.parse(_qif_with_entries(3))
    assert raised.value is error
    _assert_events(reporter.events, total=3, advances=2)


def test_finish_error_on_success_is_called_once() -> None:
    """An error raised by ``finish`` after a complete loop propagates; finish ran once."""
    # Arrange
    error = RuntimeError("close failed")
    reporter = RecordingReporter(raise_on_finish=error)
    parser = QifFileParserEmitter(progress=reporter)

    # Act / Assert
    with pytest.raises(RuntimeError) as raised:
        parser.parse(_qif_with_entries(2))
    assert raised.value is error
    _assert_events(reporter.events, total=2, advances=2)


def test_finish_error_during_advance_error_chains_context() -> None:
    """A ``finish`` error raised while an ``advance`` error propagates chains it."""
    # Arrange
    advance_error = RuntimeError("advance failed")
    finish_error = ValueError("finish failed")
    reporter = RecordingReporter(
        raise_on_advance=(1, advance_error), raise_on_finish=finish_error
    )
    parser = QifFileParserEmitter(progress=reporter)

    # Act / Assert
    with pytest.raises(ValueError) as raised:
        parser.parse(_qif_with_entries(3))
    assert raised.value is finish_error
    assert raised.value.__context__ is advance_error
    _assert_events(reporter.events, total=3, advances=1)
