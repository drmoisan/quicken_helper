"""Synthetic builders and fakes for the categorization tests.

This is a plain helper module, not a ``conftest.py``; it defines no fixture.
Every value is synthetic. No helper creates a file, a thread, a network
connection, or a child process.

- ``txn``: a QIF bank transaction with an amount, a category, and splits.
- ``candidate`` and ``refund_candidate``: items of a matched transaction.
- ``eligible``: an ``EligibleItem`` obtained through ``classify_item``.
"""

from __future__ import annotations

from decimal import Decimal

from quicken_helper.categorization.exclusion import (
    CandidateItem,
    EligibleItem,
    classify_item,
)
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.data_model.q_wrapper import QAccount, QSplit, QTransaction

MERCHANT = "Example Retailer"
ORDER_REF = "example-retailer:SYN-ORDER-0001"


def txn(
    amount: str = "-25.00",
    *,
    category: str = "",
    split_categories: tuple[str, ...] = (),
) -> ITransaction:
    """Return a QIF transaction of account ``Checking``.

    Args:
        amount: Signed amount as decimal text.
        category: The transaction category.
        split_categories: One split line per category, each of amount -1.

    Returns:
        ITransaction: The transaction.
    """
    transaction = QTransaction(
        account=QAccount(name="Checking", type="Bank"),
        amount=Decimal(amount),
        payee="Synthetic Store",
        category=category,
    )
    # One split line per given category.
    for split_category in split_categories:
        transaction.splits.append(QSplit(category=split_category, amount=Decimal(-1)))
    return transaction


def candidate(
    position: int = 0, description: str = "Synthetic widget"
) -> CandidateItem:
    """Return an ordinary item of the synthetic order.

    Args:
        position: The item position in the order.
        description: The item description.

    Returns:
        CandidateItem: The item.
    """
    return CandidateItem(f"{ORDER_REF}:item:{position}", description, MERCHANT)


def refund_candidate(position: int = 0, item_position: int = 0) -> CandidateItem:
    """Return a refund linked to the item at ``item_position``.

    Args:
        position: The refund position in the order.
        item_position: The position of the returned item.

    Returns:
        CandidateItem: The refund item.
    """
    return CandidateItem(
        f"{ORDER_REF}:refund:{position}",
        "Synthetic widget",
        MERCHANT,
        returned_item_ref=f"{ORDER_REF}:item:{item_position}",
    )


def eligible(position: int = 0, description: str = "Synthetic widget") -> EligibleItem:
    """Return an eligible item produced by the exclusion function.

    Args:
        position: The item position in the order.
        description: The item description.

    Returns:
        EligibleItem: The item of an outflow without a transfer or income category.
    """
    result = classify_item(candidate(position, description), txn(), frozenset())
    assert isinstance(result, EligibleItem)
    return result
