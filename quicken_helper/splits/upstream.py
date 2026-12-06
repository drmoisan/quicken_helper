"""Adapter from the stored orders, matches, and categorization results to the builder.

The merged upstream interfaces are narrower than the split builder model
(reconciliation A3 and A4), so this module converts them without any I/O:

- Items are keyed by the categorizer's ``item_ref(retailer, order_id,
  position)``, and the order-line sequence is the item position. A refund
  build keys its returned item by ``refund_ref(retailer, order_id, refund
  position)``, the reference the categorizer stores for a refund.
- Fee lines: the order-level ``fees`` scalar becomes at most one fee line of
  kind ``unknown``, so the builder treats it as a fee and flags
  ``fee_kinds_unknown`` (SB10); ``discounts`` becomes one negative
  ``discount`` line. The merged model never supplies a tip, a deposit, a
  taxable flag, or a charge item link, so none is produced.
- Results are indexed by ``item_ref`` over every transaction (a multi-charge
  order stores its item results under the lowest matched charge only), the
  recorded manual corrections are overlaid (a corrected item takes the manual
  category and carries no flag), ``low_confidence`` maps to
  ``item_low_confidence``, ``date_rule_review`` to ``item_review``, and an item
  without a category gets ``ItemCategory(category=None)`` (``missing_category``).
- Omitted order scalars pass through as ``None`` for the SB11 rules.
- The transaction date and payee come from the loaded QIF transaction of the
  same ``transaction_key`` (``TransactionDetails.from_source``) or, for a
  rebuild, from the values stored with the earlier build.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING

from quicken_helper.categorization.matched_items import item_ref, refund_ref
from quicken_helper.categorization.response_parser import (
    FlagReason as CategorizationFlag,
)
from quicken_helper.splits.flags import FlagReason, SplitMode
from quicken_helper.splits.model import (
    BuildInput,
    FeeKind,
    ItemCategory,
    SplitCharge,
    SplitFeeLine,
    SplitOrder,
    SplitOrderItem,
    SplitTransaction,
)

if TYPE_CHECKING:
    from quicken_helper.categorization.records import ItemResult
    from quicken_helper.orders.match_repository import MatchRow
    from quicken_helper.orders.model import Order
    from quicken_helper.orders.transactions import SourceTransaction

__all__ = [
    "REFUND_KIND",
    "TransactionDetails",
    "adapt_order",
    "build_input_for_match",
    "item_categories",
]

REFUND_KIND = "refund"
"""The match target kind of a refund; ``charge`` and ``implied`` are purchases."""

_ITEM_FLAGS: dict[str, FlagReason] = {
    CategorizationFlag.LOW_CONFIDENCE.value: FlagReason.ITEM_LOW_CONFIDENCE,
    CategorizationFlag.DATE_RULE_REVIEW.value: FlagReason.ITEM_REVIEW,
}


@dataclass(frozen=True, kw_only=True)
class TransactionDetails:
    """The date and payee of a matched transaction.

    Attributes:
        date: The transaction date, or ``None`` for an undated transaction.
        payee: The payee text; never logged.
    """

    date: date | None
    payee: str

    @classmethod
    def from_source(cls, source: SourceTransaction) -> TransactionDetails:
        """Return the details of a loaded QIF transaction.

        Args:
            source: The loaded transaction of the matched ``transaction_key``.

        Returns:
            The transaction's date and payee.
        """
        return cls(date=source.date, payee=source.payee)


def _item_category(result: ItemResult) -> ItemCategory:
    """Convert one stored categorization result.

    Args:
        result: The stored item result.

    Returns:
        The category with the mapped item flag; an undecided or excluded
        result yields ``category=None``.
    """
    if result.category is None:
        return ItemCategory(category=None)
    flag = _ITEM_FLAGS.get(result.flag_reason or "")
    return ItemCategory(
        category=result.category,
        flags=frozenset() if flag is None else frozenset({flag}),
    )


def item_categories(
    results: Iterable[ItemResult], corrections: Mapping[str, str]
) -> dict[str, ItemCategory]:
    """Index results by item reference with the manual corrections overlaid.

    Args:
        results: The stored results of one definition version, of every
            transaction.
        corrections: The manual category of each corrected item reference.

    Returns:
        The categorization of each item reference that has a result or a
        correction; a correction wins and carries no flag.
    """
    # Index the stored results by their item reference.
    indexed = {result.item_ref: _item_category(result) for result in results}
    # A manual correction has the highest precedence and clears the flag (SB23).
    for reference, category in corrections.items():
        indexed[reference] = ItemCategory(category=category)
    return indexed


def _fee_lines(order: Order) -> tuple[SplitFeeLine, ...]:
    """Return the fee lines of the order-level ``fees`` and ``discounts``.

    Args:
        order: The stored order.

    Returns:
        At most one ``unknown`` fee line and one negative ``discount`` line;
        an absent or zero scalar adds no line.
    """
    lines: list[SplitFeeLine] = []
    # The merged model has no fee kinds, so fees are of unknown kind (SB10).
    if order.fees:
        lines.append(SplitFeeLine(kind=FeeKind.UNKNOWN, amount=order.fees))
    # Discounts reduce the total, so they are allocated with a negative sign.
    if order.discounts:
        lines.append(SplitFeeLine(kind=FeeKind.DISCOUNT, amount=-order.discounts))
    return tuple(lines)


def adapt_order(order: Order, *, refund_position: int | None = None) -> SplitOrder:
    """Convert a stored order to the builder's order.

    Args:
        order: The stored order.
        refund_position: For a refund build, the refund position; its returned
            item is keyed by ``refund_ref``. ``None`` for a purchase.

    Returns:
        The builder order with item keys, fee lines, and charges.

    Raises:
        ValueError: When ``refund_position`` names no refund of the order.
    """
    # Every item is keyed by its stable item reference by default.
    keys = {
        position: item_ref(order.retailer, order.order_id, position)
        for position in range(len(order.items))
    }
    # A refund build re-keys its returned item to the refund reference.
    if refund_position is not None:
        if not 0 <= refund_position < len(order.refunds):
            raise ValueError("The matched refund is not part of the order.")
        returned = order.refunds[refund_position].item_position
        keys[returned] = refund_ref(order.retailer, order.order_id, refund_position)
    items: list[SplitOrderItem] = []
    # One builder item per stored item, keyed by its stable reference.
    for position, entry in enumerate(order.items):
        key = keys[position]
        items.append(
            SplitOrderItem(
                item_key=key,
                sequence=position,
                description=entry.description,
                line_total=entry.line_total,
                item_tax=entry.item_tax,
            )
        )
    return SplitOrder(
        retailer=order.retailer,
        order_id=order.order_id,
        items=tuple(items),
        subtotal=order.subtotal,
        tax=order.tax,
        shipping=order.shipping,
        total=order.total,
        fee_lines=_fee_lines(order),
        charges=tuple(SplitCharge(amount=charge.amount) for charge in order.charges),
    )


def build_input_for_match(
    match: MatchRow,
    order: Order,
    categories: Mapping[str, ItemCategory],
    *,
    details: TransactionDetails,
    mode: SplitMode,
    tag_overrides: Mapping[str, str],
) -> BuildInput:
    """Return the builder input of one matched transaction.

    Args:
        match: The stored match of the transaction to a target of ``order``.
        order: The matched order.
        categories: The categorization of every item reference
            (``item_categories``).
        details: The transaction date and payee.
        mode: The split mode.
        tag_overrides: The manual tag overrides of the order's items.

    Returns:
        The build input: the order's items for a ``charge`` or ``implied``
        target, the returned item for a ``refund`` target.

    Raises:
        ValueError: When the target names no refund or charge of the order.
    """
    target = match.target
    is_refund = target.kind == REFUND_KIND
    split_order = adapt_order(
        order, refund_position=target.position if is_refund else None
    )
    # Each item of the order gets its categorization, or none (missing_category).
    item_map = {
        entry.item_key: categories.get(entry.item_key, ItemCategory(category=None))
        for entry in split_order.items
    }
    refund_keys = (
        (refund_ref(order.retailer, order.order_id, target.position),)
        if is_refund
        else None
    )
    # Only a purchase of a multi-charge order names its charge (SB13).
    charge_position = (
        target.position if target.kind == "charge" and len(order.charges) > 1 else None
    )
    # Keep only the overrides of this order's items, so the fingerprint does
    # not change when another order's overrides change.
    overrides = {
        entry.item_key: tag_overrides[entry.item_key]
        for entry in split_order.items
        if entry.item_key in tag_overrides
    }
    return BuildInput(
        transaction=SplitTransaction(
            key=match.transaction_key,
            amount=match.transaction_amount,
            date=details.date,
            payee=details.payee,
        ),
        order=split_order,
        categories=item_map,
        mode=mode,
        tag_overrides=overrides,
        charge_position=charge_position,
        refund_item_keys=refund_keys,
    )
