"""Target payload key names and capture rules (spec rule P8, decision D5).

Every key name that the Target parser reads is defined here, so a change to
the retailer's payload shape is a change to this module only. The names are
implementation-time assumptions: no retailer response can be observed in
development or CI (spec risk K1), and an unknown shape fails closed.
"""

from __future__ import annotations

from types import MappingProxyType

from quicken_helper.orders.adapters.capture_orders import (
    KIND_JSON,
    CaptureRule,
    OrderKeys,
)

__all__ = [
    "BAG_FEE",
    "BOTTLE_DEPOSIT",
    "CAPTURE_RULES",
    "DISCOUNT_KEYS",
    "FEE_KEYS",
    "ORDER_KEYS",
    "RETAILER",
    "RULE_ORDER_DETAIL",
    "RULE_ORDER_HISTORY",
    "SERVICE_FEE",
    "TIP",
]

RETAILER = "target"

# Capture rule identifiers, shared with the main-process retailer profile.
RULE_ORDER_HISTORY = "order_history"
RULE_ORDER_DETAIL = "order_detail"

# Fee-type keys of the order summary (P8): each present amount is added to fees.
SERVICE_FEE = "service_fee"
BAG_FEE = "bag_fee"
BOTTLE_DEPOSIT = "bottle_deposit"
TIP = "driver_tip"
FEE_KEYS = (SERVICE_FEE, BAG_FEE, BOTTLE_DEPOSIT, TIP)

# Discount keys of the order summary: each present amount is added as a
# non-negative value to discounts.
DISCOUNT_KEYS = ("promotion_total", "discount_total")

ORDER_KEYS = OrderKeys(
    order_id="order_number",
    order_date="placed_date",
    status="order_status",
    statuses=frozenset({"PLACED", "PROCESSING", "SHIPPED", "DELIVERED", "COMPLETED"}),
    items="order_lines",
    item_description="item_title",
    item_quantity="quantity",
    item_unit_price="unit_price",
    item_line_total="line_total",
    item_tax="line_tax",
    summary="order_summary",
    subtotal="subtotal",
    tax="total_tax",
    shipping="shipping_total",
    fee_keys=FEE_KEYS,
    discount_keys=DISCOUNT_KEYS,
    total="grand_total",
    payments="payment_transactions",
    payment_amount="amount",
    payment_date="transaction_date",
)

CAPTURE_RULES = MappingProxyType(
    {
        RULE_ORDER_HISTORY: CaptureRule(
            kind=KIND_JSON, container_key="orders", many=True
        ),
        RULE_ORDER_DETAIL: CaptureRule(
            kind=KIND_JSON, container_key="order", many=False
        ),
    }
)
