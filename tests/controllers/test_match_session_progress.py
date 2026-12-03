"""Tests for the progress and cancellation hooks of ``MatchSession.auto_match``.

Transactions are built in memory with a fixed date, as in
``tests/controllers/test_match_session_registry.py``. Where a test needs to
interrupt matching at a chosen point, ``compare_txn`` is patched at its
``match_session`` import location.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.controllers import match_session as match_session_module
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.controllers.transaction_compare import MatchScore, compare_txn
from quicken_helper.data_model.interfaces import ISplit, ITransaction
from quicken_helper.data_model.q_wrapper import QTransaction
from quicken_helper.utilities.progress import (
    CancellationToken,
    OperationCancelledError,
)

TXN_DATE = date(2025, 2, 3)
FAR_DATE = date(2025, 9, 1)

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


def make_txn(
    amount: str = "-5.00", payee: str = "Store", txn_date: date = TXN_DATE
) -> QTransaction:
    """Build a transaction with explicit empty splits.

    Args:
        amount: Amount as text.
        payee: Payee text.
        txn_date: Transaction date.

    Returns:
        QTransaction: The transaction.
    """
    splits: list[ISplit] = []
    return QTransaction(
        date=txn_date, amount=Decimal(amount), payee=payee, splits=splits
    )


def make_paired_session(count: int) -> MatchSession:
    """Build a session in which bank ``i`` and Excel ``i`` share a unique amount.

    Each bank transaction therefore has exactly one equal-amount candidate,
    which scores above the default threshold (same date and payee).

    Args:
        count: Number of transactions on each side.

    Returns:
        MatchSession: The session with no pairs.
    """
    # Give each index its own amount so the pairs never compete.
    bank = [make_txn(f"-{i + 1}.00", f"Shop {i}") for i in range(count)]
    excel = [make_txn(f"-{i + 1}.00", f"Shop {i}") for i in range(count)]
    return MatchSession(bank, excel)


def test_auto_match_interrupted_midway_keeps_prior_pairs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An interruption after the first link leaves the pairs from before the call."""
    # Arrange: the first comparison links (0, 0); the second raises.
    session = make_paired_session(3)
    session.manual_match(2, 2)
    calls: list[int] = []

    def interrupting_compare(a: ITransaction, b: ITransaction) -> MatchScore:
        """Delegate the first comparison, then raise a cancellation."""
        calls.append(1)
        if len(calls) >= 2:
            raise OperationCancelledError("stop")
        return compare_txn(a, b)

    monkeypatch.setattr(match_session_module, "compare_txn", interrupting_compare)

    # Act
    with pytest.raises(OperationCancelledError):
        session.auto_match()

    # Assert
    assert session.pair_indices() == [(2, 2)]


def test_auto_match_ignores_manual_pair_on_its_candidate() -> None:
    """Control (passes before and after the change): success discards manual pairs."""
    # Arrange: the manual pair holds the only candidate of bank 0.
    bank = [make_txn("-5.00", "Store"), make_txn("-7.00", "Shop")]
    excel = [make_txn("-5.00", "Store")]
    session = MatchSession(bank, excel)
    session.manual_match(1, 0)

    # Act
    session.auto_match()

    # Assert
    assert session.pair_indices() == [(0, 0)]


def make_mixed_session(count: int) -> MatchSession:
    """Build a session of ``count`` (0 or 3) bank transactions with mixed outcomes.

    For ``count`` 3: bank 0 has one candidate that scores above the threshold,
    bank 1 has no equal-amount candidate, and bank 2 has one equal-amount
    candidate whose score is below the threshold (distant date, unrelated payee).

    Args:
        count: 0 for an empty session, or 3.

    Returns:
        MatchSession: The session with no pairs.
    """
    # An empty session has no transactions on either side.
    if count == 0:
        return MatchSession([], [])
    bank = [
        make_txn("-5.00", "Store"),
        make_txn("-9.00", "Nothing"),
        make_txn("-7.00", "Far"),
    ]
    excel = [make_txn("-5.00", "Store"), make_txn("-7.00", "Qqqq", FAR_DATE)]
    return MatchSession(bank, excel)


@pytest.mark.parametrize("count", [0, 3])
def test_auto_match_reports_each_bank_transaction(count: int) -> None:
    """``start(m)``, one advance per bank transaction, and one ``finish``."""
    # Arrange
    session = make_mixed_session(count)
    reporter = RecordingReporter()

    # Act
    session.auto_match(progress=reporter)

    # Assert
    expected_pairs = [(0, 0)] if count == 3 else []
    assert session.pair_indices() == expected_pairs
    _assert_events(reporter.events, total=count, advances=count)


def test_auto_match_hooked_equals_unhooked() -> None:
    """A hooked call yields the same pairs as an unhooked call on an identical session."""
    # Arrange
    hooked_session = make_mixed_session(3)
    plain_session = make_mixed_session(3)
    reporter = RecordingReporter()

    # Act
    hooked = hooked_session.auto_match(
        progress=reporter, cancellation=CancellationToken()
    )
    plain = plain_session.auto_match()

    # Assert
    assert hooked_session.pair_indices() == plain_session.pair_indices() == [(0, 0)]
    assert hooked == hooked_session.pairs
    assert plain == plain_session.pairs
    assert len(hooked) == len(plain) == 1
    _assert_events(reporter.events, total=3, advances=3)


def test_auto_match_cancelled_midway_keeps_manual_pairs_and_finishes_once() -> None:
    """A token cancelled after bank 0 raises, keeps the manual pair, and finishes once."""
    # Arrange
    session = make_paired_session(3)
    session.manual_match(2, 2)
    token = CancellationToken()
    reporter = RecordingReporter(cancel_on_advance=(1, token))

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        session.auto_match(progress=reporter, cancellation=token)
    assert session.pair_indices() == [(2, 2)]
    _assert_events(reporter.events, total=3, advances=1)


def test_auto_match_pre_cancelled_token_raises_after_start() -> None:
    """An already-cancelled token raises after ``start`` with no advance and one finish."""
    # Arrange
    session = make_paired_session(2)
    session.manual_match(1, 1)
    token = CancellationToken()
    token.cancel()
    reporter = RecordingReporter()

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        session.auto_match(progress=reporter, cancellation=token)
    assert session.pair_indices() == [(1, 1)]
    _assert_events(reporter.events, total=2, advances=0)


def test_auto_match_advance_error_keeps_pairs() -> None:
    """An ``advance`` error propagates, keeps the prior pairs, and finishes once."""
    # Arrange
    session = make_paired_session(3)
    session.manual_match(2, 2)
    error = RuntimeError("display failed")
    reporter = RecordingReporter(raise_on_advance=(1, error))

    # Act / Assert
    with pytest.raises(RuntimeError) as raised:
        session.auto_match(progress=reporter)
    assert raised.value is error
    assert session.pair_indices() == [(2, 2)]
    _assert_events(reporter.events, total=3, advances=1)


def test_auto_match_finish_error_on_success_keeps_pairs() -> None:
    """A ``finish`` error after a complete loop propagates before the commit."""
    # Arrange: the prior manual pair differs from every pair a run would make.
    session = make_paired_session(3)
    session.manual_match(0, 1)
    error = RuntimeError("close failed")
    reporter = RecordingReporter(raise_on_finish=error)

    # Act / Assert
    with pytest.raises(RuntimeError) as raised:
        session.auto_match(progress=reporter)
    assert raised.value is error
    assert session.pair_indices() == [(0, 1)]
    _assert_events(reporter.events, total=3, advances=3)
