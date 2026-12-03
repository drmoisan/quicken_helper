"""Tests of ``MatchSession`` pairing state and its plain-data accessors.

Covers the consistency of every session view across match, unmatch, and re-match;
index identity for value-equal transactions; the read-only index accessors
``excel_index_for``, ``bank_index_for``, ``pair_indices``, and ``pairing_snapshot``;
and labeled controls that pin the existing ``auto_match`` and ``manual_unmatch``
behavior. Transactions are built in memory with a fixed date.
"""

from __future__ import annotations

import json
import re
from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.data_model.interfaces import ISplit
from quicken_helper.data_model.q_wrapper import QTransaction

TXN_DATE = date(2025, 2, 3)


def make_txn(amount: str = "-5.00", payee: str = "Store") -> QTransaction:
    """Build a transaction dated ``TXN_DATE`` with explicit empty splits.

    Args:
        amount: Amount as text.
        payee: Payee text.

    Returns:
        QTransaction: The transaction.
    """
    splits: list[ISplit] = []
    return QTransaction(
        date=TXN_DATE, amount=Decimal(amount), payee=payee, splits=splits
    )


def make_session(bank_count: int, excel_count: int) -> MatchSession:
    """Build a session whose transactions differ by amount on each side.

    Args:
        bank_count: Number of bank transactions.
        excel_count: Number of Excel transactions.

    Returns:
        MatchSession: The session with no pairs.
    """
    bank = [make_txn(f"-{i + 1}.00", f"Bank {i}") for i in range(bank_count)]
    excel = [make_txn(f"-{j + 11}.00", f"Excel {j}") for j in range(excel_count)]
    return MatchSession(bank, excel)


def assert_views_consistent(session: MatchSession, expected: dict[int, int]) -> None:
    """Assert that every pairing view of ``session`` agrees with ``expected``.

    Args:
        session: Session under inspection.
        expected: Expected pairs as bank index to Excel index.

    Raises:
        AssertionError: When any view disagrees with ``expected``.
    """
    bank = session.bank_txns
    excel = session.excel_txns
    reverse = {excel_ix: bank_ix for bank_ix, excel_ix in expected.items()}
    assert session.pairs == [(bank[b], excel[e]) for b, e in sorted(expected.items())]
    assert session.unmatched_bank == [
        t for i, t in enumerate(bank) if i not in expected
    ]
    assert session.unmatched_excel == [
        t for j, t in enumerate(excel) if j not in reverse
    ]
    # Each bank index must report its expected partner, or None when unpaired.
    for bank_ix in range(len(bank)):
        assert session.excel_index_for(bank_ix) == expected.get(bank_ix), bank_ix
    # Each Excel index must report its expected partner, or None when unpaired.
    for excel_ix in range(len(excel)):
        assert session.bank_index_for(excel_ix) == reverse.get(excel_ix), excel_ix


# ----------------------- failing before the change ---------------------------


def test_match_unmatch_rematch_keeps_views_consistent() -> None:
    """Match, unmatch, and re-match keep pairs, unmatched lists, and lookups consistent."""
    # Arrange
    session = make_session(3, 3)

    # Act / Assert: a higher bank index is matched first; pairs stay in bank order.
    session.manual_match(2, 0)
    session.manual_match(0, 1)
    assert session.pairs == [
        (session.bank_txns[0], session.excel_txns[1]),
        (session.bank_txns[2], session.excel_txns[0]),
    ]
    assert_views_consistent(session, {0: 1, 2: 0})

    session.manual_unmatch(bank_index=2)
    assert_views_consistent(session, {0: 1})

    session.manual_match(2, 0)
    assert_views_consistent(session, {0: 1, 2: 0})


def test_value_equal_bank_transactions_stay_distinct_by_index() -> None:
    """Two equal bank transactions matched to different Excel rows stay distinct."""
    # Arrange
    session = MatchSession([make_txn(), make_txn()], [make_txn(), make_txn()])
    assert session.bank_txns[0] == session.bank_txns[1]

    # Act
    session.manual_match(0, 1)
    session.manual_match(1, 0)

    # Assert
    assert session.excel_index_for(0) == 1
    assert session.excel_index_for(1) == 0


def test_index_lookups_return_partner_or_none() -> None:
    """The index lookups return the partner index, or ``None`` when unpaired."""
    # Arrange
    session = make_session(2, 2)
    session.manual_match(0, 1)

    # Act
    results = (
        session.excel_index_for(0),
        session.excel_index_for(1),
        session.bank_index_for(1),
        session.bank_index_for(0),
    )

    # Assert
    assert results == (1, None, 0, None)


@pytest.mark.parametrize(
    ("method_name", "index", "message"),
    [
        pytest.param("excel_index_for", -1, "bank_index out of range: -1", id="b-neg"),
        pytest.param("excel_index_for", 2, "bank_index out of range: 2", id="b-len"),
        pytest.param("bank_index_for", -1, "excel_index out of range: -1", id="e-neg"),
        pytest.param("bank_index_for", 3, "excel_index out of range: 3", id="e-len"),
    ],
)
def test_index_lookups_reject_out_of_range(
    method_name: str, index: int, message: str
) -> None:
    """The index lookups raise ``IndexError`` below zero and at the list length."""
    # Arrange
    session = make_session(2, 3)
    method = getattr(session, method_name)

    # Act / Assert
    with pytest.raises(IndexError, match=re.escape(message)):
        method(index)


def test_pair_indices_sorted_copy() -> None:
    """``pair_indices`` returns a new bank-ordered list that callers may mutate."""
    # Arrange
    session = make_session(3, 3)
    session.manual_match(2, 0)
    session.manual_match(0, 2)

    # Act
    first = session.pair_indices()
    first.append((1, 1))

    # Assert
    assert first == [(0, 2), (2, 0), (1, 1)]
    assert session.pair_indices() == [(0, 2), (2, 0)]
    assert len(session.pairs) == 2


def test_pairing_snapshot_json_round_trip() -> None:
    """``pairing_snapshot`` is bank-ordered plain data that round-trips through JSON."""
    # Arrange
    session = make_session(3, 3)
    session.manual_match(2, 0)
    session.manual_match(0, 2)

    # Act
    snapshot = session.pairing_snapshot()
    decoded = json.loads(json.dumps(snapshot))
    snapshot.clear()

    # Assert
    assert decoded == [
        {"bank_index": 0, "excel_index": 2},
        {"bank_index": 2, "excel_index": 0},
    ]
    assert session.pairing_snapshot() == decoded
    assert [sorted(item) for item in session.pairing_snapshot()] == [
        ["bank_index", "excel_index"],
        ["bank_index", "excel_index"],
    ]


# --------------------- pass-before controls (current behavior) ---------------


def test_auto_match_discards_manual_matches() -> None:
    """Control: ``auto_match`` drops a manual pair that it would not make itself."""
    # Arrange
    bank = [make_txn("-5.00", "Store")]
    excel = [make_txn("-7.00", "Other"), make_txn("-5.00", "Store")]
    session = MatchSession(bank, excel)
    session.manual_match(0, 0)

    # Act
    session.auto_match()

    # Assert
    assert session.pairs == [(session.bank_txns[0], session.excel_txns[1])]


def test_auto_match_return_equals_pairs() -> None:
    """Control: the ``auto_match`` return value equals ``pairs`` after the call."""
    # Arrange
    bank = [make_txn("-5.00", "Store"), make_txn("-7.00", "Shop")]
    excel = [make_txn("-7.00", "Shop"), make_txn("-5.00", "Store")]
    session = MatchSession(bank, excel)

    # Act
    result = session.auto_match()

    # Assert
    assert result == session.pairs
    assert result == [
        (session.bank_txns[0], session.excel_txns[1]),
        (session.bank_txns[1], session.excel_txns[0]),
    ]


def test_manual_unmatch_without_indices_is_noop() -> None:
    """Control: ``manual_unmatch()`` with neither index leaves ``pairs`` unchanged."""
    # Arrange
    session = make_session(2, 2)
    session.manual_match(0, 1)
    before = session.pairs

    # Act
    session.manual_unmatch()

    # Assert
    assert session.pairs == before


def test_manual_unmatch_both_indices_removes_both_pairs() -> None:
    """Control: supplying both indices removes the pair of each."""
    # Arrange
    session = make_session(2, 2)
    session.manual_match(0, 1)
    session.manual_match(1, 0)

    # Act
    session.manual_unmatch(bank_index=0, excel_index=0)

    # Assert
    assert session.pairs == []
