"""Serialization contract tests for ``QTransaction.to_dict`` (issue #34, F2 and N3).

``to_dict`` returns the flat legacy record that the writers and the GUI consume:
the account name, the header code without the ``!Type:`` prefix, the cleared value
only for cleared and reconciled transactions, the check number under ``checknum``,
security values only when a security exists, and ``splits`` as a list of mappings.
The writer test passes the record to ``qif_writer.legacy_write`` with an
in-memory ``io.StringIO`` stream; no file is created.
"""

from __future__ import annotations

import io
from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.data_model.interfaces import EnumClearedStatus, ISplit
from quicken_helper.data_model.q_wrapper.q_account import QAccount
from quicken_helper.data_model.q_wrapper.q_security import QSecurity
from quicken_helper.data_model.q_wrapper.q_split import QSplit
from quicken_helper.data_model.q_wrapper.q_transaction import QTransaction
from quicken_helper.data_model.q_wrapper.qif_header import QifHeader
from quicken_helper.legacy import qif_writer

SECURITY_KEYS = ("security", "price", "quantity", "commission", "transfer_amount")


def make_txn(
    *,
    category: str = "Food",
    cleared: EnumClearedStatus = EnumClearedStatus.UNKNOWN,
    splits: list[ISplit] | None = None,
    security: QSecurity | None = None,
) -> QTransaction:
    """Build a valid transaction with the default account and explicit splits.

    Args:
        category: Top-level category text.
        cleared: Cleared status.
        splits: Explicit split list; ``None`` means an empty list.
        security: Security to attach; ``None`` keeps the default (no security).

    Returns:
        QTransaction: The transaction under test.
    """
    explicit_splits: list[ISplit] = [] if splits is None else splits
    txn = QTransaction(
        date=date(2025, 1, 2),
        amount=Decimal("-5"),
        category=category,
        cleared=cleared,
        splits=explicit_splits,
    )
    # Attach a security only when one is supplied, so the default stays the sentinel.
    if security is not None:
        txn.security = security
    return txn


def test_to_dict_returns_flat_record_for_named_account() -> None:
    """A transaction with a named account serializes to the flat legacy record."""
    # Arrange
    splits: list[ISplit] = []
    txn = QTransaction(
        account=QAccount(name="Checking", type="Bank"),
        type=QifHeader(code="!Type:Bank"),
        date=date(2025, 1, 2),
        amount=Decimal("-5"),
        category="Food",
        action_chk="101",
        cleared=EnumClearedStatus.CLEARED,
        splits=splits,
    )

    # Act
    result = txn.to_dict()

    # Assert
    assert result == {
        "date": "2025-01-02",
        "amount": "-5",
        "category": "Food",
        "account": "Checking",
        "type": "Bank",
        "checknum": "101",
        "cleared": "*",
    }
    # Collect any value that is not plain text (a nested mapping or list).
    nested = [key for key, value in result.items() if not isinstance(value, str)]
    assert nested == []


def test_to_dict_serializes_splits_as_mappings() -> None:
    """``splits`` is a list of split mappings when the transaction holds splits."""
    # Arrange
    txn = make_txn(splits=[QSplit("Food", Decimal("-5"))])

    # Act
    result = txn.to_dict()

    # Assert
    assert result["splits"] == [{"category": "Food", "amount": "-5"}]


@pytest.mark.parametrize(
    ("cleared", "expected"),
    [
        (EnumClearedStatus.RECONCILED, "R"),
        (EnumClearedStatus.NOT_CLEARED, None),
        (EnumClearedStatus.UNKNOWN, None),
    ],
)
def test_to_dict_cleared_forms(
    cleared: EnumClearedStatus, expected: str | None
) -> None:
    """``cleared`` holds ``R`` for reconciled and is absent for not-cleared and unknown."""
    # Arrange
    txn = make_txn(cleared=cleared)

    # Act
    result = txn.to_dict()

    # Assert
    assert result.get("cleared") == expected


def test_to_dict_security_keys_only_when_security_exists() -> None:
    """Security keys appear only for an attached security and only for non-zero values."""
    # Arrange
    with_security = make_txn(
        security=QSecurity(name="ACME", price=Decimal("10"), quantity=Decimal("3"))
    )
    without_security = make_txn()

    # Act
    attached = with_security.to_dict()
    default = without_security.to_dict()

    # Assert
    assert attached["security"] == "ACME"
    assert attached["price"] == "10"
    assert attached["quantity"] == "3"
    assert "commission" not in attached
    assert "transfer_amount" not in attached
    # Collect any security key that leaked into the record of a default security.
    leaked = [key for key in SECURITY_KEYS if key in default]
    assert leaked == []


def test_to_dict_security_without_name_omits_security_key() -> None:
    """A security with values but no name writes its values and no ``security`` key."""
    # Arrange
    txn = make_txn(security=QSecurity(commission=Decimal("1.5")))

    # Act
    result = txn.to_dict()

    # Assert
    assert "security" not in result
    assert result["commission"] == "1.5"


def test_to_dict_split_transaction_with_blank_category() -> None:
    """A split transaction with a blank category serializes without raising."""
    # Arrange
    txn = make_txn(category="", splits=[QSplit("Food", Decimal("-5"))])

    # Act
    result = txn.to_dict()

    # Assert
    assert result["category"] == ""
    assert result["amount"] == "-5"


def test_legacy_write_prints_flat_record() -> None:
    """The record of a cleared, split bank transaction prints as valid QIF lines."""
    # Arrange
    splits: list[ISplit] = [QSplit("Food", Decimal("-5"))]
    txn = QTransaction(
        account=QAccount(name="Checking", type="Bank"),
        type=QifHeader(code="!Type:Bank"),
        date=date(2025, 1, 2),
        amount=Decimal("-5"),
        cleared=EnumClearedStatus.CLEARED,
        splits=splits,
    )
    record = txn.to_dict()
    out = io.StringIO()

    # Act
    qif_writer.legacy_write(None, None, out, record)

    # Assert
    lines = out.getvalue().splitlines()
    # Check each account-block, type-header, and cleared-status line in turn.
    for expected in ("!Account", "NChecking", "TBank", "^", "!Type:Bank", "C*"):
        assert expected in lines
    assert "SFood" in lines
    assert "$-5" in lines
    # Collect any line that shows a nested structure or an enum repr.
    malformed = [
        line
        for line in lines
        if "{" in line or "[" in line or "EnumClearedStatus" in line
    ]
    assert malformed == []
