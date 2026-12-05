"""Tests of the Target order source adapter (spec E6, P4)."""

from __future__ import annotations

import pytest

from quicken_helper.orders.adapter import OrderSourceAdapter
from quicken_helper.orders.adapters.capture_orders import Capture, UnknownRuleError
from quicken_helper.orders.adapters.target.adapter import TargetAdapter
from quicken_helper.orders.adapters.target.keys import RULE_ORDER_HISTORY
from quicken_helper.orders.model import Order
from quicken_helper.utilities.progress import (
    CancellationToken,
    OperationCancelledError,
)

# A synthetic order whose subtotal equals its item line total.
VALID_ORDER = (
    '{"order_number": "SYN-ORDER-0001", "placed_date": "2026-01-15",'
    ' "order_status": "SHIPPED",'
    ' "order_lines": [{"item_title": "Example Widget 6 PK", "quantity": 1,'
    ' "unit_price": 4.00, "line_total": 4.00}],'
    ' "order_summary": {"subtotal": 4.00, "total_tax": 0.25,'
    ' "shipping_total": 0.00, "grand_total": 4.25},'
    ' "payment_transactions": [{"amount": 4.25}]}'
)
# A synthetic order whose stated subtotal differs from its item line total.
MISMATCHED_ORDER = VALID_ORDER.replace("SYN-ORDER-0001", "SYN-ORDER-0002").replace(
    '"subtotal": 4.00', '"subtotal": 5.00'
)


def history(*orders: str) -> Capture:
    """Return an order-history capture of the given order JSON texts."""
    return Capture(
        kind="json",
        rule=RULE_ORDER_HISTORY,
        body='{"orders": [' + ", ".join(orders) + "]}",
    )


def test_adapter_satisfies_order_source_adapter_protocol() -> None:
    """The adapter type-checks as ``OrderSourceAdapter`` and returns orders."""
    # Arrange
    adapter: OrderSourceAdapter = TargetAdapter([history(VALID_ORDER)])

    # Act
    orders = adapter.read(cancellation=None)

    # Assert
    assert adapter.retailer == "target"
    assert len(orders) == 1
    assert all(isinstance(order, Order) for order in orders)
    assert all(order.retailer == adapter.retailer for order in orders)
    assert isinstance(type(adapter).retailer, property)


def test_unknown_rule_raises() -> None:
    """A capture naming a rule outside ``keys.py`` raises ``UnknownRuleError``."""
    # Arrange
    capture = Capture(kind="json", rule="example_unknown_rule", body="{}")

    # Act
    with pytest.raises(UnknownRuleError) as raised:
        TargetAdapter([history(VALID_ORDER), capture])

    # Assert
    assert raised.value.rule == "example_unknown_rule"


def test_adapter_exposes_not_imported_entries() -> None:
    """Reported orders are exposed and absent from ``read``."""
    # Arrange
    adapter = TargetAdapter([history(VALID_ORDER, MISMATCHED_ORDER)])

    # Act
    orders = adapter.read()

    # Assert
    assert [order.order_id for order in orders] == ["SYN-ORDER-0001"]
    assert [
        (entry.order_identifier, entry.reason) for entry in adapter.not_imported
    ] == [("SYN-ORDER-0002", "items_subtotal")]


def test_read_checks_cancellation() -> None:
    """A cancelled token stops ``read`` before any order is returned."""
    # Arrange
    adapter = TargetAdapter([history(VALID_ORDER)])
    token = CancellationToken()
    token.cancel()

    # Act / Assert
    with pytest.raises(OperationCancelledError):
        adapter.read(cancellation=token)
