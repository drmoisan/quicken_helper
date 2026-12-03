"""Transfer-guard tests for ``match_excel.apply_excel_splits``.

A bank transaction whose category, or one of whose split lines, names a QIF
transfer account (``[Savings]``) must not be overwritten by the Excel splits of
its matched Excel transaction. All transactions are built in memory.
"""

from __future__ import annotations

import io
from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.controllers import match_excel
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.data_model.interfaces import ISplit
from quicken_helper.data_model.q_wrapper import QSplit, QTransaction
from quicken_helper.legacy import qif_writer

TXN_DATE = date(2025, 1, 5)


def make_bank_txn(
    amount: str = "-12.50",
    category: str = "Misc",
    splits: list[ISplit] | None = None,
) -> QTransaction:
    """Build a bank transaction dated ``TXN_DATE``.

    Args:
        amount: Transaction amount as text.
        category: Top-level category.
        splits: Existing split lines; an empty list when omitted.

    Returns:
        QTransaction: The bank-side transaction.
    """
    lines: list[ISplit] = [] if splits is None else splits
    return QTransaction(
        date=TXN_DATE,
        amount=Decimal(amount),
        payee="Store",
        category=category,
        splits=lines,
    )


def make_excel_txn(amount: str = "-12.50") -> QTransaction:
    """Build an Excel-side transaction holding two split lines.

    Args:
        amount: Transaction amount as text; the splits sum to ``-12.50``.

    Returns:
        QTransaction: The Excel-side transaction.
    """
    excel_splits: list[ISplit] = [
        QSplit("Food", Decimal("-8")),
        QSplit("Home", Decimal("-4.50")),
    ]
    return QTransaction(date=TXN_DATE, amount=Decimal(amount), splits=excel_splits)


def matched_session(
    bank_txns: list[QTransaction], excel_txns: list[QTransaction]
) -> MatchSession:
    """Build a session that pairs bank and Excel transactions by position.

    Args:
        bank_txns: Bank-side transactions.
        excel_txns: Excel-side transactions, one per bank transaction.

    Returns:
        MatchSession: The session with every position manually matched.
    """
    session = MatchSession(list(bank_txns), list(excel_txns))
    # Pair each bank transaction with the Excel transaction at the same position.
    for index in range(len(bank_txns)):
        session.manual_match(index, index)
    return session


def test_apply_keeps_transfer_category_and_splits() -> None:
    """A bank transaction with category ``[Savings]`` keeps its category and splits."""
    # Arrange
    bank = make_bank_txn(category="[Savings]")
    original_splits = bank.splits
    session = matched_session([bank], [make_excel_txn()])

    # Act
    match_excel.apply_excel_splits(session, clear_top_category=True)

    # Assert
    assert bank.category == "[Savings]", f"category overwritten: {bank.category!r}"
    assert bank.splits is original_splits, f"splits replaced: {bank.splits!r}"


def test_apply_keeps_transfer_split_line() -> None:
    """A bank transaction with a ``[Savings]`` split line keeps its category and splits."""
    # Arrange
    bank_splits: list[ISplit] = [
        QSplit("Food", Decimal("-8")),
        QSplit("[Savings]", Decimal("-4.50")),
    ]
    bank = make_bank_txn(category="", splits=bank_splits)
    expected = list(bank_splits)
    session = matched_session([bank], [make_excel_txn()])

    # Act
    match_excel.apply_excel_splits(session, clear_top_category=True)

    # Assert
    assert bank.category == "", f"category changed: {bank.category!r}"
    assert bank.splits == expected, f"splits replaced: {bank.splits!r}"


def test_apply_returns_skipped_transfer_count() -> None:
    """Transaction-level and split-level transfers are each counted once."""
    # Arrange
    transfer_splits: list[ISplit] = [
        QSplit("Food", Decimal("-8")),
        QSplit("[Savings]", Decimal("-4.50")),
    ]
    bank_txns = [
        make_bank_txn(category="[Savings]"),
        make_bank_txn(category="", splits=transfer_splits),
        make_bank_txn(category="Misc"),
    ]
    excel_txns = [make_excel_txn(), make_excel_txn(), make_excel_txn()]
    session = matched_session(bank_txns, excel_txns)

    # Act
    skipped = match_excel.apply_excel_splits(session, clear_top_category=True)

    # Assert
    assert skipped == 2


def test_apply_returns_zero_without_transfers() -> None:
    """A session without transfers reports no skipped pair."""
    # Arrange
    session = matched_session([make_bank_txn(category="Misc")], [make_excel_txn()])

    # Act
    skipped = match_excel.apply_excel_splits(session, clear_top_category=True)

    # Assert
    assert skipped == 0


@pytest.mark.parametrize("clear_top_category", [True, False])
def test_apply_changes_non_transfer_pair_as_before(clear_top_category: bool) -> None:
    """A non-transfer pair next to a transfer receives the Excel splits as before."""
    # Arrange
    transfer = make_bank_txn(category="[Savings]")
    ordinary = make_bank_txn(category="Misc")
    excel_transfer = make_excel_txn()
    excel_ordinary = make_excel_txn()
    session = matched_session([transfer, ordinary], [excel_transfer, excel_ordinary])

    # Act
    match_excel.apply_excel_splits(session, clear_top_category=clear_top_category)

    # Assert
    assert ordinary.splits == excel_ordinary.splits
    assert ordinary.splits is not excel_ordinary.splits
    assert ordinary.category == ("" if clear_top_category else "Misc")


def test_apply_does_not_count_transfer_without_excel_splits() -> None:
    """A transfer paired with an Excel side without splits is unchanged and not counted."""
    # Arrange
    bank = make_bank_txn(amount="-4", category="[Savings]")
    no_splits: list[ISplit] = []
    excel = QTransaction(date=TXN_DATE, amount=Decimal("-4"), splits=no_splits)
    session = matched_session([bank], [excel])

    # Act
    skipped = match_excel.apply_excel_splits(session, clear_top_category=True)

    # Assert
    assert skipped == 0
    assert bank.category == "[Savings]"
    assert bank.splits == []


def test_apply_keeps_every_field_of_skipped_transfer() -> None:
    """Every field of a skipped transfer is the same before and after apply."""
    # Arrange
    bank_splits: list[ISplit] = [
        QSplit("Food", Decimal("-8"), memo="Lunch"),
        QSplit("[Savings]", Decimal("-4.50"), memo="Move"),
    ]
    bank = make_bank_txn(category="", splits=bank_splits)
    before = bank.to_dict()
    session = matched_session([bank], [make_excel_txn()])

    # Act
    match_excel.apply_excel_splits(session, clear_top_category=True)

    # Assert
    assert bank.to_dict() == before


def test_apply_copies_bracketed_excel_split_category() -> None:
    """A bracketed category on the Excel side is copied onto an ordinary bank transaction."""
    # Arrange
    bank = make_bank_txn(category="Misc")
    excel_splits: list[ISplit] = [
        QSplit("Food", Decimal("-8")),
        QSplit("[Savings]", Decimal("-4.50")),
    ]
    excel = QTransaction(date=TXN_DATE, amount=Decimal("-12.50"), splits=excel_splits)
    session = matched_session([bank], [excel])

    # Act
    skipped = match_excel.apply_excel_splits(session, clear_top_category=True)

    # Assert
    assert skipped == 0
    assert bank.splits == excel_splits
    assert bank.category == ""


def test_matched_only_export_writes_skipped_transfer_unchanged() -> None:
    """The matched-only export keeps a skipped transfer and writes its ``L[Savings]`` line."""
    # Arrange
    bank = make_bank_txn(category="[Savings]")
    session = matched_session([bank], [make_excel_txn()])
    match_excel.apply_excel_splits(session, clear_top_category=True)
    stream = io.StringIO()

    # Act
    matched = match_excel.build_matched_only_txns(session)
    qif_writer.legacy_write(None, None, stream, matched[0].to_dict())

    # Assert
    assert matched == [bank]
    assert "L[Savings]" in stream.getvalue().splitlines()
