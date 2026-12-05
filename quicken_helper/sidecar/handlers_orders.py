"""Handlers of the ``orders.*`` methods of the sidecar protocol.

Methods: ``orders.list``, ``orders.get``, ``orders.match.run`` (long-running),
``orders.match.list``, ``orders.match.pair``, and ``orders.match.unpair``.

Rules (spec ``## Protocol surface``):

- The orders backend is built on the first ``orders.*`` request and cached in
  the session state; storage that is not ready is -32002 (``storage``).
- ``orders.match.run`` and ``orders.match.pair`` read the transactions of the
  QIF loaded by ``session.load_qif``; without one they are -32002
  (``qif_loaded``), the data form of ``match.transactions.run``.
- ``orders.match.run`` reads the loaded QIF synchronously first and answers
  -32004 (``reason`` ``no_account_block``) without starting a task when the
  text has lines but produced no transaction.
- A refused manual operation and an unknown order are -32602 with ``data``
  ``{"param", "reason"}``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from quicken_helper.orders.matching.service import ManualMatchError
from quicken_helper.orders.qif_source import (
    NO_ACCOUNT_BLOCK_ERROR,
    QifTransactionSource,
)
from quicken_helper.sidecar.framing import (
    INPUT_PARSE_ERROR,
    INVALID_STATE,
    JsonObject,
    RpcError,
)
from quicken_helper.sidecar.payloads import invalid_param
from quicken_helper.sidecar.payloads_orders import (
    read_match_list_params,
    read_match_pair_params,
    read_match_run_params,
    read_match_unpair_params,
    read_orders_get_params,
    read_orders_list_params,
    serialize_candidate,
    serialize_match_row,
    serialize_order_detail,
    serialize_order_summary,
    serialize_review_row,
)

if TYPE_CHECKING:
    from quicken_helper.orders.matching.assign import ReviewItem
    from quicken_helper.orders.matching.targets import TargetRef
    from quicken_helper.sidecar.context import (
        Handler,
        HandlerContext,
        OrdersBackend,
        SidecarState,
    )
    from quicken_helper.sidecar.tasks import DeferredStart
    from quicken_helper.utilities.progress import CancellationToken, ProgressReporter

# Refusal reasons that concern the transaction rather than the target.
_TRANSACTION_REASONS = frozenset(
    {
        "unknown_transaction",
        "transfer_transaction",
        "transaction_in_use",
        "amount_mismatch",
    }
)


def _backend(context: HandlerContext) -> OrdersBackend:
    """Return the cached orders backend, building it on first use (-32002 storage)."""
    return context.state.require_orders(context.services.orders_backend)


def _qif_source(state: SidecarState) -> QifTransactionSource:
    """Return a transaction source over the loaded QIF.

    Raises:
        RpcError: -32002 with ``required`` ``qif_loaded`` when no QIF is loaded.
    """
    if state.data.qif_path is None:
        raise RpcError(INVALID_STATE, data={"required": "qif_loaded"})
    stats = state.data.qif_stats
    return QifTransactionSource.from_transactions(
        state.data.qif_txns, lines_read=0 if stats is None else stats.lines_read
    )


def _manual_error(error: ManualMatchError) -> RpcError:
    """Return the -32602 error of a refused manual operation."""
    param = "transaction_key" if error.reason in _TRANSACTION_REASONS else ""
    return invalid_param(param, error.reason)


def _review_rows(
    backend: OrdersBackend, reviews: tuple[ReviewItem, ...]
) -> list[JsonObject]:
    """Serialize reviews with the expected amount of each target."""
    targets = backend.service.targets_by_ref()
    # Each stored review names a target of a stored order (updates drop reviews).
    return [serialize_review_row(r, targets[r.target].expected_amount) for r in reviews]


def _matched_and_reviewed(
    backend: OrdersBackend,
) -> tuple[set[TargetRef], set[TargetRef]]:
    """Return the matched and the reviewed targets."""
    matched = {row.target for row in backend.matches.list_matches()}
    reviewed = {review.target for review in backend.matches.list_reviews()}
    return matched, reviewed


def handle_orders_list(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``orders.list``: order summaries, optionally filtered by status.

    Raises:
        RpcError: -32602 for invalid params; -32002 when storage is not ready.
    """
    wanted = read_orders_list_params(params)
    backend = _backend(context)
    matched, reviewed = _matched_and_reviewed(backend)
    summaries: list[JsonObject] = []
    # Derive each order's status and keep it unless the filter excludes it.
    for order in backend.orders.list_orders():
        status = backend.service.order_match_status(
            order, matched=matched, reviewed=reviewed
        )
        if wanted is None or status == wanted:
            summaries.append(serialize_order_summary(order, status))
    return {"orders": summaries}


def handle_orders_get(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``orders.get``: the detail of one order.

    Raises:
        RpcError: -32602 for invalid params or an unknown order (``reason``
            ``unknown_order``); -32002 when storage is not ready.
    """
    retailer, order_id = read_orders_get_params(params)
    backend = _backend(context)
    order = backend.orders.get_order(retailer, order_id)
    if order is None:
        raise invalid_param("order_id", "unknown_order")
    matched, reviewed = _matched_and_reviewed(backend)
    status = backend.service.order_match_status(
        order, matched=matched, reviewed=reviewed
    )
    identity = (retailer, order_id)
    # Keep the match and review rows of this order only.
    matches = [
        row
        for row in backend.matches.list_matches()
        if (row.target.retailer, row.target.order_id) == identity
    ]
    reviews = tuple(
        review
        for review in backend.matches.list_reviews()
        if (review.target.retailer, review.target.order_id) == identity
    )
    return {
        "order": serialize_order_detail(
            order, status, matches=matches, reviews=_review_rows(backend, reviews)
        )
    }


def handle_match_run(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``orders.match.run`` over the loaded QIF.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for any param; -32002 without a loaded QIF or ready
            storage; -32004 (``no_account_block``) before any task starts.
    """
    read_match_run_params(params)
    source = _qif_source(context.state)
    backend = _backend(context)
    load = source.read()
    if NO_ACCOUNT_BLOCK_ERROR in load.errors:
        raise RpcError(
            INPUT_PARSE_ERROR,
            data={"reason": "no_account_block", "detail": NO_ACCOUNT_BLOCK_ERROR},
        )

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Run the match service and return its counts."""
        summary = backend.service.run(source, progress=progress, cancellation=token)
        return {
            "matched_count": summary.matched_count,
            "ambiguous_count": summary.ambiguous_count,
            "no_candidate_count": summary.no_candidate_count,
            "refund_date_unknown_count": summary.refund_date_unknown_count,
            "excluded_before_start_count": summary.excluded_before_start_count,
        }

    return context.tasks.begin(operation)


def handle_match_list(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``orders.match.list``: matches, reviews, and review candidates.

    ``candidates`` is empty when no QIF is loaded.

    Raises:
        RpcError: -32602 for any param; -32002 when storage is not ready.
    """
    read_match_list_params(params)
    backend = _backend(context)
    candidates: list[JsonObject] = []
    # Candidates come from the loaded QIF only; without one the list stays empty.
    if context.state.data.qif_path is not None:
        loaded = _qif_source(context.state).read().transactions
        candidates = [
            serialize_candidate(txn)
            for txn in backend.service.review_candidates(loaded)
        ]
    return {
        "matches": [serialize_match_row(r) for r in backend.matches.list_matches()],
        "reviews": _review_rows(backend, backend.matches.list_reviews()),
        "candidates": candidates,
    }


def handle_match_pair(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Pin a target to a loaded transaction as ``manual``; return the matches.

    Raises:
        RpcError: -32602 for invalid params or a refused pair (``reason`` from
            the seven pair reasons); -32002 without a loaded QIF or storage.
    """
    pair = read_match_pair_params(params)
    source = _qif_source(context.state)
    backend = _backend(context)
    try:
        backend.service.pair(
            pair.target, pair.transaction_key, source.read().transactions
        )
    except ManualMatchError as error:
        raise _manual_error(error) from error
    return {"matches": [serialize_match_row(r) for r in backend.matches.list_matches()]}


def handle_match_unpair(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Remove a target's match and record a rejection; return the matches.

    Raises:
        RpcError: -32602 for invalid params, ``unknown_target``, or
            ``target_not_matched``; -32002 when storage is not ready.
    """
    target = read_match_unpair_params(params)
    backend = _backend(context)
    try:
        backend.service.unpair(target)
    except ManualMatchError as error:
        raise _manual_error(error) from error
    return {"matches": [serialize_match_row(r) for r in backend.matches.list_matches()]}


# Method table of this module, merged into the dispatcher's table.
ORDERS_HANDLERS: dict[str, Handler] = {
    "orders.list": handle_orders_list,
    "orders.get": handle_orders_get,
    "orders.match.run": handle_match_run,
    "orders.match.list": handle_match_list,
    "orders.match.pair": handle_match_pair,
    "orders.match.unpair": handle_match_unpair,
}
