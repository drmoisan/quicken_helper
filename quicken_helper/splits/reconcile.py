"""Zero-tolerance order checks and the charge and refund scopes (SB11, SB13, SB14).

``reconcile`` decides, for one build input, which amounts the builder
allocates:

- a refund allocates the refund amount over the returned items by line total
  (SB14), with no order-level check, because the refund amount is used as-is;
- a purchase of an order with at most one charge must reconcile exactly and
  its charge must equal the order total (SB11);
- a purchase of a multi-charge order needs charges that sum to the order
  total; a charge linked to its items becomes an exact sub-order, and an
  unlinked charge is allocated across the output units by the builder (SB13).

Omitted operands follow the SB11 rule: an omitted tax, shipping, or fee line
counts as zero, an omitted subtotal takes the item line-total sum, and an
omitted item line total or order total flags ``order_unreconciled``. The
module performs no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from quicken_helper.splits.allocation import allocate_cents, from_cents, to_cents
from quicken_helper.splits.components import line_cents, taxable_items
from quicken_helper.splits.flags import NO_SPLIT_REASONS, FlagReason
from quicken_helper.splits.model import (
    BuildInput,
    FeeKind,
    SplitCharge,
    SplitFeeLine,
    SplitOrder,
    SplitOrderItem,
)

__all__ = ["ReconcileOutcome", "linked_sub_order", "order_total_cents", "reconcile"]


@dataclass(frozen=True)
class ReconcileOutcome:
    """The scope a build allocates, or the reason it builds no splits.

    Attributes:
        flags: The raised flags: a no-split reason, or ``charge_items_unknown``.
        order: The order or linked sub-order whose components the builder
            allocates, or ``None`` for a refund or a no-split outcome.
        charge_cents: For an unlinked multi-charge purchase, the charge
            magnitude the builder allocates across the output units.
        refund_item_cents: For a refund, the magnitude allocated to each
            returned item.
    """

    flags: frozenset[FlagReason]
    order: SplitOrder | None = None
    charge_cents: int | None = None
    refund_item_cents: Mapping[str, int] | None = None

    @property
    def blocked(self) -> bool:
        """Return whether a no-split reason is present."""
        return bool(NO_SPLIT_REASONS.intersection(self.flags))


def _flagged(reason: FlagReason) -> ReconcileOutcome:
    """Return a no-split outcome carrying one reason.

    Args:
        reason: The no-split reason.

    Returns:
        An outcome without a scope.
    """
    return ReconcileOutcome(flags=frozenset({reason}))


def _optional_cents(value: Decimal | None) -> int:
    """Return an optional ``Decimal`` scalar in cents, zero when omitted.

    Args:
        value: A ``Decimal`` amount or ``None``.

    Returns:
        The amount in integer cents, or zero for ``None``.
    """
    return to_cents(value) if value is not None else 0


def order_total_cents(order: SplitOrder) -> int | None:
    """Return the order total in cents when the order reconciles (SB11).

    Args:
        order: The order to check.

    Returns:
        The order total in integer cents, or ``None`` when an item line
        total or the order total is omitted, or when the subtotal or total
        equation fails after the omitted-operand substitution.
    """
    if order.total is None or any(item.line_total is None for item in order.items):
        return None
    lines = sum(line_cents(item) for item in order.items)
    subtotal = to_cents(order.subtotal) if order.subtotal is not None else lines
    fees = sum(to_cents(line.amount) for line in order.fee_lines)
    total = to_cents(order.total)
    expected = (
        subtotal + _optional_cents(order.tax) + _optional_cents(order.shipping) + fees
    )
    # Both SB11 equations must hold exactly; there is no tolerance.
    if subtotal != lines or total != expected:
        return None
    return total


def _refund_scope(build_input: BuildInput, keys: Sequence[str]) -> ReconcileOutcome:
    """Allocate a refund amount over its returned items by line total (SB14).

    Args:
        build_input: The refund build input.
        keys: The keys of the returned items.

    Returns:
        An outcome with the per-item refund magnitudes, or
        ``order_unreconciled`` when a returned item has no line total.
    """
    order = build_input.order
    returned = sorted(
        (order.item(key) for key in keys),
        key=lambda entry: (entry.sequence, entry.item_key),
    )
    if any(entry.line_total is None for entry in returned):
        return _flagged(FlagReason.ORDER_UNRECONCILED)
    magnitude = abs(to_cents(build_input.transaction.amount))
    shares = allocate_cents(
        magnitude,
        [line_cents(entry) for entry in returned],
        [(entry.sequence, entry.item_key) for entry in returned],
    )
    # Pair each returned item with its share of the refund.
    allocation = {
        entry.item_key: share for entry, share in zip(returned, shares, strict=True)
    }
    return ReconcileOutcome(flags=frozenset(), refund_item_cents=allocation)


def _two_way_share(amount: int, charge_weight: int, rest_weight: int) -> int:
    """Return the charge's SB1 share of an amount split with the rest of the order.

    Args:
        amount: The order-level amount in cents.
        charge_weight: The base of the linked items.
        rest_weight: The base of the other items.

    Returns:
        The integer-cent share of the linked items.
    """
    shares = allocate_cents(
        amount, [charge_weight, rest_weight], [(0, "charge"), (1, "rest")]
    )
    return shares[0]


def _base(items: Sequence[SplitOrderItem], keys: frozenset[str]) -> tuple[int, int]:
    """Return the line-total base of the linked items and of the other items.

    Args:
        items: The items that form the base.
        keys: The keys of the linked items.

    Returns:
        (linked base, other base) in integer cents.
    """
    linked = sum(line_cents(entry) for entry in items if entry.item_key in keys)
    return linked, sum(line_cents(entry) for entry in items) - linked


def linked_sub_order(order: SplitOrder, charge: SplitCharge) -> SplitOrder:
    """Build the sub-order paid by a charge linked to its items (SB13).

    The sub-order holds the linked items with their line totals and listed
    taxes, plus the SB1 share of each order-level amount: residual tax, fee,
    discount, tip, and unlinked deposit lines by the taxable-set base, and
    shipping by the all-items base. A deposit linked to a sub-order item is
    included whole; one linked to another item is excluded. When the charge
    links every item, the sub-order receives every amount whole.

    Args:
        order: A reconciled order whose items all carry line totals.
        charge: A charge whose ``item_keys`` is not ``None``.

    Returns:
        The sub-order, with its total equal to the sum of its parts.

    Raises:
        ValueError: When the charge carries no item links.
    """
    if charge.item_keys is None:
        raise ValueError("A sub-order needs a charge linked to items.")
    keys = frozenset(charge.item_keys)
    items = order.sorted_items()
    linked = [entry for entry in items if entry.item_key in keys]
    whole = len(linked) == len(items)
    tax_base = _base(taxable_items(items), keys)
    ship_base = _base(items, keys)

    def share(amount: int, base: tuple[int, int]) -> int:
        """Return the linked share of an amount; all of it when every item is linked."""
        return amount if whole else _two_way_share(amount, *base)

    listed = sum(_optional_cents(entry.item_tax) for entry in items)
    linked_listed = sum(_optional_cents(entry.item_tax) for entry in linked)
    tax = linked_listed + share(_optional_cents(order.tax) - listed, tax_base)
    shipping = share(_optional_cents(order.shipping), ship_base)
    fee_lines: list[SplitFeeLine] = []
    # Carry each fee line into the sub-order: a linked deposit whole when its
    # item is in the sub-order, every other line by its taxable-base share.
    for line in order.fee_lines:
        if line.kind is FeeKind.DEPOSIT and line.item_key is not None:
            if line.item_key in keys:
                fee_lines.append(line)
            continue
        amount = share(to_cents(line.amount), tax_base)
        fee_lines.append(SplitFeeLine(kind=line.kind, amount=from_cents(amount)))
    subtotal = sum(line_cents(entry) for entry in linked)
    total = subtotal + tax + shipping + sum(to_cents(line.amount) for line in fee_lines)
    return SplitOrder(
        retailer=order.retailer,
        order_id=order.order_id,
        items=tuple(linked),
        subtotal=from_cents(subtotal),
        tax=from_cents(tax),
        shipping=from_cents(shipping),
        total=from_cents(total),
        fee_lines=tuple(fee_lines),
    )


def _multi_charge_scope(
    order: SplitOrder, total: int, magnitude: int, position: int
) -> ReconcileOutcome:
    """Resolve the scope of a purchase matched to one charge of several (SB13).

    Args:
        order: The reconciled order.
        total: The order total in cents.
        magnitude: The transaction magnitude in cents.
        position: The matched charge position.

    Returns:
        A linked sub-order scope, an unlinked charge scope flagged
        ``charge_items_unknown``, or ``multi_charge_unreconciled``.
    """
    charges = order.charges
    charge = charges[position]
    # The charges must cover the order exactly and the matched charge must be
    # the transaction amount; otherwise the charge split cannot be exact.
    if (
        sum(to_cents(entry.amount) for entry in charges) != total
        or to_cents(charge.amount) != magnitude
    ):
        return _flagged(FlagReason.MULTI_CHARGE_UNRECONCILED)
    # Without item links the builder allocates the charge across the output
    # units; with links the sub-order must equal the charge exactly.
    if charge.item_keys is None:
        return ReconcileOutcome(
            flags=frozenset({FlagReason.CHARGE_ITEMS_UNKNOWN}),
            order=order,
            charge_cents=magnitude,
        )
    sub_order = linked_sub_order(order, charge)
    if sub_order.total is None or to_cents(sub_order.total) != magnitude:
        return _flagged(FlagReason.MULTI_CHARGE_UNRECONCILED)
    return ReconcileOutcome(flags=frozenset(), order=sub_order)


def reconcile(build_input: BuildInput) -> ReconcileOutcome:
    """Check one build input and return the scope the builder allocates.

    Args:
        build_input: A build input whose amounts have no sub-cent digit.

    Returns:
        The refund, purchase, linked sub-order, or unlinked charge scope, or
        an outcome carrying the no-split reason.
    """
    # A refund uses its amount as-is over the returned items (SB14), so the
    # purchase checks below do not apply to it.
    if build_input.refund_item_keys is not None:
        return _refund_scope(build_input, build_input.refund_item_keys)
    order = build_input.order
    total = order_total_cents(order)
    if total is None:
        return _flagged(FlagReason.ORDER_UNRECONCILED)
    magnitude = abs(to_cents(build_input.transaction.amount))
    charges = order.charges
    # Several charges select the SB13 rules; otherwise the single charge (or
    # the implied charge of an order without charges) must equal the total.
    if len(charges) > 1 and build_input.charge_position is not None:
        return _multi_charge_scope(order, total, magnitude, build_input.charge_position)
    if magnitude != total or any(to_cents(entry.amount) != total for entry in charges):
        return _flagged(FlagReason.CHARGE_MISMATCH)
    return ReconcileOutcome(flags=frozenset(), order=order)
