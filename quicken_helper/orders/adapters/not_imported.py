"""Report-and-skip: orders that are not imported (spec D14, owner directive OD-25).

An order or a receipt is stored only when it passes every construction check
of the ``Order`` model. ``build_order_or_report`` constructs the order and,
when a check fails, returns a ``NotImportedOrder`` entry instead: the order
identifier, the failed check name (or ``receipt_flagged``), the receipt flags,
and the amounts as the source stated them. No amount is repaired and no review
flag is stored anywhere.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from quicken_helper.orders.invariants import OrderInvariantError
from quicken_helper.orders.model import Order, OrderCharge, OrderItem

__all__ = [
    "RECEIPT_FLAGGED",
    "NotImportedOrder",
    "StatedAmounts",
    "build_order_or_report",
    "decimal_text",
]

RECEIPT_FLAGGED = "receipt_flagged"


def decimal_text(value: Decimal | None) -> str | None:
    """Return a decimal as plain fixed-point text, or ``None``.

    Args:
        value: The amount, or ``None``.

    Returns:
        str | None: The text without an exponent (``"6.50"``), or ``None``.
    """
    return None if value is None else f"{value:f}"


@dataclass(frozen=True, kw_only=True)
class StatedAmounts:
    """The six order amounts as the source stated them.

    Attributes:
        subtotal: Stated subtotal, or ``None``.
        tax: Stated tax, or ``None``.
        shipping: Stated shipping, or ``None``.
        fees: Stated fees, or ``None``.
        discounts: Stated discounts, or ``None``.
        total: Stated total, or ``None``.
    """

    subtotal: Decimal | None = None
    tax: Decimal | None = None
    shipping: Decimal | None = None
    fees: Decimal | None = None
    discounts: Decimal | None = None
    total: Decimal | None = None

    def to_json(self) -> dict[str, str | None]:
        """Return the amounts as decimal strings or null, keyed by field name.

        Returns:
            dict[str, str | None]: The six fields in a fixed order.
        """
        return {
            "subtotal": decimal_text(self.subtotal),
            "tax": decimal_text(self.tax),
            "shipping": decimal_text(self.shipping),
            "fees": decimal_text(self.fees),
            "discounts": decimal_text(self.discounts),
            "total": decimal_text(self.total),
        }


@dataclass(frozen=True, kw_only=True)
class NotImportedOrder:
    """One order or receipt that was reported and not stored.

    Attributes:
        order_identifier: The source's order identifier.
        reason: The failed check name of ``OrderInvariantError`` or
            ``receipt_flagged``.
        flags: The receipt flags; empty for a retailer order.
        stated: The amounts as the source stated them.
    """

    order_identifier: str
    reason: str
    flags: tuple[str, ...]
    stated: StatedAmounts

    def to_json(self) -> dict[str, object]:
        """Return the protocol form ``{order_identifier, reason, flags, stated}``.

        Returns:
            dict[str, object]: The entry with decimal strings or null amounts.
        """
        return {
            "order_identifier": self.order_identifier,
            "reason": self.reason,
            "flags": list(self.flags),
            "stated": self.stated.to_json(),
        }


def build_order_or_report(
    *,
    retailer: str,
    order_id: str,
    order_date: date,
    items: tuple[OrderItem, ...],
    charges: tuple[OrderCharge, ...],
    subtotal: Decimal | None,
    tax: Decimal | None,
    shipping: Decimal | None,
    fees: Decimal | None,
    discounts: Decimal | None,
    total: Decimal | None,
    charges_complete: bool,
    stated: StatedAmounts,
) -> Order | NotImportedOrder:
    """Construct an ``Order``, or report it when a construction check fails.

    Args:
        retailer: Retailer identifier of the order.
        order_id: The order identifier.
        order_date: The order date.
        items: The item lines.
        charges: The payments.
        subtotal: Order subtotal, or ``None``.
        tax: Order tax, or ``None``.
        shipping: Order shipping, or ``None``.
        fees: Order fees, or ``None``.
        discounts: Order discounts, or ``None``.
        total: Order total, or ``None``.
        charges_complete: Whether ``charges`` lists every payment.
        stated: The amounts as the source stated them, for the report.

    Returns:
        Order | NotImportedOrder: The order, or an entry whose reason is the
        failed check name.
    """
    try:
        return Order(
            retailer=retailer,
            order_id=order_id,
            order_date=order_date,
            items=items,
            charges=charges,
            refunds=(),
            subtotal=subtotal,
            tax=tax,
            shipping=shipping,
            fees=fees,
            discounts=discounts,
            total=total,
            charges_complete=charges_complete,
        )
    except OrderInvariantError as error:
        return NotImportedOrder(
            order_identifier=order_id, reason=error.check, flags=(), stated=stated
        )
