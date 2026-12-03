"""Unit tests for transaction parsing of QifFileParserEmitter through parse().

Each test builds an in-memory QIF string with the account header form
``!Account / N<name> / T<type> / ^ / !Type:<type>`` and parses it; one test
also parses the text that ``QTransaction.emit_qif`` emits. No file is read or
written.
"""

from __future__ import annotations

import datetime
from decimal import Decimal
from typing import cast

import pytest

from quicken_helper.data_model.interfaces import EnumClearedStatus, ITransaction
from quicken_helper.data_model.q_wrapper import QSecurity, QSplit, QTransaction
from quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter import (
    QifFileParserEmitter,
)


def _header(name: str = "Checking", account_type: str = "Bank") -> str:
    """Return an account header block followed by its ``!Type:`` line."""
    return f"!Account\nN{name}\nT{account_type}\n^\n!Type:{account_type}\n"


def _parse_transactions(text: str) -> list[QTransaction]:
    """Parse ``text`` with a new parser and return its transactions as QTransaction."""
    transactions: list[ITransaction] = list(
        QifFileParserEmitter().parse(text).transactions
    )
    return cast("list[QTransaction]", transactions)


def test_parse_bank_transaction_maps_fields() -> None:
    """Every bank field code is mapped onto the transaction and its account."""
    text = (
        _header() + "D01/02/2024\nT-12.34\nPCoffee Shop\nMLatte\nN101\nLFood\nC*\n^\n"
    )

    result = _parse_transactions(text)

    assert len(result) == 1, "one transaction expected"
    txn = result[0]
    assert txn.date == datetime.date(2024, 1, 2)
    assert txn.amount == Decimal("-12.34")
    assert isinstance(txn.amount, Decimal), "amount must be a Decimal"
    assert (txn.payee, txn.memo, txn.action_chk) == ("Coffee Shop", "Latte", "101")
    assert txn.category == "Food"
    assert txn.cleared == EnumClearedStatus.CLEARED
    assert txn.account.name == "Checking"
    assert (
        txn.type.code == "!Type:Bank"
    ), "header code must be carried on the transaction"


def test_parse_category_with_slash_sets_category_and_tag() -> None:
    """A category value with a slash is split into category and tag."""
    text = _header() + "D01/02/2024\nT1\nLFood/Trip\n^\n"

    result = _parse_transactions(text)

    assert [(t.category, t.tag) for t in result] == [("Food", "Trip")]


def test_parse_transaction_without_cleared_field_is_not_cleared() -> None:
    """A transaction with no C line defaults to NOT_CLEARED."""
    text = _header() + "D01/02/2024\nT1\n^\n"

    result = _parse_transactions(text)

    assert [t.cleared for t in result] == [EnumClearedStatus.NOT_CLEARED]


def test_parse_splits_builds_split_list() -> None:
    """Each S line opens a split; E and $ lines fill its memo and amount."""
    text = (
        _header()
        + "D01/02/2024\nT-30\nLFood\nSFood\nEgroceries\n$-10\nSGas/Trip\nEfuel\n$-20\n^\n"
    )

    result = _parse_transactions(text)

    splits = cast("list[QSplit]", list(result[0].splits))
    # Project each split to the fields the parser fills, in input order.
    observed = [(s.category, s.tag, s.memo, s.amount) for s in splits]
    assert observed == [
        ("Food", "", "groceries", Decimal("-10")),
        ("Gas", "Trip", "fuel", Decimal("-20")),
    ]


def test_parse_split_without_amount_raises_value_error() -> None:
    """A split with no $ line cannot be constructed and raises ValueError."""
    text = _header() + "D01/02/2024\nT-30\nSFood\nEgroceries\n^\n"

    with pytest.raises(ValueError, match="Error constructing ISplit"):
        _parse_transactions(text)


def test_parse_investment_transaction_accepts_security_fields() -> None:
    """Y, I, Q, and O lines are accepted for an investment account."""
    text = _header("Brokerage", "Invst") + "D01/02/2024\nT-30\nYACME\nI10\nQ3\nO1\n^\n"

    result = _parse_transactions(text)

    assert len(result) == 1, "the investment transaction must parse"
    txn = result[0]
    assert txn.amount == Decimal("-30")
    assert txn.type.code == "!Type:Invst"
    assert txn.account.name == "Brokerage"
    assert txn.security == QSecurity(
        name="ACME",
        price=Decimal("10"),
        quantity=Decimal("3"),
        commission=Decimal("1"),
    )
    assert txn.security_exists() is True


def test_investment_security_survives_emit_and_reparse() -> None:
    """A parsed transaction emitted with its account block parses back unchanged.

    The transaction is emitted with ``emit_qif(with_account=True,
    with_type=True)``, so the output carries its own ``!Account`` block (with
    the ``D`` line that ``QAccount.qif_entry`` writes) and ``!Type:`` header,
    and the re-parse must yield one transaction equal to the first.
    """
    # Arrange
    text = _header("Brokerage", "Invst") + "D01/02/2024\nT-30\nYACME\nI10\nQ3\nO1\n^\n"
    first = _parse_transactions(text)[0]
    emitted = first.emit_qif(with_account=True, with_type=True) + "\n"

    # Act
    reparsed = _parse_transactions(emitted)

    # Assert
    assert len(reparsed) == 1, "the emitted transaction must parse again"
    assert reparsed[0] == first, "the re-parsed transaction must equal the first"
    expected = QSecurity(
        name="ACME",
        price=Decimal("10"),
        quantity=Decimal("3"),
        commission=Decimal("1"),
    )
    assert reparsed[0].security == expected
    assert reparsed[0].security == first.security
    assert reparsed[0].security_exists() is True


def test_parse_malformed_security_value_raises() -> None:
    """A non-numeric security price reaches the ISecurity construction error branch."""
    # Arrange
    text = _header("Brokerage", "Invst") + "D01/02/2024\nT-30\nYACME\nIabc\n^\n"

    # Act / Assert
    with pytest.raises(ValueError, match="Error constructing ISecurity"):
        _parse_transactions(text)


def test_parse_transaction_rejects_unknown_field_code() -> None:
    """A transaction line with an unmapped code raises ValueError."""
    text = _header() + "D01/02/2024\nZbad\n^\n"

    with pytest.raises(ValueError, match="Unknown field code Z"):
        _parse_transactions(text)


def test_parse_cleared_value_rejects_unknown_character() -> None:
    """An unrecognized cleared character raises ValueError."""
    text = _header() + "D01/02/2024\nT1\nCQ\n^\n"

    with pytest.raises(ValueError, match="Unknown cleared status character: Q"):
        _parse_transactions(text)


def test_parse_multiple_account_blocks_assigns_each_transaction_its_account() -> None:
    """Transactions under each account header carry that header's account."""
    text = (
        _header("Alpha")
        + "D01/02/2024\nT1\n^\n"
        + _header("Beta", "CCard")
        + "D01/03/2024\nT2\n^\nD01/04/2024\nT3\n^\n"
    )

    result = _parse_transactions(text)

    # Pair each transaction's account name with its amount to check assignment.
    observed = [(t.account.name, t.type.code, t.amount) for t in result]
    assert observed == [
        ("Alpha", "!Type:Bank", Decimal("1")),
        ("Beta", "!Type:CCard", Decimal("2")),
        ("Beta", "!Type:CCard", Decimal("3")),
    ]


def test_parse_account_header_without_transactions_yields_no_transactions() -> None:
    """An account header with an empty body produces no transactions."""
    result = _parse_transactions(_header())

    assert result == [], "an empty transaction body must yield no transactions"
