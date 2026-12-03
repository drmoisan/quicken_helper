"""Tests for the progress and cancellation hooks of ``match_excel.load_excel_rows``.

``read_excel_df`` is patched on the ``match_excel`` module with a fake reader
that returns an in-memory ``pandas.DataFrame``, so no workbook is read. ERROR
records of the module logger are read through ``caplog``.
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from quicken_helper.controllers import match_excel as mex
from quicken_helper.data_model.excel.excel_row import ExcelRow
from quicken_helper.utilities.progress import (
    CancellationToken,
    OperationCancelledError,
)

EXCEL_PATH = Path("data") / "progress.xlsx"
LOGGER_NAME = "quicken_helper.controllers.match_excel"

type Event = tuple[object, ...]


class RecordingReporter:
    """Progress reporter that records one ordered event list.

    Events are ``("start", total, label)``, ``("advance", count)``, and
    ``("finish",)``. Optional hooks run after the k-th ``advance`` is recorded:
    cancel a token, or raise an error.
    """

    def __init__(
        self,
        *,
        cancel_on_advance: tuple[int, CancellationToken] | None = None,
        raise_on_advance: tuple[int, Exception] | None = None,
    ) -> None:
        """Create an empty recorder with optional hooks.

        Args:
            cancel_on_advance: ``(k, token)``: cancel ``token`` after advance k.
            raise_on_advance: ``(k, error)``: raise ``error`` on advance k.
        """
        self.events: list[Event] = []
        self._cancel_on_advance = cancel_on_advance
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
        """Record the finish event."""
        self.events.append(("finish",))


class FakeReader:
    """Stand-in for ``read_excel_df`` that records calls and returns a frame.

    When ``cancel_during_read`` is set, the reader cancels that token while it
    runs, which models a cancellation requested during the workbook read.
    """

    def __init__(
        self,
        frame: pd.DataFrame,
        cancel_during_read: CancellationToken | None = None,
    ) -> None:
        """Store the frame to return and the optional token to cancel.

        Args:
            frame: The frame returned by every call.
            cancel_during_read: Token cancelled during the call, or ``None``.
        """
        self.frame = frame
        self.cancel_during_read = cancel_during_read
        self.calls: list[tuple[Path, object]] = []

    def __call__(self, path: Path, sheet_name: object = 0) -> pd.DataFrame:
        """Record the call, optionally cancel the token, and return the frame.

        Args:
            path: Workbook path.
            sheet_name: Sheet selector.

        Returns:
            pd.DataFrame: The configured frame.
        """
        self.calls.append((path, sheet_name))
        if self.cancel_during_read is not None:
            self.cancel_during_read.cancel()
        return self.frame


def _frame(count: int) -> pd.DataFrame:
    """Return a categorization frame with ``count`` data rows.

    Args:
        count: Number of data rows.

    Returns:
        pd.DataFrame: A frame with every required column.
    """
    # Build one distinct row per index so the result is order-sensitive.
    return pd.DataFrame(
        {
            "TxnID": [f"T{i}" for i in range(count)],
            "Date": [date(2024, 1, i + 1) for i in range(count)],
            "Amount": [f"-{i + 1}.00" for i in range(count)],
            "Item": [f"Item {i}" for i in range(count)],
            "Canonical MECE Category": [f"Category {i}" for i in range(count)],
            "Categorization Rationale": [f"Reason {i}" for i in range(count)],
        }
    )


def _install_reader(monkeypatch: pytest.MonkeyPatch, reader: FakeReader) -> None:
    """Patch ``read_excel_df`` at its ``match_excel`` import location.

    Args:
        monkeypatch: The pytest monkeypatch fixture.
        reader: The fake reader.
    """
    monkeypatch.setattr(mex, "read_excel_df", reader)


def _error_records(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    """Return the ERROR records of the ``match_excel`` logger.

    Args:
        caplog: The pytest log-capture fixture.

    Returns:
        list[logging.LogRecord]: The matching records in emission order.
    """
    # Keep only records of the module logger at ERROR or above.
    return [
        r
        for r in caplog.records
        if r.name == LOGGER_NAME and r.levelno >= logging.ERROR
    ]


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


@pytest.mark.parametrize("count", [0, 3])
def test_load_excel_rows_reports_each_row(
    monkeypatch: pytest.MonkeyPatch, count: int
) -> None:
    """``start(n)``, ``n`` advances, and one ``finish`` for a frame of ``n`` rows."""
    # Arrange
    _install_reader(monkeypatch, FakeReader(_frame(count)))
    reporter = RecordingReporter()

    # Act
    rows = mex.load_excel_rows(EXCEL_PATH, progress=reporter)

    # Assert
    assert len(rows) == count
    _assert_events(reporter.events, total=count, advances=count)


def test_load_excel_rows_result_equals_unhooked_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A hooked call returns the same rows as a call without hook parameters."""
    # Arrange
    _install_reader(monkeypatch, FakeReader(_frame(3)))

    # Act
    hooked = mex.load_excel_rows(
        EXCEL_PATH, progress=RecordingReporter(), cancellation=CancellationToken()
    )
    plain = mex.load_excel_rows(EXCEL_PATH)

    # Assert
    assert hooked == plain
    assert [r.txn_id for r in plain] == ["T0", "T1", "T2"]
    assert all(isinstance(r, ExcelRow) for r in plain)


def test_cancel_before_read_skips_read_and_start(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A token cancelled before the call raises without reading or reporting."""
    # Arrange
    reader = FakeReader(_frame(3))
    _install_reader(monkeypatch, reader)
    reporter = RecordingReporter()
    token = CancellationToken()
    token.cancel()
    caplog.set_level(logging.ERROR, logger=LOGGER_NAME)

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        mex.load_excel_rows(EXCEL_PATH, progress=reporter, cancellation=token)
    assert reader.calls == [], "the workbook must not be read"
    assert reporter.events == [], "no start, advance, or finish before the read"
    assert _error_records(caplog) == []


def test_cancel_during_read_raises_before_start(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A token cancelled during the read raises after the read and before ``start``."""
    # Arrange
    token = CancellationToken()
    reader = FakeReader(_frame(3), cancel_during_read=token)
    _install_reader(monkeypatch, reader)
    reporter = RecordingReporter()
    caplog.set_level(logging.ERROR, logger=LOGGER_NAME)

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        mex.load_excel_rows(EXCEL_PATH, progress=reporter, cancellation=token)
    assert reader.calls == [(EXCEL_PATH, 0)]
    assert reporter.events == [], "no start, advance, or finish before start"
    assert _error_records(caplog) == []


def test_missing_columns_raises_without_reporter_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A frame without ``TxnID`` raises ``ValueError`` before any reporter call."""
    # Arrange
    frame = _frame(2).drop(columns=["TxnID"])
    _install_reader(monkeypatch, FakeReader(frame))
    reporter = RecordingReporter()

    # Act / Assert
    with pytest.raises(ValueError, match="missing columns"):
        mex.load_excel_rows(EXCEL_PATH, progress=reporter)
    assert reporter.events == [], "finish must not be called without start"


def test_cancel_after_k_rows_raises_and_finishes_once(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A token cancelled after row 2 of 3 raises with two advances and one finish."""
    # Arrange
    _install_reader(monkeypatch, FakeReader(_frame(3)))
    token = CancellationToken()
    reporter = RecordingReporter(cancel_on_advance=(2, token))
    caplog.set_level(logging.ERROR, logger=LOGGER_NAME)

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        mex.load_excel_rows(EXCEL_PATH, progress=reporter, cancellation=token)
    _assert_events(reporter.events, total=3, advances=2)
    assert _error_records(caplog) == []


def test_reporter_error_is_logged_and_reraised(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A reporter error is logged once at ERROR, re-raised, and ``finish`` runs once."""
    # Arrange
    _install_reader(monkeypatch, FakeReader(_frame(3)))
    error = RuntimeError("display failed")
    reporter = RecordingReporter(raise_on_advance=(1, error))
    caplog.set_level(logging.ERROR, logger=LOGGER_NAME)

    # Act / Assert
    with pytest.raises(RuntimeError) as raised:
        mex.load_excel_rows(EXCEL_PATH, progress=reporter)
    assert raised.value is error
    _assert_events(reporter.events, total=3, advances=1)
    assert len(_error_records(caplog)) == 1
