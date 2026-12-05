"""Shared order builders and Hypothesis strategies for the orders tests.

A test module in ``tests/orders/`` imports this module as ``strategies``; a test
module in ``tests/orders/matching/`` imports it as ``tests.orders.strategies``.
All values are synthetic.
"""

from __future__ import annotations

import dataclasses
from datetime import date
from decimal import Decimal
from typing import Any

from hypothesis import strategies as st

from quicken_helper.orders.model import Order, OrderCharge, OrderItem, OrderRefund

# The matching builders and the scenario strategy live in a sibling module to
# keep this file below 500 lines; they are re-exported here by name.
from tests.orders.match_strategies import (
    MatchScenario as MatchScenario,
    match_scenarios as match_scenarios,
    matching_order as matching_order,
    source_txn as source_txn,
)

RETAILER = "example-retailer"
ORDER_ID = "SYN-ORDER-0001"
ORDER_DATE = date(2025, 3, 4)
CENT = Decimal("0.01")

AMOUNT_OPERANDS = (
    "quantity",
    "unit_price",
    "line_total",
    "item_tax",
    "subtotal",
    "tax",
    "shipping",
    "fees",
    "discounts",
    "total",
    "charge_amount",
    "refund_amount",
)
ITEM_OPERANDS = ("quantity", "unit_price", "line_total", "item_tax")
ORDER_OPERANDS = ("subtotal", "tax", "shipping", "fees", "discounts", "total")

# Operand, direction (a signed one-cent delta), and the check the change breaks in
# a consistent order of ``consistent_orders()``.
PERTURBATIONS: tuple[tuple[str, Decimal, str], ...] = (
    ("quantity", CENT, "item_line_total"),
    ("unit_price", CENT, "item_line_total"),
    ("line_total", CENT, "item_line_total"),
    ("item_tax", -CENT, "refund_item"),
    ("subtotal", CENT, "items_subtotal"),
    ("tax", CENT, "order_total"),
    ("shipping", CENT, "order_total"),
    ("fees", CENT, "order_total"),
    ("discounts", CENT, "order_total"),
    ("total", CENT, "order_total"),
    ("charge_amount", CENT, "charges_total"),
    ("refund_amount", CENT, "refund_item"),
)


def d(text: str) -> Decimal:
    """Return ``Decimal(text)``; a short alias for test literals.

    Args:
        text: The decimal literal.

    Returns:
        The exact decimal value.
    """
    return Decimal(text)


def base_items() -> tuple[OrderItem, OrderItem]:
    """Return the two consistent items of ``base_order_fields``.

    Returns:
        A returned item (2 x 10.00 = 20.00, tax 1.00) and an unreturned item
        (1 x 30.00 = 30.00, tax 2.00).
    """
    return (
        OrderItem(
            description="Synthetic widget",
            quantity=d("2"),
            unit_price=d("10.00"),
            line_total=d("20.00"),
            item_tax=d("1.00"),
            returned=True,
        ),
        OrderItem(
            description="Synthetic gadget",
            quantity=d("1"),
            unit_price=d("30.00"),
            line_total=d("30.00"),
            item_tax=d("2.00"),
        ),
    )


def base_order_fields() -> dict[str, Any]:
    """Return constructor arguments of one order that passes every check.

    The order has two items, two charges of 30.00 and 20.00, and one refund of
    5.00 against the returned item 0; subtotal 50.00, tax 4.00, shipping 5.00,
    fees 1.00, discounts 10.00, total 50.00.

    Returns:
        Keyword arguments for ``Order``.
    """
    return {
        "retailer": RETAILER,
        "order_id": ORDER_ID,
        "order_date": ORDER_DATE,
        "items": base_items(),
        "charges": (
            OrderCharge(amount=d("30.00"), charge_date=ORDER_DATE),
            OrderCharge(amount=d("20.00"), charge_date=None),
        ),
        "refunds": (
            OrderRefund(
                item_position=0, amount=d("5.00"), refund_date=date(2025, 3, 10)
            ),
        ),
        "subtotal": d("50.00"),
        "tax": d("4.00"),
        "shipping": d("5.00"),
        "fees": d("1.00"),
        "discounts": d("10.00"),
        "total": d("50.00"),
        "charges_complete": True,
    }


def make_order(**overrides: Any) -> Order:
    """Construct the base order with the given fields replaced.

    Args:
        **overrides: ``Order`` keyword arguments replacing the base values.

    Returns:
        The constructed order.
    """
    fields = base_order_fields()
    fields.update(overrides)
    return Order(**fields)


def base_with_operand(operand: str, value: Any) -> dict[str, Any]:
    """Return base order arguments with one amount operand set to ``value``.

    Item operands change item 0, ``charge_amount`` changes charge 0, and
    ``refund_amount`` changes refund 0. Child rows are rebuilt through their
    constructors, so a type error of a child amount is raised here.

    Args:
        operand: One of ``AMOUNT_OPERANDS``.
        value: The new value.

    Returns:
        Keyword arguments for ``Order``.
    """
    fields = base_order_fields()
    # Route the operand to the row that holds it: an item, a charge, a refund, or
    # the order itself.
    if operand in ITEM_OPERANDS:
        items = list(fields["items"])
        items[0] = _rebuild(items[0], **{operand: value})
        fields["items"] = tuple(items)
    elif operand == "charge_amount":
        charges = list(fields["charges"])
        charges[0] = _rebuild(charges[0], amount=value)
        fields["charges"] = tuple(charges)
    elif operand == "refund_amount":
        refunds = list(fields["refunds"])
        refunds[0] = _rebuild(refunds[0], amount=value)
        fields["refunds"] = tuple(refunds)
    else:
        fields[operand] = value
    return fields


def build_consistent(
    *,
    quantity: Decimal = Decimal("1"),
    unit_price: Decimal = Decimal("10.00"),
    item_tax: Decimal = Decimal("1.00"),
    tax: Decimal = Decimal("4.00"),
    shipping: Decimal = Decimal("5.00"),
    fees: Decimal = Decimal("1.00"),
    discounts: Decimal = Decimal("0"),
) -> Order:
    """Construct a one-item order whose derived amounts satisfy every equation.

    The line total, subtotal, and total are computed; the single charge equals
    the total (no charge for a zero total); and a refund of ``line_total +
    item_tax`` is added when that bound is positive.

    Args:
        quantity: Item quantity (greater than zero).
        unit_price: Item unit price.
        item_tax: Item tax.
        tax: Order tax.
        shipping: Shipping amount.
        fees: Fees.
        discounts: Discounts, at most ``tax + shipping + fees + line_total``.

    Returns:
        The constructed order.
    """
    line_total = quantity * unit_price
    total = line_total + tax + shipping + fees - discounts
    bound = line_total + item_tax
    item = OrderItem(
        description="Synthetic widget",
        quantity=quantity,
        unit_price=unit_price,
        line_total=line_total,
        item_tax=item_tax,
        returned=True,
    )
    charges = (OrderCharge(amount=total, charge_date=None),) if total > 0 else ()
    refunds = (
        (OrderRefund(item_position=0, amount=bound, refund_date=None),)
        if bound > 0
        else ()
    )
    return Order(
        retailer=RETAILER,
        order_id=ORDER_ID,
        order_date=ORDER_DATE,
        items=(item,),
        charges=charges,
        refunds=refunds,
        subtotal=line_total,
        tax=tax,
        shipping=shipping,
        fees=fees,
        discounts=discounts,
        total=total,
        charges_complete=True,
    )


def _rebuild(row: Any, **changes: Any) -> Any:
    """Rebuild a frozen row through its constructor with fields replaced.

    Args:
        row: An ``OrderItem``, ``OrderCharge``, ``OrderRefund``, or ``Order``.
        **changes: Field values to replace.

    Returns:
        The new row; constructor checks run again.
    """
    # Only init fields are passed, so the computed unverified_checks is recomputed.
    values = {
        field.name: getattr(row, field.name)
        for field in dataclasses.fields(row)
        if field.init
    }
    values.update(changes)
    return type(row)(**values)


def perturb(order: Order, operand: str, position: int) -> Order:
    """Rebuild ``order`` with one amount changed by its ``PERTURBATIONS`` delta.

    Args:
        order: A consistent order from ``consistent_orders()``.
        operand: One operand name of ``PERTURBATIONS``.
        position: The item, charge, or refund position; ignored for order fields.

    Returns:
        The rebuilt order (construction normally raises instead).

    Raises:
        OrderInvariantError: When the change breaks an invariant.
    """
    delta = next(row[1] for row in PERTURBATIONS if row[0] == operand)
    # Apply the delta to the row that holds the operand and rebuild the order.
    if operand in ITEM_OPERANDS:
        items = list(order.items)
        items[position] = _rebuild(
            items[position], **{operand: getattr(items[position], operand) + delta}
        )
        return _rebuild(order, items=tuple(items))
    if operand == "charge_amount":
        charges = list(order.charges)
        charges[position] = _rebuild(
            charges[position], amount=charges[position].amount + delta
        )
        return _rebuild(order, charges=tuple(charges))
    if operand == "refund_amount":
        refunds = list(order.refunds)
        refunds[position] = _rebuild(
            refunds[position], amount=refunds[position].amount + delta
        )
        return _rebuild(order, refunds=tuple(refunds))
    return _rebuild(order, **{operand: getattr(order, operand) + delta})


def _cents(draw: st.DrawFn, low: int, high: int) -> Decimal:
    """Draw a whole-cent amount between two cent bounds.

    Args:
        draw: The Hypothesis draw function.
        low: Lower bound in cents.
        high: Upper bound in cents.

    Returns:
        ``Decimal(cents) / 100``.
    """
    return Decimal(draw(st.integers(min_value=low, max_value=high))) / 100


@st.composite
def consistent_orders(draw: st.DrawFn) -> Order:
    """Generate an order in which every amount sits in an equation or tight bound.

    One to three returned items with positive quantity, unit price, and item
    tax; one refund per item equal to ``line_total + item_tax``; the subtotal,
    total, and charges derived exactly, with ``charges_complete`` ``True``.

    Args:
        draw: The Hypothesis draw function.

    Returns:
        A consistent order whose ``unverified_checks`` is empty.
    """
    quantities = [Decimal(text) for text in ("1", "2", "3", "4", "5", "1.5")]
    count = draw(st.integers(min_value=1, max_value=3))
    items: list[OrderItem] = []
    # Draw each item and its exact line total.
    for _ in range(count):
        quantity = draw(st.sampled_from(quantities))
        unit_price = _cents(draw, 1, 10000)
        items.append(
            OrderItem(
                description="Synthetic widget",
                quantity=quantity,
                unit_price=unit_price,
                line_total=quantity * unit_price,
                item_tax=_cents(draw, 1, 1000),
                returned=True,
            )
        )
    # One refund per item at its tight bound, so a one-cent change breaks it.
    refunds = tuple(
        OrderRefund(
            item_position=position,
            amount=_known(item.line_total) + _known(item.item_tax),
            refund_date=None,
        )
        for position, item in enumerate(items)
    )
    subtotal = sum((_known(item.line_total) for item in items), Decimal("0"))
    tax, shipping, fees = (_cents(draw, 0, 2000) for _ in range(3))
    discounts = _cents(draw, 0, int((tax + shipping + fees) * 100))
    total = subtotal + tax + shipping + fees - discounts
    split = draw(st.booleans()) and total > CENT
    charges = (
        (
            OrderCharge(amount=CENT, charge_date=None),
            OrderCharge(amount=total - CENT, charge_date=None),
        )
        if split
        else (OrderCharge(amount=total, charge_date=None),)
    )
    return Order(
        retailer=RETAILER,
        order_id=ORDER_ID,
        order_date=ORDER_DATE,
        items=tuple(items),
        charges=charges,
        refunds=refunds,
        subtotal=subtotal,
        tax=tax,
        shipping=shipping,
        fees=fees,
        discounts=discounts,
        total=total,
        charges_complete=True,
    )


def _known(value: Decimal | None) -> Decimal:
    """Narrow a known amount to ``Decimal``.

    Args:
        value: An amount known not to be ``None``.

    Returns:
        The same amount.
    """
    assert value is not None
    return value
