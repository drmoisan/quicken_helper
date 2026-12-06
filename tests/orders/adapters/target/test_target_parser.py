"""Tests of the Target capture parser (spec rules P1 to P8)."""

from __future__ import annotations

import json
from copy import deepcopy
from datetime import date
from decimal import Decimal
from typing import cast

import pytest
from hypothesis import given, strategies as st

from quicken_helper.orders.adapters.capture_orders import Capture
from quicken_helper.orders.adapters.strict_readers import UnknownShapeError
from quicken_helper.orders.adapters.target.keys import (
    RULE_ORDER_DETAIL,
    RULE_ORDER_HISTORY,
)
from quicken_helper.orders.adapters.target.parser import parse_target_captures
from quicken_helper.orders.model import Order

Payload = dict[str, object]


def number_marker(value: object) -> str:
    """Mark a ``Decimal`` so that ``encode`` writes it as a bare JSON number."""
    return f"@@{value}@@"


def encode(payload: object) -> str:
    """Return JSON text in which every ``Decimal`` is a JSON number literal."""
    text = json.dumps(payload, default=number_marker)
    return text.replace('"@@', "").replace('@@"', "")


def amount(text: str) -> Decimal:
    """Return a synthetic amount."""
    return Decimal(text)


def target_order(order_number: str = "SYN-ORDER-0001") -> Payload:
    """Return a synthetic Target order that passes every construction check."""
    return {
        "order_number": order_number,
        "placed_date": "2026-01-15",
        "order_status": "DELIVERED",
        "order_lines": [
            {
                "item_title": "Example Widget 6 PK",
                "quantity": 1,
                "unit_price": amount("4.00"),
                "line_total": amount("4.00"),
            },
            {
                "item_title": "Example Soda",
                "quantity": 2,
                "unit_price": amount("1.00"),
                "line_total": amount("2.00"),
                "line_tax": amount("0.25"),
            },
        ],
        "order_summary": {
            "subtotal": amount("6.00"),
            "total_tax": amount("0.25"),
            "shipping_total": amount("0.00"),
            "grand_total": amount("6.25"),
        },
        "payment_transactions": [
            {"amount": amount("6.25"), "transaction_date": "2026-01-16"}
        ],
        "unexpected_extra": {"ignored": True},
    }


def history(*orders: Payload) -> Capture:
    """Return an order-history capture holding the given orders."""
    return Capture(
        kind="json", rule=RULE_ORDER_HISTORY, body=encode({"orders": list(orders)})
    )


def summary_of(order: Payload) -> dict[str, object]:
    """Return the mutable summary object of a fixture order."""
    return cast("dict[str, object]", order["order_summary"])


def test_valid_capture_maps_to_orders_with_decimal_amounts() -> None:
    """A valid capture maps to orders whose amounts are fixture decimals."""
    # Arrange
    capture = history(target_order(), target_order("SYN-ORDER-0002"))

    # Act
    orders, reported = parse_target_captures([capture])

    # Assert
    assert reported == ()
    assert [order.order_id for order in orders] == ["SYN-ORDER-0001", "SYN-ORDER-0002"]
    order = orders[0]
    assert order.order_date == date(2026, 1, 15)
    assert (order.subtotal, order.tax, order.shipping, order.total) == (
        Decimal("6.00"),
        Decimal("0.25"),
        Decimal("0.00"),
        Decimal("6.25"),
    )
    soda = order.items[1]
    assert (soda.description, soda.quantity, soda.unit_price, soda.line_total) == (
        "Example Soda",
        Decimal("2"),
        Decimal("1.00"),
        Decimal("2.00"),
    )
    assert soda.item_tax == Decimal("0.25")
    assert order.items[0].item_tax is None
    assert order.charges[0].amount == Decimal("6.25")
    assert order.charges[0].charge_date == date(2026, 1, 16)
    assert order.charges_complete is True
    amounts = [order.subtotal, order.tax, order.total, soda.unit_price, soda.line_total]
    assert all(isinstance(value, Decimal) for value in amounts)


def test_missing_required_key_raises_unknown_shape() -> None:
    """A missing required key raises with its path, expected, and found type."""
    # Arrange
    order = target_order()
    del order["placed_date"]

    # Act
    with pytest.raises(UnknownShapeError) as raised:
        parse_target_captures([history(target_order("SYN-ORDER-0002"), order)])

    # Assert
    assert raised.value.path == "$.orders[1].placed_date"
    assert (raised.value.expected, raised.value.found_type) == ("present", "missing")


REQUIRED_KEY_PATHS: list[tuple[str, ...]] = [
    ("order_number",),
    ("placed_date",),
    ("order_status",),
    ("order_lines",),
    ("order_summary",),
    ("order_lines", "0", "item_title"),
    ("order_lines", "1", "quantity"),
    ("payment_transactions", "0", "amount"),
]


def as_object(value: object) -> object:
    """Return a value typed as ``object`` so the key walk starts untyped."""
    return value


def without_key(order: Payload, key_path: tuple[str, ...]) -> Payload:
    """Return a copy of a fixture order with the key at ``key_path`` removed."""
    copy = deepcopy(order)
    container = as_object(copy)
    # Walk to the parent container of the key: digit segments index arrays.
    for segment in key_path[:-1]:
        if segment.isdigit():
            container = cast("list[object]", container)[int(segment)]
        else:
            container = cast("dict[str, object]", container)[segment]
    del cast("dict[str, object]", container)[key_path[-1]]
    return copy


@given(
    key_path=st.sampled_from(REQUIRED_KEY_PATHS),
    position=st.integers(min_value=0, max_value=2),
)
def test_no_order_returned_without_required_key(
    key_path: tuple[str, ...], position: int
) -> None:
    """No order is returned when any order of the capture lacks a required key."""
    # Arrange
    orders = [target_order(f"SYN-ORDER-000{index}") for index in range(3)]
    orders[position] = without_key(orders[position], key_path)

    # Act / Assert
    with pytest.raises(UnknownShapeError) as raised:
        parse_target_captures([history(*orders)])
    assert raised.value.found_type == "missing"


def test_subtotal_mismatch_is_reported_not_built() -> None:
    """An order whose items do not sum to the subtotal is reported, not built."""
    # Arrange
    mismatched = target_order("SYN-ORDER-0002")
    summary_of(mismatched).update(
        {
            "subtotal": amount("9.00"),
            "total_tax": amount("0.50"),
            "shipping_total": amount("0.00"),
            "grand_total": amount("9.50"),
        }
    )

    # Act
    orders, reported = parse_target_captures([history(target_order(), mismatched)])

    # Assert
    assert [order.order_id for order in orders] == ["SYN-ORDER-0001"]
    assert len(reported) == 1
    assert reported[0].to_json() == {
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


def test_total_mismatch_is_reported_not_built() -> None:
    """An order whose amounts do not give the stated total is reported."""
    # Arrange
    mismatched = target_order("SYN-ORDER-0003")
    summary_of(mismatched).update(
        {
            "bag_fee": amount("0.10"),
            "promotion_total": amount("0.00"),
            "grand_total": amount("6.40"),
        }
    )
    mismatched["payment_transactions"] = [{"amount": amount("6.40")}]

    # Act
    orders, reported = parse_target_captures([history(mismatched, target_order())])

    # Assert
    assert [order.order_id for order in orders] == ["SYN-ORDER-0001"]
    assert [(entry.order_identifier, entry.reason) for entry in reported] == [
        ("SYN-ORDER-0003", "order_total")
    ]
    assert reported[0].stated.total == Decimal("6.40")
    assert reported[0].stated.fees == Decimal("0.10")


def test_tip_bag_fee_and_deposit_map_into_fees_and_reconcile() -> None:
    """Tip, bag fee, and deposit sum into fees and the order reconciles."""
    # Arrange
    order = target_order()
    summary_of(order).update(
        {
            "bag_fee": amount("0.10"),
            "bottle_deposit": amount("0.20"),
            "driver_tip": amount("3.00"),
            "promotion_total": amount("-1.00"),
            "grand_total": amount("8.55"),
        }
    )
    order["payment_transactions"] = [{"amount": amount("8.55")}]

    # Act
    orders, reported = parse_target_captures([history(order)])

    # Assert
    assert reported == ()
    built = orders[0]
    assert built.fees == Decimal("3.30")
    assert built.discounts == Decimal("1.00")
    assert built.total == Decimal("8.55")
    assert built.unverified_checks == ()


def test_absent_fee_and_discount_keys_leave_fields_unset() -> None:
    """With no fee-type or discount key, fees and discounts stay ``None``."""
    # Arrange / Act
    orders, _ = parse_target_captures([history(target_order())])

    # Assert
    built = orders[0]
    assert (built.fees, built.discounts) == (None, None)
    assert (built.subtotal, built.tax, built.shipping, built.total) == (
        Decimal("6.00"),
        Decimal("0.25"),
        Decimal("0.00"),
        Decimal("6.25"),
    )
    assert "order_total" in built.unverified_checks


def test_order_identifier_and_retailer_pass_through() -> None:
    """The order identifier and retailer are passed through unchanged."""
    # Arrange
    detail = Capture(
        kind="json",
        rule=RULE_ORDER_DETAIL,
        body=encode({"order": target_order("SYN-ORDER-0042")}),
    )

    # Act
    orders, _ = parse_target_captures([detail])

    # Assert
    assert [(order.retailer, order.order_id) for order in orders] == [
        ("target", "SYN-ORDER-0042")
    ]
    assert isinstance(orders[0], Order)


def test_order_without_payment_list_has_no_complete_charges() -> None:
    """A payload without a payment list gives no charge and incomplete charges."""
    # Arrange
    order = target_order()
    del order["payment_transactions"]

    # Act
    orders, _ = parse_target_captures([history(order)])

    # Assert
    assert orders[0].charges == ()
    assert orders[0].charges_complete is False


def test_capture_kind_must_match_rule_kind() -> None:
    """A capture whose kind differs from its rule's kind is an unknown shape."""
    # Arrange
    capture = Capture(kind="html", rule=RULE_ORDER_HISTORY, body="<html></html>")

    # Act
    with pytest.raises(UnknownShapeError) as raised:
        parse_target_captures([capture])

    # Assert
    assert (raised.value.path, raised.value.found_type) == ("$", "html")
