"""Tests for the progress and cancellation hooks of ``quicken_helper.controllers.qif_loader``.

``open_for_read`` is patched on the loader module to return a new in-memory
stream on every call (``load_transactions_with_stats`` reads the file twice),
and ``parse_qif_unified_protocol`` is patched with a stub where a test needs to
control the parse result, so no file is read.
"""

from __future__ import annotations

import io
from pathlib import Path
from types import SimpleNamespace

import pytest

import quicken_helper.controllers.qif_loader as ql
from quicken_helper.utilities.progress import (
    CancellationToken,
    OperationCancelledError,
    ProgressReporter,
)

QIF_PATH = Path("data") / "progress.qif"

# An account header block followed by two bank entries; the transaction pattern
# of the parser matches only account-headed registers.
TWO_ENTRY_QIF = (
    "!Account\nNChecking\nTBank\n^\n!Type:Bank\n"
    "D01/01/2024\nT-1.00\nPShop 1\n^\n"
    "D01/02/2024\nT-2.00\nPShop 2\n^\n"
)

type Event = tuple[object, ...]


class RecordingReporter:
    """Progress reporter that records one ordered event list.

    Events are ``("start", total, label)``, ``("advance", count)``, and
    ``("finish",)``. When ``raise_on_advance`` is set, ``advance`` raises the
    given error on the k-th call after recording it.
    """

    def __init__(self, raise_on_advance: tuple[int, Exception] | None = None) -> None:
        """Create an empty recorder.

        Args:
            raise_on_advance: Optional ``(k, error)``: raise ``error`` on advance k.
        """
        self.events: list[Event] = []
        self._raise_on_advance = raise_on_advance
        self._advances = 0

    def start(self, total: int | None, *, label: str = "") -> None:
        """Record the start event.

        Args:
            total: Item count or ``None``.
            label: Operation name.
        """
        self.events.append(("start", total, label))

    def advance(self, count: int = 1) -> None:
        """Record an advance event, then raise on the configured advance.

        Args:
            count: Items completed.

        Raises:
            Exception: The configured error on the configured advance.
        """
        self.events.append(("advance", count))
        self._advances += 1
        # Raise exactly on the configured advance, after it has been recorded.
        if (
            self._raise_on_advance is not None
            and self._advances == self._raise_on_advance[0]
        ):
            raise self._raise_on_advance[1]

    def finish(self) -> None:
        """Record the finish event."""
        self.events.append(("finish",))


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


def _install_stream(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    """Patch ``open_for_read`` to return a new stream holding ``text`` on every call.

    Args:
        monkeypatch: The pytest monkeypatch fixture.
        text: The QIF text each stream returns.
    """

    def fake_open_for_read(
        path: Path, binary: bool = False, **kwargs: object
    ) -> io.StringIO:
        """Return a fresh in-memory stream of the QIF text."""
        return io.StringIO(text)

    monkeypatch.setattr(ql, "open_for_read", fake_open_for_read)


def _install_raising_parser(monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    """Patch ``parse_qif_unified_protocol`` with a stub that raises ``error``.

    The stub accepts ``**_kwargs`` so that it stays callable once the loader
    forwards ``progress`` and ``cancellation``.

    Args:
        monkeypatch: The pytest monkeypatch fixture.
        error: The exception the stub raises.
    """

    def raising_parse(path: Path, encoding: str = "utf-8", **_kwargs: object) -> object:
        """Raise the configured error."""
        raise error

    monkeypatch.setattr(ql, "parse_qif_unified_protocol", raising_parse)


def test_load_transactions_with_stats_reraises_operation_cancelled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A cancellation raised by the parse propagates instead of becoming a stats error."""
    # Arrange
    _install_stream(monkeypatch, "!Type:Bank\n")
    _install_raising_parser(monkeypatch, OperationCancelledError("stop"))

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        ql.load_transactions_with_stats(QIF_PATH)


def test_load_transactions_with_stats_converts_other_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Control (passes before and after the change): other errors become a stats error."""
    # Arrange
    _install_stream(monkeypatch, "!Type:Bank\n")
    _install_raising_parser(monkeypatch, ValueError("broken"))

    # Act
    txns, stats = ql.load_transactions_with_stats(QIF_PATH)

    # Assert
    assert txns == []
    assert stats.errors == ["Parse error: broken"]
    assert stats.transactions_parsed == 0


def test_parse_qif_unified_protocol_forwards_hooks_to_parser(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The reporter passed to the protocol parser sees each transaction entry."""
    # Arrange
    _install_stream(monkeypatch, TWO_ENTRY_QIF)
    reporter = RecordingReporter()

    # Act
    result = ql.parse_qif_unified_protocol(
        QIF_PATH, progress=reporter, cancellation=CancellationToken()
    )

    # Assert
    assert len(result.transactions) == 2
    _assert_events(reporter.events, total=2, advances=2)


def test_load_transactions_with_stats_forwards_hooks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The loader passes the same reporter and token objects to the parse."""
    # Arrange
    _install_stream(monkeypatch, TWO_ENTRY_QIF)
    received: list[tuple[ProgressReporter, CancellationToken | None]] = []

    def recording_parse(
        path: Path,
        encoding: str = "utf-8",
        *,
        progress: ProgressReporter,
        cancellation: CancellationToken | None,
    ) -> SimpleNamespace:
        """Record the hook objects and return a file without transactions."""
        received.append((progress, cancellation))
        return SimpleNamespace(transactions=[])

    monkeypatch.setattr(ql, "parse_qif_unified_protocol", recording_parse)
    reporter = RecordingReporter()
    token = CancellationToken()

    # Act
    txns, stats = ql.load_transactions_with_stats(
        QIF_PATH, progress=reporter, cancellation=token
    )

    # Assert
    assert txns == []
    assert not stats.has_errors
    assert len(received) == 1
    assert received[0][0] is reporter
    assert received[0][1] is token
    assert reporter.events == [], "the stub parse makes no reporter call"


def test_load_transactions_with_stats_cancelled_token_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With the real parser, a cancelled token propagates out of the loader."""
    # Arrange
    _install_stream(monkeypatch, TWO_ENTRY_QIF)
    reporter = RecordingReporter()
    token = CancellationToken()
    token.cancel()

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        ql.load_transactions_with_stats(QIF_PATH, progress=reporter, cancellation=token)
    _assert_events(reporter.events, total=2, advances=0)


def test_load_transactions_with_stats_reporter_error_becomes_stats_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A reporter error is converted into a stats error and ``finish`` runs once."""
    # Arrange
    _install_stream(monkeypatch, TWO_ENTRY_QIF)
    reporter = RecordingReporter(raise_on_advance=(1, RuntimeError("display failed")))

    # Act
    txns, stats = ql.load_transactions_with_stats(QIF_PATH, progress=reporter)

    # Assert
    assert txns == []
    assert stats.errors == ["Parse error: display failed"]
    _assert_events(reporter.events, total=2, advances=1)
