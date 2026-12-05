"""The items of matched orders, joined to their matched transactions.

The orders package stores orders and the matches of their targets (charges,
implied charges, and refunds) to bank transactions. The categorizer works on
items, so this module derives, without any I/O:

- ``matched_items``: one ``MatchedItem`` per item of every order that has a
  matched ``charge`` or ``implied`` target, assigned to the transaction of the
  lowest-position such target, and one per matched ``refund`` target, assigned
  to the transaction of that refund and linked to its returned item.
- ``pipeline_items``: the ``PipelineItem`` values of the matched items whose
  transaction is among the loaded transactions.

Item references are stable across runs: ``<retailer>:<order_id>:item:<n>`` for
the item at position ``n`` and ``<retailer>:<order_id>:refund:<n>`` for the
refund at position ``n``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING

from quicken_helper.categorization.exclusion import CandidateItem
from quicken_helper.categorization.pipeline import PipelineItem

if TYPE_CHECKING:
    from quicken_helper.data_model.interfaces import ITransaction
    from quicken_helper.orders.match_repository import MatchRow
    from quicken_helper.orders.model import Order

__all__ = [
    "MatchedItem",
    "item_ref",
    "matched_items",
    "pipeline_items",
    "refund_ref",
]

_REFUND_KIND = "refund"


@dataclass(frozen=True)
class MatchedItem:
    """One item or refund of a matched order.

    Attributes:
        candidate: The item before exclusion.
        transaction_id: The key of the matched transaction.
        purchase_date: The order date.
    """

    candidate: CandidateItem
    transaction_id: str
    purchase_date: date


def item_ref(retailer: str, order_id: str, position: int) -> str:
    """Return the reference of the item at ``position`` of an order.

    Args:
        retailer: The retailer identifier of the order.
        order_id: The order identifier.
        position: The item position in the order.

    Returns:
        str: ``<retailer>:<order_id>:item:<position>``.
    """
    return f"{retailer}:{order_id}:item:{position}"


def refund_ref(retailer: str, order_id: str, position: int) -> str:
    """Return the reference of the refund at ``position`` of an order.

    Args:
        retailer: The retailer identifier of the order.
        order_id: The order identifier.
        position: The refund position in the order.

    Returns:
        str: ``<retailer>:<order_id>:refund:<position>``.
    """
    return f"{retailer}:{order_id}:refund:{position}"


def _order_items(order: Order, matches: Sequence[MatchRow]) -> list[MatchedItem]:
    """Return the matched items of one order.

    Args:
        order: The order.
        matches: The matches of this order's targets.

    Returns:
        list[MatchedItem]: The items of the order in position order when a
        charge or implied target is matched, then one entry per matched refund
        in position order.
    """
    result: list[MatchedItem] = []
    # Split the matches of the order into charge-like and refund targets.
    charges = [row for row in matches if row.target.kind != _REFUND_KIND]
    refunds = [row for row in matches if row.target.kind == _REFUND_KIND]
    if charges:
        # Every item belongs to the transaction of the first matched charge.
        first = min(charges, key=lambda row: (row.target.position, row.target.kind))
        # One entry per item of the order, in position order.
        for position, item in enumerate(order.items):
            result.append(
                MatchedItem(
                    CandidateItem(
                        item_ref(order.retailer, order.order_id, position),
                        item.description,
                        order.retailer,
                    ),
                    first.transaction_key,
                    order.order_date,
                )
            )
    # One entry per matched refund, linked to the item it returns.
    for row in sorted(refunds, key=lambda row: row.target.position):
        position = row.target.position
        # A match of a refund that the order no longer holds is skipped.
        if position >= len(order.refunds):
            continue
        returned = order.refunds[position].item_position
        result.append(
            MatchedItem(
                CandidateItem(
                    refund_ref(order.retailer, order.order_id, position),
                    order.items[returned].description,
                    order.retailer,
                    returned_item_ref=item_ref(
                        order.retailer, order.order_id, returned
                    ),
                ),
                row.transaction_key,
                order.order_date,
            )
        )
    return result


def matched_items(
    orders: Iterable[Order], matches: Iterable[MatchRow]
) -> tuple[MatchedItem, ...]:
    """Return the items and refunds of every matched order.

    Args:
        orders: The stored orders.
        matches: The stored matches of order targets to transactions.

    Returns:
        tuple[MatchedItem, ...]: The matched items in order sequence; an order
        without a match contributes nothing.
    """
    by_order: dict[tuple[str, str], list[MatchRow]] = {}
    # Group the matches by the order of their target.
    for row in matches:
        by_order.setdefault((row.target.retailer, row.target.order_id), []).append(row)
    result: list[MatchedItem] = []
    # Derive the items of each order that has at least one match.
    for order in orders:
        rows = by_order.get((order.retailer, order.order_id))
        if rows:
            result.extend(_order_items(order, rows))
    return tuple(result)


def pipeline_items(
    items: Iterable[MatchedItem], transactions: Mapping[str, ITransaction]
) -> list[PipelineItem]:
    """Return the pipeline items whose matched transaction is loaded.

    Args:
        items: The matched items.
        transactions: The loaded transactions by transaction key.

    Returns:
        list[PipelineItem]: One entry per matched item whose transaction key
        is in ``transactions``, in input order; the other items are omitted,
        because exclusion needs the transaction itself.
    """
    result: list[PipelineItem] = []
    # Keep the items whose transaction is part of the loaded file.
    for item in items:
        transaction = transactions.get(item.transaction_id)
        if transaction is not None:
            result.append(
                PipelineItem(
                    item.candidate,
                    transaction,
                    item.transaction_id,
                    item.purchase_date,
                )
            )
    return result
