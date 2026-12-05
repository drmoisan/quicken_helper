"""Tests of ``quicken_helper.orders.qif_source.QifTransactionSource``.

QIF input is inline text served through a patched
``quicken_helper.controllers.qif_loader.open_for_read``; no file is read.
"""

from __future__ import annotations

import dataclasses
import io
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from quicken_helper.controllers import qif_loader
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.data_model.q_wrapper.q_account import QAccount
from quicken_helper.data_model.q_wrapper.q_transaction import QTransaction
from quicken_helper.orders.qif_source import (
    NO_ACCOUNT_BLOCK_ERROR,
    QifTransactionSource,
)
from quicken_helper.orders.transactions import transaction_key

QIF_PATH = Path("in") / "bank.qif"

TWO_ACCOUNTS_QIF = (
    "!Account\nNChecking\nTBank\n^\n!Type:Bank\n"
    "D03/04/2025\nT-40.00\nPSynthetic Store\nNABC\nLGroceries\n^\n"
    "!Account\nNCard\nTCCard\n^\n!Type:CCard\n"
    "D03/05/2025\nT-25.00\nPSynthetic Shop\nL[Checking]\n^\n"
)


def install_text(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    """Serve ``text`` from every ``qif_loader.open_for_read`` call."""

    def fake_open_for_read(
        path: Path, binary: bool = False, **kwargs: object
    ) -> io.StringIO:
        """Return a new stream of ``text`` (the loader reads twice)."""
        return io.StringIO(text)

    monkeypatch.setattr(qif_loader, "open_for_read", fake_open_for_read)


def test_from_path_maps_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    """A Bank and a CCard record map to their account, type, date, and amounts."""
    # Arrange
    install_text(monkeypatch, TWO_ACCOUNTS_QIF.replace("L[Checking]", "LShopping"))

    # Act
    load = QifTransactionSource.from_path(QIF_PATH).read()

    # Assert
    assert load.errors == ()
    first, second = load.transactions
    assert (first.account, first.account_type, first.date) == (
        "Checking",
        "Bank",
        date(2025, 3, 4),
    )
    assert (first.amount, first.payee, first.check_number) == (
        Decimal("-40.00"),
        "Synthetic Store",
        "ABC",
    )
    assert first.is_transfer is False
    assert (second.account, second.account_type, second.date) == (
        "Card",
        "CCard",
        date(2025, 3, 5),
    )
    assert (second.amount, second.payee, second.is_transfer) == (
        Decimal("-25.00"),
        "Synthetic Shop",
        False,
    )


@pytest.mark.parametrize(
    ("encoding", "expected"), [(None, "utf-8"), ("cp1252", "cp1252")]
)
def test_from_path_forwards_path_and_encoding(
    monkeypatch: pytest.MonkeyPatch, encoding: str | None, expected: str
) -> None:
    """The loader receives the given path and encoding (utf-8 by default)."""
    # Arrange
    calls: list[tuple[Path, str]] = []

    def fake_load(
        path: Path, encoding: str = "utf-8", **kwargs: Any
    ) -> tuple[list[Any], ParseStats]:
        """Record the call and return an empty load."""
        calls.append((path, encoding))
        return [], ParseStats()

    monkeypatch.setattr(qif_loader, "load_transactions_with_stats", fake_load)
    source = (
        QifTransactionSource.from_path(QIF_PATH)
        if encoding is None
        else QifTransactionSource.from_path(QIF_PATH, encoding)
    )

    # Act
    source.read()

    # Assert
    assert calls == [(QIF_PATH, expected)]


def _txn(payee: str, amount: str, txn_date: date = date(2025, 3, 4)) -> QTransaction:
    """Return a Checking transaction with the given payee, amount, and date."""
    return QTransaction(
        account=QAccount(name="Checking", type="Bank"),
        date=txn_date,
        amount=Decimal(amount),
        payee=payee,
    )


def test_from_transactions_assigns_ordinals_in_source_order() -> None:
    """Identical tuples get ordinals 0 and 1; other tuples start at 0."""
    # Arrange
    first = _txn("Synthetic Store", "-10.00")
    other = _txn("Synthetic Shop", "-10.00")
    repeat = dataclasses.replace(first)

    # Act
    load = QifTransactionSource.from_transactions(
        [first, other, repeat], lines_read=9
    ).read()

    # Assert
    keys = [txn.key for txn in load.transactions]
    base = ("Checking", "Bank", date(2025, 3, 4), Decimal("-10.00"))
    assert keys[0] == transaction_key(*base, "Synthetic Store", "", 0)
    assert keys[1] == transaction_key(*base, "Synthetic Shop", "", 0)
    assert keys[2] == transaction_key(*base, "Synthetic Store", "", 1)
    assert [txn.payee for txn in load.transactions] == [
        "Synthetic Store",
        "Synthetic Shop",
        "Synthetic Store",
    ]


def test_sentinel_date_maps_to_none() -> None:
    """The 1900-01-01 sentinel maps to ``None``; a real date is kept."""
    # Arrange
    undated = _txn("Synthetic Store", "-1.00", date(1900, 1, 1))
    dated = _txn("Synthetic Store", "-1.00", date(2025, 3, 4))

    # Act
    load = QifTransactionSource.from_transactions([undated, dated], lines_read=2).read()

    # Assert
    assert [txn.date for txn in load.transactions] == [None, date(2025, 3, 4)]


def test_transfer_flag_from_bracketed_category(monkeypatch: pytest.MonkeyPatch) -> None:
    """A bracketed category is a transfer; an ordinary category is not."""
    # Arrange
    install_text(monkeypatch, TWO_ACCOUNTS_QIF)

    # Act
    load = QifTransactionSource.from_path(QIF_PATH).read()

    # Assert
    assert [txn.is_transfer for txn in load.transactions] == [False, True]


def test_from_path_reports_parse_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    """Parse errors of the loader are reported and the transaction is kept."""
    # Arrange
    stats = ParseStats(lines_read=4, transactions_parsed=1)
    stats.add_error("bad record")

    def fake_load(
        path: Path, encoding: str = "utf-8", **kwargs: Any
    ) -> tuple[list[Any], ParseStats]:
        """Return one transaction and the stats with one error."""
        return [_txn("Synthetic Store", "-1.00")], stats

    monkeypatch.setattr(qif_loader, "load_transactions_with_stats", fake_load)

    # Act
    load = QifTransactionSource.from_path(QIF_PATH).read()

    # Assert
    assert load.errors == ("bad record",)
    assert len(load.transactions) == 1


def test_no_account_block_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    """A register without an ``!Account`` block reports ``no_account_block``."""
    # Arrange
    install_text(monkeypatch, "!Type:Bank\nD03/04/2025\nT-1.00\nPSynthetic Store\n^\n")

    # Act
    load = QifTransactionSource.from_path(QIF_PATH).read()

    # Assert
    assert load.transactions == ()
    assert load.errors == (NO_ACCOUNT_BLOCK_ERROR,)
    assert NO_ACCOUNT_BLOCK_ERROR == (
        "no_account_block: the QIF text holds no !Account block before its !Type register"
    )


def test_empty_text_reports_no_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """An empty text gives no transaction and no error."""
    # Arrange
    install_text(monkeypatch, "")

    # Act
    load = QifTransactionSource.from_path(QIF_PATH).read()

    # Assert
    assert load.transactions == ()
    assert load.errors == ()


@pytest.mark.parametrize(
    ("lines_read", "errors"), [(3, (NO_ACCOUNT_BLOCK_ERROR,)), (0, ())]
)
def test_from_transactions_uses_lines_read(
    lines_read: int, errors: tuple[str, ...]
) -> None:
    """``lines_read`` decides whether an empty wrap reports ``no_account_block``."""
    # Act
    load = QifTransactionSource.from_transactions([], lines_read=lines_read).read()

    # Assert
    assert load.errors == errors
