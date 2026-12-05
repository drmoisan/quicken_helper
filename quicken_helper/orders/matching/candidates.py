"""Candidate edges between targets and transactions (matching rules 6 and 7).

This module is pure: it imports no I/O, storage, or sidecar module.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence

from quicken_helper.orders.matching.targets import (
    MatchTarget,
    TargetRef,
    charge_sign_amount,
    in_window,
)
from quicken_helper.orders.transactions import SourceTransaction

__all__ = ["candidate_keys", "is_candidate", "remove_pinned"]


def remove_pinned(
    targets: Sequence[MatchTarget],
    transactions: Sequence[SourceTransaction],
    *,
    pinned_targets: Collection[TargetRef],
    pinned_keys: Collection[str],
) -> tuple[tuple[MatchTarget, ...], tuple[SourceTransaction, ...]]:
    """Remove the targets and transactions of pinned pairs (rule 7).

    Args:
        targets: All targets.
        transactions: All transactions.
        pinned_targets: Targets held by pinned pairs.
        pinned_keys: Transaction keys held by pinned pairs.

    Returns:
        The remaining targets and transactions, in input order.
    """
    remaining_targets = tuple(t for t in targets if t.ref not in pinned_targets)
    remaining_txns = tuple(t for t in transactions if t.key not in pinned_keys)
    return remaining_targets, remaining_txns


def is_candidate(
    target: MatchTarget,
    transaction: SourceTransaction,
    rejected: Collection[tuple[TargetRef, str]],
) -> bool:
    """Return whether a transaction is a candidate of a target (rule 6).

    Pinned transactions are removed before this check by ``remove_pinned``.

    Args:
        target: The target.
        transaction: The transaction.
        rejected: Rejected (target, transaction key) pairs.

    Returns:
        ``True`` when the amount equals the signed expected amount exactly, the
        date is known and in the window, the transaction is not a transfer, and
        the pair is not rejected.
    """
    return (
        transaction.amount == charge_sign_amount(target)
        and in_window(target, transaction.date)
        and not transaction.is_transfer
        and (target.ref, transaction.key) not in rejected
    )


def candidate_keys(
    target: MatchTarget,
    transactions: Sequence[SourceTransaction],
    rejected: Collection[tuple[TargetRef, str]],
) -> tuple[str, ...]:
    """Return the sorted, distinct keys of the target's candidates.

    Args:
        target: The target.
        transactions: The transactions left after pinned removal.
        rejected: Rejected (target, transaction key) pairs.

    Returns:
        The sorted candidate keys.
    """
    # Keep each transaction that passes the candidate rule; keys are unique per load.
    return tuple(
        sorted({t.key for t in transactions if is_candidate(target, t, rejected)})
    )
