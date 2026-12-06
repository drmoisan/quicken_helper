"""Tests of the Walmart order source adapter (spec E6, P4)."""

from __future__ import annotations

import pytest

from quicken_helper.orders.adapter import OrderSourceAdapter
from quicken_helper.orders.adapters.capture_orders import Capture, UnknownRuleError
from quicken_helper.orders.adapters.walmart.adapter import WalmartAdapter
from quicken_helper.orders.adapters.walmart.keys import RULE_ORDER_LIST
from quicken_helper.orders.model import Order

# A synthetic order whose subtotal equals its item line total.
VALID_ORDER = (
    '{"orderId": "SYN-ORDER-0001", "orderDate": "2026-01-15",'
    ' "status": "PICKED_UP",'
    ' "items": [{"name": "Example Widget 6 PK", "quantity": 1,'
    ' "unitPrice": 4.00, "linePrice": 4.00}],'
    ' "priceDetails": {"subTotal": 4.00, "taxTotal": 0.25,'
    ' "deliveryCharge": 0.00, "grandTotal": 4.25},'
    ' "payments": [{"amount": 4.25}]}'
)
# A synthetic order whose stated total differs from its amounts.
MISMATCHED_ORDER = (
    VALID_ORDER.replace("SYN-ORDER-0001", "SYN-ORDER-0002")
    .replace('"grandTotal": 4.25', '"grandTotal": 4.75, "bagFee": 0.10, "savings": 0')
    .replace('"amount": 4.25', '"amount": 4.75')
)


def order_list(*orders: str) -> Capture:
    """Return a navigation capture of the given order JSON texts."""
    return Capture(
        kind="json",
        rule=RULE_ORDER_LIST,
        body='{"orders": [' + ", ".join(orders) + "]}",
    )


def test_adapter_satisfies_order_source_adapter_protocol() -> None:
    """The adapter type-checks as ``OrderSourceAdapter`` and returns orders."""
    # Arrange
    adapter: OrderSourceAdapter = WalmartAdapter([order_list(VALID_ORDER)])

    # Act
    orders = adapter.read(cancellation=None)

    # Assert
    assert adapter.retailer == "walmart"
    assert len(orders) == 1
    assert all(isinstance(order, Order) for order in orders)
    assert all(order.retailer == adapter.retailer for order in orders)
    assert isinstance(type(adapter).retailer, property)


def test_unknown_rule_raises() -> None:
    """A capture naming a rule outside ``keys.py`` raises ``UnknownRuleError``."""
    # Arrange
    capture = Capture(kind="json", rule="order_history", body="{}")

    # Act
    with pytest.raises(UnknownRuleError) as raised:
        WalmartAdapter([capture])

    # Assert
    assert raised.value.rule == "order_history"


def test_adapter_exposes_not_imported_entries() -> None:
    """Reported orders are exposed and absent from ``read``."""
    # Arrange
    adapter = WalmartAdapter([order_list(VALID_ORDER, MISMATCHED_ORDER)])

    # Act
    orders = adapter.read()

    # Assert
    assert [order.order_id for order in orders] == ["SYN-ORDER-0001"]
    assert [
        (entry.order_identifier, entry.reason) for entry in adapter.not_imported
    ] == [("SYN-ORDER-0002", "order_total")]
