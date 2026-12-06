"""Tests of the order value types in ``quicken_helper.orders.model``."""

from __future__ import annotations

import dataclasses
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
import strategies
from strategies import ORDER_DATE, d, make_order

from quicken_helper.orders.model import (
    Order,
    OrderCharge,
    OrderInvariantError,
    OrderItem,
    OrderRefund,
)


def test_order_fields_and_types() -> None:
    """Every field of a fully known order reads back its value and type."""
    # Arrange
    fields = strategies.base_order_fields()

    # Act
    order = Order(**fields)

    # Assert
    assert order.retailer == "example-retailer"
    assert order.order_id == "SYN-ORDER-0001"
    assert order.order_date == ORDER_DATE
    assert isinstance(order.items, tuple) and len(order.items) == 2
    assert isinstance(order.charges, tuple) and len(order.charges) == 2
    assert isinstance(order.refunds, tuple) and len(order.refunds) == 1
    assert order.items[0].quantity == d("2")
    assert order.items[0].returned is True
    assert order.charges[1].charge_date is None
    assert order.refunds[0].refund_date == date(2025, 3, 10)
    amounts: list[Any] = [
        order.subtotal,
        order.tax,
        order.shipping,
        order.fees,
        order.discounts,
        order.total,
        order.items[0].unit_price,
        order.charges[0].amount,
        order.refunds[0].amount,
    ]
    assert all(isinstance(value, Decimal) for value in amounts)
    assert order.discounts == d("10.00")
    assert order.charges_complete is True
    assert order.unverified_checks == ()


def _instances() -> list[Any]:
    """Return one instance of each of the four order types."""
    order = make_order()
    return [order.items[0], order.charges[0], order.refunds[0], order]


@pytest.mark.parametrize("index", [0, 1, 2, 3])
def test_types_are_frozen_and_keyword_only(index: int) -> None:
    """Assignment raises FrozenInstanceError and positional construction TypeError."""
    # Arrange
    instance = _instances()[index]
    first_field = dataclasses.fields(instance)[0].name
    values = [
        getattr(instance, field.name)
        for field in dataclasses.fields(instance)
        if field.init
    ]

    # Act / Assert
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, first_field, getattr(instance, first_field))
    with pytest.raises(TypeError):
        type(instance)(*values)


def test_item_returned_defaults_false() -> None:
    """An item built without ``returned`` is not returned."""
    # Act
    item = OrderItem(
        description="Synthetic widget",
        quantity=d("1"),
        unit_price=None,
        line_total=None,
        item_tax=None,
    )

    # Assert
    assert item.returned is False


def test_charges_complete_is_required() -> None:
    """Omitting ``charges_complete`` raises TypeError."""
    # Arrange
    fields = strategies.base_order_fields()
    del fields["charges_complete"]

    # Act / Assert
    with pytest.raises(TypeError):
        Order(**fields)


def test_unverified_checks_sorted_and_deduplicated() -> None:
    """Two omitted unit prices and an incomplete charge list give two sorted names."""
    # Arrange
    items = tuple(
        dataclasses.replace(item, unit_price=None) for item in strategies.base_items()
    )

    # Act
    order = make_order(items=items, refunds=(), charges_complete=False)

    # Assert
    assert order.unverified_checks == ("charges_total", "item_line_total")


def test_violation_detail_names_field_and_position() -> None:
    """A line_total violation of item 1 names the field and the position."""
    # Arrange
    items = list(strategies.base_items())
    items[1] = dataclasses.replace(items[1], line_total=d("31.00"))

    # Act
    with pytest.raises(OrderInvariantError) as raised:
        make_order(items=tuple(items))

    # Assert
    assert raised.value.check == "item_line_total"
    assert "line_total" in raised.value.detail
    assert "1" in raised.value.detail


def test_charge_and_refund_types_accept_optional_dates() -> None:
    """Charges and refunds accept a missing date."""
    # Act
    charge = OrderCharge(amount=d("1.00"), charge_date=None)
    refund = OrderRefund(item_position=0, amount=d("1.00"), refund_date=None)

    # Assert
    assert charge.charge_date is None
    assert refund.refund_date is None
