"""Unit tests for the classification of ``!Account`` blocks by QifFileParserEmitter.

A single account block (``!Account``, any number of field lines, ``^``) that is
followed by a transaction-type header belongs to the transaction section, while
an account list stays in the account section. The tests cover emitted text
round trips, ``break_into_sections`` classification rows, and a realistic file.
Every test works on in-memory text; no file is read or written.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import cast

import pytest

from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.data_model.q_wrapper import (
    QAccount,
    QifHeader,
    QTransaction,
)
from quicken_helper.data_model.q_wrapper.q_file import QuickenFile
from quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter import (
    QifFileParserEmitter,
)


def _parse_transactions(text: str) -> list[QTransaction]:
    """Parse ``text`` with a new parser and return its transactions as QTransaction.

    Args:
        text: QIF text to parse.

    Returns:
        list[QTransaction]: The parsed transactions in input order.
    """
    transactions: list[ITransaction] = list(
        QifFileParserEmitter().parse(text).transactions
    )
    return cast("list[QTransaction]", transactions)


def _bank_transaction(account: QAccount, amount: str) -> QTransaction:
    """Return a categorized transaction of ``account`` with a fixed date.

    Args:
        account: The account the transaction belongs to.
        amount: The transaction amount as decimal text.

    Returns:
        QTransaction: A transaction whose header matches the account type.
    """
    return QTransaction(
        account=account,
        type=QifHeader(code=f"!Type:{account.type}"),
        date=date(2024, 1, 2),
        amount=Decimal(amount),
        category="Food",
    )


# --------------------------
# Emitted text round trips
# --------------------------


def test_bank_round_trip_through_account_block() -> None:
    """A bank transaction emitted with its account block parses back equal.

    The category line is ``L--Split--/Trip`` because ``emit_category`` writes
    that value for a transaction with splits, so the re-parsed category equals
    the first.
    """
    # Arrange
    text = (
        "!Account\nNChecking\nTBank\nDMain account\n^\n!Type:Bank\n"
        "D01/02/2024\nT-30\nC*\nPCoffee Shop\nMLunch\nL--Split--/Trip\n"
        "SFood/Trip\nElunch\n$-10\nSGas\n$-20\n^\n"
    )
    parsed = _parse_transactions(text)
    assert len(parsed) == 1, "the account-block input must yield one transaction"
    first = parsed[0]
    emitted = first.emit_qif(with_account=True, with_type=True) + "\n"

    # Act
    reparsed = _parse_transactions(emitted)

    # Assert
    assert len(reparsed) == 1, "the emitted transaction must parse again"
    assert reparsed[0] == first, "the re-parsed transaction must equal the first"


def test_emit_transactions_two_accounts_reparse() -> None:
    """Transactions of two accounts emitted by QuickenFile parse back in order."""
    # Arrange
    checking = QAccount(name="Checking", type="Bank")
    card = QAccount(name="Card", type="CCard")
    quicken_file = QuickenFile(
        transactions=[
            _bank_transaction(checking, "-5"),
            _bank_transaction(checking, "-6"),
            _bank_transaction(card, "-7"),
        ]
    )

    # Act
    reparsed = _parse_transactions(quicken_file.emit_transactions())

    # Assert
    assert len(reparsed) == 3, "every emitted transaction must parse again"
    # Project each parsed transaction to its account name, in input order.
    names = [t.account.name for t in reparsed]
    assert names == ["Checking", "Checking", "Card"]


# --------------------------
# break_into_sections: single account blocks
# --------------------------


@pytest.mark.parametrize(
    "lines",
    [
        pytest.param(
            ["!Account", "NChecking", "TBank", "^", "!Type:Bank", "T1", "^"],
            id="n-t-control",
        ),
        pytest.param(
            ["!Account", "NChecking", "TBank", "D", "^", "!Type:Bank", "T1", "^"],
            id="n-t-d",
        ),
        pytest.param(
            ["!Account", "NChecking", "TBank", "DMain", "^", "!Type:Bank", "T1", "^"],
            id="n-t-d-text",
        ),
        pytest.param(
            ["!Account", "NCard", "TBank", "D", "L500", "^", "!Type:Bank", "T1", "^"],
            id="n-t-d-l",
        ),
        pytest.param(
            [
                "!Account",
                "NChecking",
                "TBank",
                "/01/02/2024",
                "$5.25",
                "^",
                "!Type:Bank",
                "T1",
                "^",
            ],
            id="n-t-balance",
        ),
        pytest.param(
            ["!Account", "NChecking", "^", "!Type:Bank", "T1", "^"],
            id="n-only",
        ),
        pytest.param(
            ["!Account", "NChecking", "TBank", "^", "!type:bank", "T1", "^"],
            id="lower-case-header",
        ),
        pytest.param(
            ["!Account", "NCard", "TCCard", "D", "^", "!Type:CCard", "T1", "^"],
            id="ccard",
        ),
        pytest.param(
            ["!Account", "NBroker", "TInvst", "D", "^", "!Type:Invst", "T1", "^"],
            id="invst",
        ),
        pytest.param(
            ["!Account", "NHouse", "TOth A", "D", "^", "!Type:Oth A", "T1", "^"],
            id="oth-a",
        ),
    ],
)
def test_account_block_classified_as_transaction(lines: list[str]) -> None:
    """A single account block before a transaction header opens the transaction section."""
    # Arrange
    parser = QifFileParserEmitter()

    # Act
    sections = parser.break_into_sections(lines)

    # Assert
    assert "Account" not in sections, f"no account list expected for {lines!r}"
    assert "Transaction" in sections, f"a transaction section expected for {lines!r}"
    assert sections["Transaction"][0] == "!Account", "the slice must start at the block"


# --------------------------
# break_into_sections: account lists
# --------------------------


@pytest.mark.parametrize(
    "lines",
    [
        pytest.param(
            [
                "!Account",
                "NChecking",
                "TBank",
                "DMain",
                "L100",
                "/01/02/2024",
                "$5.25",
                "^",
                "NCard",
                "TCCard",
                "^",
            ],
            id="multi-record-control",
        ),
        pytest.param(
            ["!Account", "NChecking", "TBank", "^"],
            id="one-record-end-of-input-control",
        ),
        pytest.param(
            ["!Account", "NChecking", "TBank", "^", "!Clear:AutoSwitch"],
            id="one-record-clear-autoswitch-control",
        ),
        pytest.param(
            ["!Account", "NChecking", "TBank", "DMain", "^", "!Type:Cat", "NFood", "^"],
            id="one-record-cat-offset-5-control",
        ),
        pytest.param(
            [
                "!Option:AutoSwitch",
                "!Account",
                "NChecking",
                "TBank",
                "^",
                "NCard",
                "TCCard",
                "^",
                "!Clear:AutoSwitch",
            ],
            id="option-autoswitch-control",
        ),
        pytest.param(
            ["!Account", "NChecking", "TBank", "!Type:Bank", "D01/02/2024", "T1", "^"],
            id="no-caret-before-header-control",
        ),
        pytest.param(
            ["!Account", "NChecking", "TBank"],
            id="no-caret-end-of-input-control",
        ),
        pytest.param(
            ["!Account", "NChecking", "TBank", "^", "!Type:Cat", "NFood", "^"],
            id="one-record-cat-offset-4",
        ),
    ],
)
def test_account_list_stays_account(lines: list[str]) -> None:
    """An account list, or a block not followed by a transaction header, stays an account section."""
    # Arrange
    parser = QifFileParserEmitter()

    # Act
    sections = parser.break_into_sections(lines)

    # Assert
    assert "Account" in sections, f"an account section expected for {lines!r}"
    assert sections["Account"][0] == lines[0], "the slice must start at the block"


# --------------------------
# Realistic file
# --------------------------


def test_parse_full_file_with_account_list_and_register() -> None:
    """An account list and a register block in one file yield both accounts and transactions."""
    # Arrange
    text = (
        "!Option:AutoSwitch\n!Account\n"
        "NChecking\nTBank\nDMain account\nL100\n$5.25\n^\n"
        "NCard\nTCCard\nDVisa\nL500\n$-20\n^\n"
        "!Clear:AutoSwitch\n"
        "!Account\nNChecking\nTBank\nDMain\n^\n!Type:Bank\n"
        "D01/02/2024\nT-5\nPCoffee\nLFood\n^\n"
        "D01/03/2024\nT-6\nPBakery\nLFood\n^\n"
    )

    # Act
    result = QifFileParserEmitter().parse(text)

    # Assert
    # Project each parsed list account and transaction to its account name.
    account_names = [a.name for a in result.accounts]
    transaction_accounts = [t.account.name for t in result.transactions]
    assert account_names == ["Checking", "Card"], "both list accounts expected"
    assert transaction_accounts == [
        "Checking",
        "Checking",
    ], "both transactions expected"
