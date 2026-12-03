"""Tests for ``quicken_helper.controllers.transfer_guard``.

The predicates are pure, so the tests build in-memory transactions and split
lines only.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.controllers.transfer_guard import (
    holds_transfer,
    is_transfer_category,
)
from quicken_helper.data_model.interfaces import ISplit
from quicken_helper.data_model.q_wrapper import QSplit, QTransaction

TXN_DATE = date(2025, 1, 5)


def make_txn(category: str, split_categories: list[str]) -> QTransaction:
    """Build a transaction with one split line per given category.

    Args:
        category: Top-level category.
        split_categories: Category of each split line, in order.

    Returns:
        QTransaction: The transaction.
    """
    # Give every split line the same synthetic amount; only categories matter here.
    splits: list[ISplit] = [QSplit(name, Decimal("-1")) for name in split_categories]
    return QTransaction(
        date=TXN_DATE,
        amount=Decimal(-len(split_categories)),
        payee="Store",
        category=category,
        splits=splits,
    )


@pytest.mark.parametrize(
    ("category", "expected"),
    [
        ("[Savings]", True),
        (" [Savings] ", True),
        ("[Savings]/Class", True),
        ("[a]", True),
        ("[]", False),
        # A whitespace-only account name is not empty, so it is treated as a transfer.
        ("[ ]", True),
        ("[Savings", False),
        ("Savings", False),
        ("Food:[x]", False),
        ("", False),
    ],
)
def test_is_transfer_category(category: str, expected: bool) -> None:
    """Only a stripped ``[name]`` form with a non-empty name is a transfer."""
    # Act
    result = is_transfer_category(category)

    # Assert
    assert result is expected, f"{category!r} -> {result}, expected {expected}"


def test_holds_transfer_at_transaction_level() -> None:
    """A transfer category on the transaction itself is detected."""
    # Arrange
    txn = make_txn("[Savings]", ["Food"])

    # Act
    result = holds_transfer(txn)

    # Assert
    assert result is True


def test_holds_transfer_at_split_level() -> None:
    """A transfer category on one split line is detected."""
    # Arrange
    txn = make_txn("", ["Food", "[Savings]"])

    # Act
    result = holds_transfer(txn)

    # Assert
    assert result is True


def test_holds_transfer_at_neither_level() -> None:
    """Ordinary categories on the transaction and its splits are not transfers."""
    # Arrange
    txn = make_txn("Misc", ["Food", "Home"])

    # Act
    result = holds_transfer(txn)

    # Assert
    assert result is False


def test_holds_transfer_without_splits() -> None:
    """A transaction with an ordinary category and no splits is not a transfer."""
    # Arrange
    txn = make_txn("Misc", [])

    # Act
    result = holds_transfer(txn)

    # Assert
    assert result is False
