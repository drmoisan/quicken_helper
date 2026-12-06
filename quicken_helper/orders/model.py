"""Retailer-neutral order value types.

Every type is a frozen dataclass with keyword-only construction. Every amount is
a ``decimal.Decimal`` and every sequence is a tuple. ``Order`` runs the invariant
checks of ``quicken_helper.orders.invariants`` at construction, so an ``Order``
that exists has passed every check it could evaluate; the checks it could not
evaluate are listed in ``unverified_checks``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from quicken_helper.orders.invariants import (
    OrderInvariantError,
    evaluate_order,
    require_decimal,
)

__all__ = ["Order", "OrderCharge", "OrderInvariantError", "OrderItem", "OrderRefund"]


@dataclass(frozen=True, kw_only=True)
class OrderItem:
    """One item line of an order.

    The item only enforces the amount type rule; the value rules run when the
    enclosing ``Order`` is constructed.

    Attributes:
        description: Item text as given by the source.
        quantity: Quantity, possibly fractional for weighed goods.
        unit_price: Unit price, or ``None`` when the source omits it.
        line_total: Pre-tax line amount, or ``None`` when omitted.
        item_tax: Tax attributed to the item, or ``None`` when omitted.
        returned: ``True`` when the item was returned.
    """

    description: str
    quantity: Decimal
    unit_price: Decimal | None
    line_total: Decimal | None
    item_tax: Decimal | None
    returned: bool = False

    def __post_init__(self) -> None:
        """Enforce the ``Decimal`` type of every amount.

        Raises:
            TypeError: When an amount is not a ``Decimal`` (or an accepted ``None``).
        """
        require_decimal(self.quantity, "quantity", optional=False)
        require_decimal(self.unit_price, "unit_price", optional=True)
        require_decimal(self.line_total, "line_total", optional=True)
        require_decimal(self.item_tax, "item_tax", optional=True)


@dataclass(frozen=True, kw_only=True)
class OrderCharge:
    """One payment charged against an order.

    Attributes:
        amount: Positive charged amount; the sign is applied only at matching.
        charge_date: Date of the charge when known; informational only.
    """

    amount: Decimal
    charge_date: date | None

    def __post_init__(self) -> None:
        """Enforce the ``Decimal`` type of the amount.

        Raises:
            TypeError: When ``amount`` is not a ``Decimal``.
        """
        require_decimal(self.amount, "amount", optional=False)


@dataclass(frozen=True, kw_only=True)
class OrderRefund:
    """One refund of a returned order item.

    Attributes:
        item_position: Zero-based index into ``Order.items`` of the returned item.
        amount: Positive refunded amount.
        refund_date: Refund date when known; the anchor of the refund window.
    """

    item_position: int
    amount: Decimal
    refund_date: date | None

    def __post_init__(self) -> None:
        """Enforce the ``Decimal`` type of the amount.

        Raises:
            TypeError: When ``amount`` is not a ``Decimal``.
        """
        require_decimal(self.amount, "amount", optional=False)


@dataclass(frozen=True, kw_only=True)
class Order:
    """One retailer order with its items, charges, and refunds.

    Construction enforces the amount type rule and then the invariant table of
    ``quicken_helper.orders.invariants``; the first violation raises
    ``OrderInvariantError``. ``discounts`` is subtracted from the order total, and
    ``charges_total`` is evaluated only when ``charges_complete`` is ``True``.

    Attributes:
        retailer: Retailer identifier in lowercase kebab-case.
        order_id: Order identifier as issued by the retailer.
        order_date: Order date; the anchor of the charge window.
        items: Item lines; the position is the tuple index.
        charges: Payments; may be empty.
        refunds: Refunds; may be empty.
        subtotal: Sum of item line totals, or ``None``.
        tax: Order tax, or ``None``.
        shipping: Shipping amount, or ``None``.
        fees: Fees, or ``None``.
        discounts: Discounts subtracted from the total, or ``None``.
        total: Order total, or ``None``.
        charges_complete: ``True`` only when ``charges`` lists every payment.
        unverified_checks: Computed sorted names of the checks not evaluated
            because an operand was omitted.
    """

    retailer: str
    order_id: str
    order_date: date
    items: tuple[OrderItem, ...]
    charges: tuple[OrderCharge, ...]
    refunds: tuple[OrderRefund, ...]
    subtotal: Decimal | None
    tax: Decimal | None
    shipping: Decimal | None
    fees: Decimal | None
    discounts: Decimal | None
    total: Decimal | None
    charges_complete: bool
    unverified_checks: tuple[str, ...] = field(init=False)

    def __post_init__(self) -> None:
        """Enforce the type rule, run the invariants, and set ``unverified_checks``.

        Raises:
            TypeError: When an order-level amount is not a ``Decimal`` or ``None``.
            OrderInvariantError: For the first violated invariant.
        """
        # The order-level amounts follow the same type rule as the child rows.
        for name in ("subtotal", "tax", "shipping", "fees", "discounts", "total"):
            require_decimal(getattr(self, name), name, optional=True)
        object.__setattr__(self, "unverified_checks", evaluate_order(self))
