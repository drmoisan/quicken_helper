"""Pure construction checks of the order model.

The checks run in a fixed table order (type, ``identity``, ``finite``,
``positivity``, ``item_line_total``, ``items_subtotal``, ``order_total``,
``charges_total``, ``refund_item``). Every comparison is exact ``Decimal``
equality or ordering with zero tolerance. The first violation raises
``OrderInvariantError`` and evaluation stops; a check whose operands are omitted
is reported as unverified instead of evaluated.

This module imports no I/O, storage, or sidecar module.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quicken_helper.orders.model import Order, OrderItem

CHECK_IDENTITY = "identity"
CHECK_FINITE = "finite"
CHECK_POSITIVITY = "positivity"
CHECK_ITEM_LINE_TOTAL = "item_line_total"
CHECK_ITEMS_SUBTOTAL = "items_subtotal"
CHECK_ORDER_TOTAL = "order_total"
CHECK_CHARGES_TOTAL = "charges_total"
CHECK_REFUND_ITEM = "refund_item"

_ZERO = Decimal("0")


class OrderInvariantError(ValueError):
    """Raised when an order violates a construction invariant.

    The error names the violated check and describes the offending field and
    position, so a source adapter can report the exact defect of its input.

    Attributes:
        check: The check name from the invariant table (for example ``identity``).
        detail: A message naming the field and, for child rows, the position.
    """

    def __init__(self, check: str, detail: str) -> None:
        """Create the error.

        Args:
            check: The violated check name.
            detail: A message that names the field and position.
        """
        super().__init__(f"{check}: {detail}")
        self.check = check
        self.detail = detail


def require_decimal(value: object, field: str, *, optional: bool) -> None:
    """Enforce the type rule (order 0) for one amount field.

    Args:
        value: The field value as given to the constructor.
        field: The field name, used in the error message.
        optional: ``True`` when ``None`` is an accepted value.

    Raises:
        TypeError: When the value is neither a ``Decimal`` nor an accepted
            ``None`` (a ``float``, ``int``, ``str``, or ``bool`` included).
    """
    # None is accepted only for omitted-value fields; every other non-Decimal is a
    # type error, which keeps float and bool inputs out of exact arithmetic.
    if value is None and optional:
        return
    if not isinstance(value, Decimal):
        raise TypeError(f"{field} must be a Decimal, not {type(value).__name__}")


def _amount_fields(order: Order) -> list[tuple[str, Decimal | None]]:
    """List every amount of the order with a field label naming its position.

    Args:
        order: The order whose amounts are listed.

    Returns:
        Pairs of a label such as ``items[1].line_total`` and the value (``None``
        for an omitted value), items first, then order fields, charges, refunds.
    """
    fields: list[tuple[str, Decimal | None]] = []
    # Item amounts carry their tuple index so a violation names the item position.
    for position, item in enumerate(order.items):
        fields.append((f"items[{position}].quantity", item.quantity))
        fields.append((f"items[{position}].unit_price", item.unit_price))
        fields.append((f"items[{position}].line_total", item.line_total))
        fields.append((f"items[{position}].item_tax", item.item_tax))
    # Order-level amounts in declaration order.
    for name in ("subtotal", "tax", "shipping", "fees", "discounts", "total"):
        fields.append((name, getattr(order, name)))
    # Charge amounts are always known.
    for position, charge in enumerate(order.charges):
        fields.append((f"charges[{position}].amount", charge.amount))
    # Refund amounts are always known.
    for position, refund in enumerate(order.refunds):
        fields.append((f"refunds[{position}].amount", refund.amount))
    return fields


def _check_identity(order: Order) -> None:
    """Raise ``identity`` when a retailer, order id, or description is blank.

    Args:
        order: The order to check.

    Raises:
        OrderInvariantError: On the first blank text field.
    """
    if not order.retailer.strip():
        raise OrderInvariantError(CHECK_IDENTITY, "retailer is empty")
    if not order.order_id.strip():
        raise OrderInvariantError(CHECK_IDENTITY, "order_id is empty")
    # Every item description must carry text; the first blank one is reported.
    for position, item in enumerate(order.items):
        if not item.description.strip():
            raise OrderInvariantError(
                CHECK_IDENTITY, f"items[{position}].description is empty"
            )


def _check_finite(order: Order) -> None:
    """Raise ``finite`` for the first known amount that is NaN or infinite.

    Args:
        order: The order to check.

    Raises:
        OrderInvariantError: On the first non-finite amount.
    """
    # Omitted values are skipped; every known amount must be a finite Decimal.
    for label, value in _amount_fields(order):
        if value is not None and not value.is_finite():
            raise OrderInvariantError(CHECK_FINITE, f"{label} is not finite")


def _check_positivity(order: Order) -> None:
    """Raise ``positivity`` for the first amount below its lower bound.

    Quantities and charge and refund amounts must be greater than zero; every
    other known amount must be zero or greater.

    Args:
        order: The order to check.

    Raises:
        OrderInvariantError: On the first amount out of range.
    """
    strict_suffixes = (".quantity", ".amount")
    # A label ending in quantity or a charge/refund amount needs a strictly
    # positive value; all other amounts accept zero.
    for label, value in _amount_fields(order):
        if value is None:
            continue
        if label.endswith(strict_suffixes):
            if value <= _ZERO:
                raise OrderInvariantError(
                    CHECK_POSITIVITY, f"{label} must be greater than zero"
                )
        elif value < _ZERO:
            raise OrderInvariantError(CHECK_POSITIVITY, f"{label} must not be negative")


def _check_item_line_totals(items: Sequence[OrderItem], unverified: set[str]) -> None:
    """Check ``quantity * unit_price == line_total`` for every item.

    Args:
        items: The order items.
        unverified: Receives ``item_line_total`` when any operand is omitted.

    Raises:
        OrderInvariantError: For the first item whose product differs.
    """
    # The check is evaluated only when every item states both operands.
    if any(item.unit_price is None or item.line_total is None for item in items):
        unverified.add(CHECK_ITEM_LINE_TOTAL)
        return
    # Compare each item's product with its stated line total; the first mismatch fails.
    for position, item in enumerate(items):
        if item.quantity * _known(item.unit_price) != item.line_total:
            raise OrderInvariantError(
                CHECK_ITEM_LINE_TOTAL,
                f"items[{position}].line_total differs from quantity * unit_price",
            )


def _check_items_subtotal(order: Order, unverified: set[str]) -> None:
    """Check that the item line totals sum to ``subtotal``.

    Args:
        order: The order to check.
        unverified: Receives ``items_subtotal`` when an operand is omitted.

    Raises:
        OrderInvariantError: When the sum differs from ``subtotal``.
    """
    line_totals = [item.line_total for item in order.items]
    if order.subtotal is None or any(value is None for value in line_totals):
        unverified.add(CHECK_ITEMS_SUBTOTAL)
        return
    if _sum(_known(value) for value in line_totals) != order.subtotal:
        raise OrderInvariantError(
            CHECK_ITEMS_SUBTOTAL, "subtotal differs from the sum of items line_total"
        )


def _check_order_total(order: Order, unverified: set[str]) -> None:
    """Check ``subtotal + tax + shipping + fees - discounts == total``.

    Args:
        order: The order to check.
        unverified: Receives ``order_total`` when any of the six operands is omitted.

    Raises:
        OrderInvariantError: When the equation does not hold.
    """
    subtotal, tax, shipping = order.subtotal, order.tax, order.shipping
    fees, discounts, total = order.fees, order.discounts, order.total
    if (
        subtotal is None
        or tax is None
        or shipping is None
        or fees is None
        or discounts is None
        or total is None
    ):
        unverified.add(CHECK_ORDER_TOTAL)
        return
    if subtotal + tax + shipping + fees - discounts != total:
        raise OrderInvariantError(
            CHECK_ORDER_TOTAL,
            "total differs from subtotal + tax + shipping + fees - discounts",
        )


def _check_charges_total(order: Order, unverified: set[str]) -> None:
    """Check that the charges sum to ``total`` when the charge list is complete.

    Args:
        order: The order to check.
        unverified: Receives ``charges_total`` when ``charges_complete`` is
            ``False`` or ``total`` is omitted.

    Raises:
        OrderInvariantError: When a complete charge list does not sum to total.
    """
    if not order.charges_complete or order.total is None:
        unverified.add(CHECK_CHARGES_TOTAL)
        return
    if _sum(charge.amount for charge in order.charges) != order.total:
        raise OrderInvariantError(
            CHECK_CHARGES_TOTAL, "total differs from the sum of charges amount"
        )


def _check_refunds(order: Order, unverified: set[str]) -> None:
    """Check refund positions, the returned flag, and the per-item refund bound.

    The position and ``returned`` rules are always enforced; the bound
    ``sum(refunds of item) <= line_total + item_tax`` is unverified for an item
    whose ``line_total`` or ``item_tax`` is omitted.

    Args:
        order: The order to check.
        unverified: Receives ``refund_item`` when a bound cannot be evaluated.

    Raises:
        OrderInvariantError: On the first refund rule violated.
    """
    totals: dict[int, Decimal] = {}
    # Validate each refund's target item and accumulate the refunded sum per item.
    for position, refund in enumerate(order.refunds):
        index = refund.item_position
        if not 0 <= index < len(order.items):
            raise OrderInvariantError(
                CHECK_REFUND_ITEM,
                f"refunds[{position}].item_position {index} is out of range",
            )
        if not order.items[index].returned:
            raise OrderInvariantError(
                CHECK_REFUND_ITEM,
                f"refunds[{position}] references items[{index}], which is not returned",
            )
        totals[index] = totals.get(index, _ZERO) + refund.amount
    # Compare each refunded item's sum with its bound in item order.
    for index in sorted(totals):
        item = order.items[index]
        if item.line_total is None or item.item_tax is None:
            unverified.add(CHECK_REFUND_ITEM)
            continue
        if totals[index] > item.line_total + item.item_tax:
            raise OrderInvariantError(
                CHECK_REFUND_ITEM,
                f"refunds of items[{index}] exceed line_total + item_tax",
            )


def evaluate_order(order: Order) -> tuple[str, ...]:
    """Run checks ``identity`` through ``refund_item`` in table order.

    The type rule is enforced by the model constructors before this runs.

    Args:
        order: The order under construction.

    Returns:
        The sorted, de-duplicated names of the checks that could not be
        evaluated because an operand was omitted.

    Raises:
        OrderInvariantError: For the first violated check in table order.
    """
    _check_identity(order)
    _check_finite(order)
    _check_positivity(order)
    unverified: set[str] = set()
    _check_item_line_totals(order.items, unverified)
    _check_items_subtotal(order, unverified)
    _check_order_total(order, unverified)
    _check_charges_total(order, unverified)
    _check_refunds(order, unverified)
    return tuple(sorted(unverified))


def _known(value: Decimal | None) -> Decimal:
    """Return a value that the caller has already confirmed is not ``None``.

    Args:
        value: A known amount.

    Returns:
        The same amount, narrowed to ``Decimal``.
    """
    assert value is not None
    return value


def _sum(values: Iterable[Decimal]) -> Decimal:
    """Sum decimals exactly, returning ``Decimal("0")`` for no values.

    Args:
        values: The amounts to add.

    Returns:
        The exact sum.
    """
    return sum(values, _ZERO)
