"""Detect QIF transfer categories on transactions and split lines.

A QIF transfer names the other account in square brackets (``[Savings]``),
optionally followed by a class (``[Savings]/Class``). The merge apply path and
category auto-match use these predicates to leave transfers unchanged.
"""

from __future__ import annotations

from quicken_helper.data_model.interfaces import ITransaction

__all__ = ["holds_transfer", "is_transfer_category"]


def is_transfer_category(category: str) -> bool:
    """Return whether a category names a QIF transfer account.

    The stripped text must start with ``[`` and contain a ``]`` after at least
    one account-name character, so ``[]``, ``[Savings`` (no closing bracket),
    ``Savings``, and ``Food:[x]`` (bracket not at the start) are not transfers.

    Args:
        category: The category text as stored on a transaction or split line.

    Returns:
        bool: True when the text is a transfer category, otherwise False.
    """
    stripped = category.strip()
    # The closing bracket is searched from index 2 so that at least one
    # character sits between the brackets.
    return stripped.startswith("[") and stripped.find("]", 2) != -1


def holds_transfer(txn: ITransaction) -> bool:
    """Return whether a transaction or any of its split lines is a transfer.

    Args:
        txn: The transaction to inspect; it is not modified.

    Returns:
        bool: True when the transaction category or the category of any split
        line is a transfer category, otherwise False.
    """
    # A transfer at transaction level decides without inspecting the splits.
    if is_transfer_category(txn.category):
        return True
    # Any single transfer split line marks the whole transaction as a transfer.
    return any(is_transfer_category(split.category) for split in txn.splits)
