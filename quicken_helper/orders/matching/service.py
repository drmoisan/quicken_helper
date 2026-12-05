"""``OrderMatchService``: run matching and apply the manual operations.

The service joins the pure ``match_orders`` with the repositories: a run loads
the stored orders, ``manual`` matches (as pinned pairs), and rejections, reads
the transaction source, matches, and replaces the ``auto`` results. ``pair``
and ``unpair`` apply the owner's manual decisions (OD6).
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from quicken_helper.orders.matching.assign import PinnedPair, match_orders
from quicken_helper.orders.matching.targets import (
    MatchTarget,
    TargetRef,
    charge_sign_amount,
    order_targets,
)
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)

if TYPE_CHECKING:
    from datetime import date

    from quicken_helper.orders.match_repository import MatchRepository
    from quicken_helper.orders.model import Order
    from quicken_helper.orders.repository import OrderRepository
    from quicken_helper.orders.transactions import (
        SourceTransaction,
        TransactionSource,
    )

__all__ = [
    "MATCH_LABEL",
    "ManualMatchError",
    "ManualMatchReason",
    "MatchRunSummary",
    "OrderMatchService",
    "OrderMatchStatus",
]

MATCH_LABEL = "Matching orders"

type ManualMatchReason = Literal[
    "unknown_target",
    "order_excluded",
    "target_already_matched",
    "unknown_transaction",
    "transfer_transaction",
    "transaction_in_use",
    "amount_mismatch",
    "target_not_matched",
]

type OrderMatchStatus = Literal["matched", "partial", "review", "unmatched", "excluded"]


class ManualMatchError(ValueError):
    """Raised when a manual ``pair`` or ``unpair`` is not valid.

    Attributes:
        reason: The protocol reason code of the refusal.
    """

    def __init__(self, reason: ManualMatchReason) -> None:
        """Create the error.

        Args:
            reason: The protocol reason code.
        """
        super().__init__(reason)
        self.reason: ManualMatchReason = reason


@dataclass(frozen=True, kw_only=True)
class MatchRunSummary:
    """The counts of one matching run.

    Attributes:
        matched_count: Every match after the run, ``auto`` and ``manual``.
        ambiguous_count: Reviews with reason ``ambiguous``.
        no_candidate_count: Reviews with reason ``no_candidate``.
        refund_date_unknown_count: Reviews with reason ``refund_date_unknown``.
        excluded_before_start_count: Orders dated before ``sync_start``.
    """

    matched_count: int
    ambiguous_count: int
    no_candidate_count: int
    refund_date_unknown_count: int
    excluded_before_start_count: int


class OrderMatchService:
    """Runs order matching and applies manual pair decisions.

    Usage: construct with both repositories and the sync start date (from the
    settings). The sidecar calls ``run`` in a task and the manual operations
    and read helpers synchronously. Every write goes through the repositories,
    each call in its own transaction.

    Attributes:
        _orders: The order repository.
        _matches: The match repository.
        _sync_start: The first order date that is matched.
    """

    def __init__(
        self,
        order_repository: OrderRepository,
        match_repository: MatchRepository,
        *,
        sync_start: date,
    ) -> None:
        """Create the service.

        Args:
            order_repository: The order repository.
            match_repository: The match repository.
            sync_start: Orders with ``order_date < sync_start`` are excluded.
        """
        self._orders = order_repository
        self._matches = match_repository
        self._sync_start = sync_start

    def run(
        self,
        source: TransactionSource,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> MatchRunSummary:
        """Match the stored orders against a transaction source and persist.

        Args:
            source: The transaction source.
            progress: Receives ``start(3, label="Matching orders")``, one
                ``advance`` after the read, after matching, and after
                persisting, and ``finish`` on every exit path.
            cancellation: Checked immediately before persisting, so a cancelled
                run writes nothing.

        Returns:
            The run counts.

        Raises:
            OperationCancelledError: When the token is cancelled.
        """
        orders = self._orders.list_orders()
        pinned = tuple(
            PinnedPair(row.target, row.transaction_key)
            for row in self._matches.list_matches()
            if row.status == "manual"
        )
        rejections = self._matches.list_rejections()
        progress.start(3, label=MATCH_LABEL)
        try:
            load = source.read(cancellation=cancellation)
            progress.advance()
            result = match_orders(
                orders,
                load.transactions,
                sync_start=self._sync_start,
                pinned=pinned,
                rejections=rejections,
            )
            progress.advance()
            check_cancelled(cancellation)
            self._matches.replace_auto_results(
                result, transactions={txn.key: txn for txn in load.transactions}
            )
            progress.advance()
        finally:
            progress.finish()
        reasons = [review.reason for review in result.reviews]
        return MatchRunSummary(
            matched_count=len(result.pairs) + len(pinned),
            ambiguous_count=reasons.count("ambiguous"),
            no_candidate_count=reasons.count("no_candidate"),
            refund_date_unknown_count=reasons.count("refund_date_unknown"),
            excluded_before_start_count=result.excluded_before_start_count,
        )

    def pair(
        self,
        target: TargetRef,
        transaction_key: str,
        transactions: Sequence[SourceTransaction],
    ) -> None:
        """Pin a target to a transaction as a ``manual`` match (OD6).

        The date window does not apply; every other condition is checked in the
        order of the protocol reason list.

        Args:
            target: The target.
            transaction_key: The key of the transaction to pair.
            transactions: The loaded transactions.

        Raises:
            ManualMatchError: With the first failing reason: ``unknown_target``,
                ``order_excluded``, ``target_already_matched``,
                ``unknown_transaction``, ``transfer_transaction``,
                ``transaction_in_use``, or ``amount_mismatch``. Nothing is
                written then.

        Side effects:
            Stores the ``manual`` match and removes the target's review and the
            pair's rejection.
        """
        order, match_target = self._require_target(target)
        if order.order_date < self._sync_start:
            raise ManualMatchError("order_excluded")
        matches = self._matches.list_matches()
        if any(row.target == target for row in matches):
            raise ManualMatchError("target_already_matched")
        by_key = {txn.key: txn for txn in transactions}
        transaction = by_key.get(transaction_key)
        if transaction is None:
            raise ManualMatchError("unknown_transaction")
        if transaction.is_transfer:
            raise ManualMatchError("transfer_transaction")
        if any(row.transaction_key == transaction_key for row in matches):
            raise ManualMatchError("transaction_in_use")
        if transaction.amount != charge_sign_amount(match_target):
            raise ManualMatchError("amount_mismatch")
        self._matches.pin(target, transaction)

    def unpair(self, target: TargetRef) -> str:
        """Remove a target's match and record a rejection of the pair.

        Args:
            target: The target.

        Returns:
            The transaction key that was unpaired.

        Raises:
            ManualMatchError: ``unknown_target`` or ``target_not_matched``.
        """
        self._require_target(target)
        key = self._matches.unpin(target)
        if key is None:
            raise ManualMatchError("target_not_matched")
        return key

    def order_match_status(
        self,
        order: Order,
        *,
        matched: Collection[TargetRef],
        reviewed: Collection[TargetRef],
    ) -> OrderMatchStatus:
        """Return the derived match status of an order.

        Args:
            order: The order.
            matched: Every target that has a match.
            reviewed: Every target that has a review.

        Returns:
            ``excluded`` before ``sync_start``; ``matched`` when every target is
            paired; ``partial`` when some are; ``review`` when none is paired and
            one is reviewed; otherwise ``unmatched``.
        """
        if order.order_date < self._sync_start:
            return "excluded"
        refs = [target.ref for target in order_targets(order)]
        paired = sum(1 for ref in refs if ref in matched)
        # Routing table: all paired, some paired, none paired with a review, and
        # the rest (no run yet or no target) in that order of precedence.
        if refs and paired == len(refs):
            return "matched"
        if paired:
            return "partial"
        if any(ref in reviewed for ref in refs):
            return "review"
        return "unmatched"

    def review_candidates(
        self, transactions: Sequence[SourceTransaction]
    ) -> tuple[SourceTransaction, ...]:
        """Return the transactions a reviewed target could be paired with.

        Args:
            transactions: The loaded transactions.

        Returns:
            In source order, each transaction that is not a transfer, has a
            date, is not used by a match, and whose amount equals the signed
            expected amount of at least one reviewed target.
        """
        targets = self.targets_by_ref()
        # The signed amounts of the reviewed targets that still exist.
        amounts = {
            charge_sign_amount(targets[review.target])
            for review in self._matches.list_reviews()
            if review.target in targets
        }
        used = {row.transaction_key for row in self._matches.list_matches()}
        # Keep the transactions that a manual pair could accept.
        return tuple(
            txn
            for txn in transactions
            if not txn.is_transfer
            and txn.date is not None
            and txn.key not in used
            and txn.amount in amounts
        )

    def targets_by_ref(self) -> dict[TargetRef, MatchTarget]:
        """Return every target of every stored order by its reference.

        Returns:
            The mapping, including targets of orders before ``sync_start``.
        """
        # Derive the targets of each stored order with the matching rules.
        return {
            target.ref: target
            for order in self._orders.list_orders()
            for target in order_targets(order)
        }

    def _require_target(self, target: TargetRef) -> tuple[Order, MatchTarget]:
        """Return a stored target's order and derived target.

        Args:
            target: The target reference.

        Returns:
            The order and the target.

        Raises:
            ManualMatchError: ``unknown_target`` when the order is not stored or
                has no such target.
        """
        order = self._orders.get_order(target.retailer, target.order_id)
        if order is not None:
            # Find the target among the order's derived targets.
            for match_target in order_targets(order):
                if match_target.ref == target:
                    return order, match_target
        raise ManualMatchError("unknown_target")
