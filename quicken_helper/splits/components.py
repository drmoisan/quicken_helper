"""Allocation of an order's price components to its items (SB4 to SB10).

``allocate_components`` turns one reconciled order into integer-cent amounts
per item: each item keeps its line total and listed tax (SB4); the residual
tax (SB5), each fee or discount line (SB6), unlinked deposits (SB8), and lines
of unknown kind (SB10) are allocated over the taxable set; shipping is
allocated over every item (SB7); linked deposits are added to their item (SB8).
Tips are summed and returned separately, because the builder applies them
last to a group (SB9). Every amount is a magnitude; the builder applies the
transaction sign. The module performs no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from quicken_helper.splits.allocation import allocate_cents, to_cents
from quicken_helper.splits.flags import FlagReason
from quicken_helper.splits.model import FeeKind, SplitOrder, SplitOrderItem

__all__ = [
    "ComponentAllocation",
    "allocate_components",
    "line_cents",
    "spread_cents",
    "taxable_items",
]


@dataclass(frozen=True)
class ComponentAllocation:
    """The per-item result of allocating an order's components.

    Attributes:
        item_cents: The pre-tip integer-cent amount of each item, keyed by
            item key.
        tip_cents: The sum of the tip lines, applied later by the builder.
        flags: The flags raised by the allocation: ``tax_inconsistent``,
            ``deposit_unlinked``, ``fee_kinds_unknown``.
    """

    item_cents: Mapping[str, int]
    tip_cents: int
    flags: frozenset[FlagReason]


def line_cents(item: SplitOrderItem) -> int:
    """Return the line total of an item in integer cents.

    Args:
        item: An item whose line total is present.

    Returns:
        The line total in cents.

    Raises:
        ValueError: When the line total is omitted; reconciliation rejects
            such an order before allocation.
    """
    if item.line_total is None:
        raise ValueError("Allocation needs every item line total.")
    return to_cents(item.line_total)


def _item_tax_cents(item: SplitOrderItem) -> int:
    """Return the listed tax of an item in integer cents, zero when not listed.

    Args:
        item: The item.

    Returns:
        The listed item tax in cents.
    """
    return to_cents(item.item_tax) if item.item_tax is not None else 0


def taxable_items(items: Sequence[SplitOrderItem]) -> list[SplitOrderItem]:
    """Return the taxable set of an order by the SB5 fallback chain.

    Args:
        items: The merchandise items in order-line sequence.

    Returns:
        The items with an explicit taxable flag when any item has one set to
        true; otherwise the items with listed tax above zero; when that set is
        empty, every item. The result keeps the input order.
    """
    explicit = [item for item in items if item.taxable is True]
    # The chain prefers the source's own taxable flag, then the evidence of
    # listed item tax, then treats every item as taxable.
    if explicit:
        return explicit
    listed = [item for item in items if _item_tax_cents(item) > 0]
    return listed if listed else list(items)


def spread_cents(
    cents: dict[str, int], amount: int, items: Sequence[SplitOrderItem]
) -> None:
    """Allocate an amount over items by line total and add each share (SB1).

    Args:
        cents: The running per-item amounts; updated in place.
        amount: The integer-cent amount to allocate; may be negative.
        items: The receiving items; their line totals are the weights and
            (sequence, item key) is the tie order.

    Returns:
        None. ``cents`` is mutated.
    """
    shares = allocate_cents(
        amount,
        [line_cents(item) for item in items],
        [(item.sequence, item.item_key) for item in items],
    )
    # Add each item's share to its running amount.
    for item, share in zip(items, shares, strict=True):
        cents[item.item_key] += share


def allocate_components(order: SplitOrder) -> ComponentAllocation:
    """Allocate the price components of a reconciled order to its items.

    Args:
        order: An order whose items all carry a line total and whose amounts
            have no sub-cent digit.

    Returns:
        The per-item pre-tip cents, the tip cents, and the raised flags. When
        the residual tax is too negative, ``tax_inconsistent`` is returned
        with the item line totals and listed taxes only.

    Raises:
        ValueError: When an item line total is omitted.
    """
    items = order.sorted_items()
    # SB4: every item starts from its own line total plus its listed tax.
    cents = {item.item_key: line_cents(item) + _item_tax_cents(item) for item in items}
    taxable = taxable_items(items)
    flags: set[FlagReason] = set()
    order_tax = to_cents(order.tax) if order.tax is not None else 0
    residual = order_tax - sum(_item_tax_cents(item) for item in items)
    # SB5: a negative residual is per-item rounding only while its magnitude
    # does not exceed one cent per taxable item; beyond that the order's tax
    # figures contradict each other and no split is built.
    if residual < -len(taxable):
        flags.add(FlagReason.TAX_INCONSISTENT)
        return ComponentAllocation(cents, 0, frozenset(flags))
    spread_cents(cents, residual, taxable)
    tip = 0
    # Route each fee line by kind; the routing table is:
    # tip -> held for the builder (SB9); linked deposit -> its item (SB8);
    # unlinked deposit -> like a fee, flagged (SB8); unknown -> like a fee,
    # flagged (SB10); fee and discount -> over the taxable set (SB6).
    for line in order.fee_lines:
        amount = to_cents(line.amount)
        match line.kind:
            case FeeKind.TIP:
                tip += amount
            case FeeKind.DEPOSIT if line.item_key is not None:
                cents[line.item_key] += amount
            case FeeKind.DEPOSIT:
                flags.add(FlagReason.DEPOSIT_UNLINKED)
                spread_cents(cents, amount, taxable)
            case FeeKind.UNKNOWN:
                flags.add(FlagReason.FEE_KINDS_UNKNOWN)
                spread_cents(cents, amount, taxable)
            case FeeKind.FEE | FeeKind.DISCOUNT:
                spread_cents(cents, amount, taxable)
    shipping = to_cents(order.shipping) if order.shipping is not None else 0
    # SB7: shipping goes over every item, taxable or not.
    spread_cents(cents, shipping, items)
    return ComponentAllocation(cents, tip, frozenset(flags))
