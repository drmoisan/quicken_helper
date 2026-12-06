"""Tests of the Walmart capture parser (spec rules P1 to P8)."""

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
from quicken_helper.orders.adapters.walmart.keys import (
    DOCUMENT_MARKER,
    RULE_ORDER_DOCUMENT,
    RULE_ORDER_LIST,
)
from quicken_helper.orders.adapters.walmart.parser import parse_walmart_captures

Payload = dict[str, object]


def number_marker(value: object) -> str:
    """Mark a ``Decimal`` so that ``encode`` writes it as a bare JSON number."""
    return f"@@{value}@@"


def encode(payload: object) -> str:
    """Return JSON text in which every ``Decimal`` is a JSON number literal."""
    text = json.dumps(payload, default=number_marker)
    return text.replace('"@@', "").replace('@@"', "")


def walmart_order(order_id: str = "SYN-ORDER-0001") -> Payload:
    """Return a synthetic Walmart order that passes every construction check."""
    return {
        "orderId": order_id,
        "orderDate": "2026-01-15T09:30:00Z",
        "status": "DELIVERED",
        "items": [
            {
                "name": "Example Widget 6 PK",
                "quantity": 1,
                "unitPrice": Decimal("4.00"),
                "linePrice": Decimal("4.00"),
            },
            {
                "name": "Example Soda",
                "quantity": 2,
                "unitPrice": Decimal("1.00"),
                "linePrice": Decimal("2.00"),
            },
        ],
        "priceDetails": {
            "subTotal": Decimal("6.00"),
            "taxTotal": Decimal("0.25"),
            "deliveryCharge": Decimal("0.00"),
            "grandTotal": Decimal("6.25"),
        },
        "payments": [{"amount": Decimal("6.25"), "chargeDate": "2026-01-16"}],
    }


def order_list(*orders: Payload) -> Capture:
    """Return a navigation capture holding the given orders."""
    return Capture(
        kind="json", rule=RULE_ORDER_LIST, body=encode({"orders": list(orders)})
    )


def order_document(body: str) -> Capture:
    """Return a document capture with the given page text."""
    return Capture(kind="html", rule=RULE_ORDER_DOCUMENT, body=body)


def page(order: Payload) -> str:
    """Return a synthetic order page with one embedded block for ``order``."""
    block = encode({"order": order})
    return f"<html><head>{DOCUMENT_MARKER}{block}</script></head><body></body></html>"


def details_of(order: Payload) -> dict[str, object]:
    """Return the mutable price details object of a fixture order."""
    return cast("dict[str, object]", order["priceDetails"])


def test_json_capture_maps_to_orders_with_decimal_amounts() -> None:
    """A navigation capture maps to orders whose amounts are fixture decimals."""
    # Arrange
    capture = order_list(walmart_order(), walmart_order("SYN-ORDER-0002"))

    # Act
    orders, reported = parse_walmart_captures([capture])

    # Assert
    assert reported == ()
    assert [(order.retailer, order.order_id) for order in orders] == [
        ("walmart", "SYN-ORDER-0001"),
        ("walmart", "SYN-ORDER-0002"),
    ]
    order = orders[0]
    assert order.order_date == date(2026, 1, 15)
    assert (order.subtotal, order.tax, order.shipping, order.total) == (
        Decimal("6.00"),
        Decimal("0.25"),
        Decimal("0.00"),
        Decimal("6.25"),
    )
    assert order.items[1].quantity == Decimal("2")
    assert order.items[1].unit_price == Decimal("1.00")
    assert order.charges[0].amount == Decimal("6.25")
    assert all(isinstance(item.line_total, Decimal) for item in order.items)


def test_html_capture_maps_embedded_block() -> None:
    """A document capture maps the order of its single embedded block."""
    # Arrange
    capture = order_document(page(walmart_order("SYN-ORDER-0007")))

    # Act
    orders, reported = parse_walmart_captures([capture])

    # Assert
    assert reported == ()
    assert [order.order_id for order in orders] == ["SYN-ORDER-0007"]
    assert orders[0].total == Decimal("6.25")


@pytest.mark.parametrize(
    ("body", "found"),
    [
        ("<html><body>no block</body></html>", "none"),
        (
            page(walmart_order()) + page(walmart_order("SYN-ORDER-0002")),
            "several",
        ),
    ],
    ids=["zero-blocks", "several-blocks"],
)
def test_html_capture_with_zero_or_several_blocks_raises(body: str, found: str) -> None:
    """A document capture with zero or several embedded blocks raises."""
    # Arrange
    capture = order_document(body)

    # Act
    with pytest.raises(UnknownShapeError) as raised:
        parse_walmart_captures([capture])

    # Assert
    assert (raised.value.path, raised.value.found_type) == ("$", found)


REQUIRED_KEY_PATHS: list[tuple[str, ...]] = [
    ("orderId",),
    ("orderDate",),
    ("status",),
    ("items",),
    ("priceDetails",),
    ("items", "0", "name"),
    ("items", "1", "quantity"),
    ("payments", "0", "amount"),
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
    orders = [walmart_order(f"SYN-ORDER-000{index}") for index in range(3)]
    orders[position] = without_key(orders[position], key_path)

    # Act / Assert
    with pytest.raises(UnknownShapeError) as raised:
        parse_walmart_captures([order_list(*orders)])
    assert raised.value.found_type == "missing"


@pytest.mark.parametrize(
    ("details", "reason"),
    [
        (
            {
                "subTotal": Decimal("9.00"),
                "taxTotal": Decimal("0.50"),
                "deliveryCharge": Decimal("0.00"),
                "grandTotal": Decimal("9.50"),
            },
            "items_subtotal",
        ),
        (
            {
                "subTotal": Decimal("6.00"),
                "taxTotal": Decimal("0.50"),
                "deliveryCharge": Decimal("0.00"),
                "bagFee": Decimal("0.10"),
                "savings": Decimal("0.00"),
                "grandTotal": Decimal("9.50"),
            },
            "order_total",
        ),
    ],
    ids=["items-subtotal", "order-total"],
)
def test_mismatch_is_reported_not_built(details: Payload, reason: str) -> None:
    """An unreconciled order is reported with its check and stated amounts."""
    # Arrange
    mismatched = walmart_order("SYN-ORDER-0002")
    mismatched["priceDetails"] = details
    mismatched["payments"] = [{"amount": Decimal("9.50")}]

    # Act
    orders, reported = parse_walmart_captures([order_list(walmart_order(), mismatched)])

    # Assert
    assert [order.order_id for order in orders] == ["SYN-ORDER-0001"]
    assert len(reported) == 1
    entry = reported[0].to_json()
    assert entry["order_identifier"] == "SYN-ORDER-0002"
    assert entry["reason"] == reason
    assert entry["flags"] == []
    stated = cast("dict[str, object]", entry["stated"])
    assert stated["subtotal"] == str(details["subTotal"])
    assert stated["tax"] == "0.50"
    assert stated["total"] == "9.50"


def test_tip_bag_fee_and_deposit_map_into_fees_and_reconcile() -> None:
    """Tip, bag fee, and deposit sum into fees and the order reconciles."""
    # Arrange
    order = walmart_order()
    details_of(order).update(
        {
            "bagFee": Decimal("0.10"),
            "bottleDeposit": Decimal("0.20"),
            "driverTip": Decimal("3.00"),
            "serviceFee": Decimal("1.00"),
            "savings": Decimal("1.50"),
            "grandTotal": Decimal("9.05"),
        }
    )
    order["payments"] = [{"amount": Decimal("9.05")}]

    # Act
    orders, reported = parse_walmart_captures([order_list(order)])

    # Assert
    assert reported == ()
    built = orders[0]
    assert built.fees == Decimal("4.30")
    assert built.discounts == Decimal("1.50")
    assert built.total == Decimal("9.05")
    assert built.unverified_checks == ()
