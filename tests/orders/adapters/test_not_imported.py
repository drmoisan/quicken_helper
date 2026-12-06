"""Tests of report-and-skip construction (spec D14)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.orders.adapters.not_imported import (
    NotImportedOrder,
    StatedAmounts,
    build_order_or_report,
)
from quicken_helper.orders.model import Order, OrderCharge, OrderItem

ITEM = OrderItem(
    description="Example Widget",
    quantity=Decimal("1"),
    unit_price=Decimal("9.00"),
    line_total=Decimal("9.00"),
    item_tax=None,
)


def build(
    *,
    subtotal: str = "9.00",
    total: str = "9.50",
    charge: str = "9.50",
) -> Order | NotImportedOrder:
    """Build a synthetic order whose stated amounts are the given strings."""
    stated = StatedAmounts(
        subtotal=Decimal(subtotal),
        tax=Decimal("0.50"),
        shipping=Decimal("0.00"),
        fees=Decimal("0.00"),
        discounts=Decimal("0.00"),
        total=Decimal(total),
    )
    return build_order_or_report(
        retailer="example-retailer",
        order_id="SYN-ORDER-0002",
        order_date=date(2026, 1, 15),
        items=(ITEM,),
        charges=(OrderCharge(amount=Decimal(charge), charge_date=None),),
        subtotal=Decimal(subtotal),
        tax=Decimal("0.50"),
        shipping=Decimal("0.00"),
        fees=Decimal("0.00"),
        discounts=Decimal("0.00"),
        total=Decimal(total),
        charges_complete=True,
        stated=stated,
    )


def test_valid_fields_build_order() -> None:
    """Fields that pass every construction check build an ``Order``."""
    # Arrange / Act
    built = build()

    # Assert
    assert isinstance(built, Order)
    assert built.order_id == "SYN-ORDER-0002"
    assert built.refunds == ()


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"subtotal": "9.10", "total": "9.60", "charge": "9.60"}, "items_subtotal"),
        ({"total": "9.75", "charge": "9.75"}, "order_total"),
        ({"charge": "0.00"}, "positivity"),
    ],
)
def test_failed_check_becomes_entry_with_stated_amounts(
    overrides: dict[str, str], reason: str
) -> None:
    """A failed check yields an entry with the check name and stated amounts."""
    # Arrange / Act
    built = build(**overrides)

    # Assert
    assert isinstance(built, NotImportedOrder)
    assert built.order_identifier == "SYN-ORDER-0002"
    assert built.reason == reason
    assert built.flags == ()
    assert built.stated.subtotal == Decimal(overrides.get("subtotal", "9.00"))
    assert built.stated.total == Decimal(overrides.get("total", "9.50"))


def test_entry_json_uses_decimal_strings_and_null() -> None:
    """The protocol form holds decimal strings and null for absent amounts."""
    # Arrange
    entry = NotImportedOrder(
        order_identifier="SYN-ORDER-0002",
        reason="items_subtotal",
        flags=(),
        stated=StatedAmounts(
            subtotal=Decimal("9.00"),
            tax=Decimal("0.50"),
            shipping=Decimal("0.00"),
            total=Decimal("9.50"),
        ),
    )

    # Act
    payload = entry.to_json()

    # Assert
    assert payload == {
        "order_identifier": "SYN-ORDER-0002",
        "reason": "items_subtotal",
        "flags": [],
        "stated": {
            "subtotal": "9.00",
            "tax": "0.50",
            "shipping": "0.00",
            "fees": None,
            "discounts": None,
            "total": "9.50",
        },
    }
