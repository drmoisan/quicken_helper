"""The pure matching entry point ``match_orders`` (matching rules 8 to 11).

Matching builds the bipartite candidate graph between targets and transaction
keys. A connected component of exactly one target and one key is paired; every
target of a larger component is reported ``ambiguous`` with its own candidate
keys; a target without a candidate is reported ``no_candidate``; and a refund
without a date is reported ``refund_date_unknown``. The result is sorted, so it
is equal for every permutation of the inputs.

This module is pure: it imports no I/O, storage, or sidecar module.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal

from quicken_helper.orders.matching.candidates import candidate_keys, remove_pinned
from quicken_helper.orders.matching.targets import MatchTarget, TargetRef, build_targets
from quicken_helper.orders.model import Order
from quicken_helper.orders.transactions import SourceTransaction

__all__ = [
    "MatchPair",
    "MatchResult",
    "PinnedPair",
    "Rejection",
    "ReviewItem",
    "ReviewReason",
    "match_orders",
]

type ReviewReason = Literal["ambiguous", "no_candidate", "refund_date_unknown"]


@dataclass(frozen=True, order=True)
class PinnedPair:
    """A manual pair that matching keeps and does not re-evaluate.

    Attributes:
        target: The paired target.
        transaction_key: The paired transaction key.
    """

    target: TargetRef
    transaction_key: str


@dataclass(frozen=True, order=True)
class Rejection:
    """A (target, transaction key) pair that matching never proposes.

    Attributes:
        target: The target.
        transaction_key: The rejected transaction key.
    """

    target: TargetRef
    transaction_key: str


@dataclass(frozen=True, order=True)
class MatchPair:
    """One automatic pair of a target and a transaction.

    Attributes:
        target: The target.
        transaction_key: The paired transaction key.
    """

    target: TargetRef
    transaction_key: str


@dataclass(frozen=True, order=True)
class ReviewItem:
    """A target that matching could not pair with certainty.

    Attributes:
        target: The target.
        reason: ``ambiguous``, ``no_candidate``, or ``refund_date_unknown``.
        candidate_keys: The sorted candidate keys (empty unless ambiguous).
    """

    target: TargetRef
    reason: ReviewReason
    candidate_keys: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class MatchResult:
    """The result of one matching run.

    Attributes:
        pairs: Automatic pairs sorted by target.
        reviews: Review items sorted by target.
        excluded_before_start_count: Orders excluded as dated before the start.
    """

    pairs: tuple[MatchPair, ...]
    reviews: tuple[ReviewItem, ...]
    excluded_before_start_count: int


def match_orders(
    orders: Sequence[Order],
    transactions: Sequence[SourceTransaction],
    *,
    sync_start: date,
    pinned: Sequence[PinnedPair] = (),
    rejections: Sequence[Rejection] = (),
) -> MatchResult:
    """Pair order targets with transactions.

    Args:
        orders: The orders to match.
        transactions: The loaded transactions.
        sync_start: The first order date that is matched.
        pinned: Manual pairs; their targets and keys take no part.
        rejections: Rejected (target, key) pairs.

    Returns:
        The sorted pairs and reviews and the excluded-order count.
    """
    all_targets, excluded = build_targets(orders, sync_start=sync_start)
    targets, txns = remove_pinned(
        all_targets,
        transactions,
        pinned_targets={pair.target for pair in pinned},
        pinned_keys={pair.transaction_key for pair in pinned},
    )
    rejected = {(item.target, item.transaction_key) for item in rejections}
    edges = {target.ref: candidate_keys(target, txns, rejected) for target in targets}
    component_of = _components(edges)
    pairs: list[MatchPair] = []
    reviews: list[ReviewItem] = []
    # Route each target by its window and its component shape.
    for target in targets:
        reviews_or_pair = _classify(target, edges, component_of)
        if isinstance(reviews_or_pair, MatchPair):
            pairs.append(reviews_or_pair)
        else:
            reviews.append(reviews_or_pair)
    return MatchResult(
        pairs=tuple(sorted(pairs)),
        reviews=tuple(sorted(reviews)),
        excluded_before_start_count=excluded,
    )


def _classify(
    target: MatchTarget,
    edges: dict[TargetRef, tuple[str, ...]],
    component_of: dict[str, tuple[int, int]],
) -> MatchPair | ReviewItem:
    """Return the pair or review item of one target.

    Args:
        target: The target.
        edges: Candidate keys per target.
        component_of: Per key, the target and key counts of its component.

    Returns:
        A ``MatchPair`` for a one-target, one-key component, otherwise a review.
    """
    keys = edges[target.ref]
    # A refund without a date has no window, so it can never be auto-paired.
    if target.window_start is None:
        return ReviewItem(target.ref, "refund_date_unknown", ())
    if not keys:
        return ReviewItem(target.ref, "no_candidate", ())
    # Only a component of exactly one target and one key is certain.
    if len(keys) == 1 and component_of[keys[0]] == (1, 1):
        return MatchPair(target.ref, keys[0])
    return ReviewItem(target.ref, "ambiguous", keys)


def _components(edges: dict[TargetRef, tuple[str, ...]]) -> dict[str, tuple[int, int]]:
    """Return, for each candidate key, the target and key counts of its component.

    Components are found with a union-find over targets and keys.

    Args:
        edges: Candidate keys per target.

    Returns:
        A mapping from key to (target count, key count) of its component.
    """
    parent: dict[object, object] = {}

    def find(node: object) -> object:
        """Return the root of ``node``, compressing the path."""
        parent.setdefault(node, node)
        # Walk to the root, halving the path on the way.
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    # Union every target with each of its candidate keys.
    for ref, keys in edges.items():
        # Join this target's component with the component of each candidate key.
        for key in keys:
            parent[find(ref)] = find(("key", key))
    targets_per_root: dict[object, int] = {}
    keys_per_root: dict[object, int] = {}
    # Count the targets with at least one edge and the keys of each component.
    for ref, keys in edges.items():
        if keys:
            root = find(ref)
            targets_per_root[root] = targets_per_root.get(root, 0) + 1
    # Gather every distinct candidate key across all targets.
    key_set = {key for keys in edges.values() for key in keys}
    # Count the keys of each component.
    for key in key_set:
        root = find(("key", key))
        keys_per_root[root] = keys_per_root.get(root, 0) + 1
    # Map each key to its component's counts.
    return {
        key: (targets_per_root[find(("key", key))], keys_per_root[find(("key", key))])
        for key in key_set
    }
