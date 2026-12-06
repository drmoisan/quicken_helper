"""Walmart payload key names and capture rules (spec rule P8, decision D5).

Every key name that the Walmart parser reads is defined here, so a change to
the retailer's payload shape is a change to this module only. The document
rule is an ``html`` capture whose order is in one embedded JSON block opened
by ``DOCUMENT_MARKER``; the navigation rule is a ``json`` capture of an order
list. The names are implementation-time assumptions: no retailer response can
be observed in development or CI (spec risk K1), and an unknown shape fails
closed.
"""

from __future__ import annotations

from types import MappingProxyType

from quicken_helper.orders.adapters.capture_orders import (
    KIND_HTML,
    KIND_JSON,
    CaptureRule,
    OrderKeys,
)

__all__ = [
    "BAG_FEE",
    "BOTTLE_DEPOSIT",
    "CAPTURE_RULES",
    "DISCOUNT_KEYS",
    "DOCUMENT_MARKER",
    "FEE_KEYS",
    "ORDER_KEYS",
    "RETAILER",
    "RULE_ORDER_DOCUMENT",
    "RULE_ORDER_LIST",
    "SERVICE_FEE",
    "TIP",
]

RETAILER = "walmart"

# Capture rule identifiers, shared with the main-process retailer profile.
RULE_ORDER_LIST = "order_list"
RULE_ORDER_DOCUMENT = "order_document"

# The fixed text that opens the embedded JSON block of an order page.
DOCUMENT_MARKER = '<script id="__NEXT_DATA__" type="application/json">'

# Fee-type keys of the price details (P8): each present amount is added to fees.
SERVICE_FEE = "serviceFee"
BAG_FEE = "bagFee"
BOTTLE_DEPOSIT = "bottleDeposit"
TIP = "driverTip"
FEE_KEYS = (SERVICE_FEE, BAG_FEE, BOTTLE_DEPOSIT, TIP)

# Discount keys of the price details: each present amount is added as a
# non-negative value to discounts.
DISCOUNT_KEYS = ("savings", "promoDiscount")

ORDER_KEYS = OrderKeys(
    order_id="orderId",
    order_date="orderDate",
    status="status",
    statuses=frozenset({"PLACED", "IN_PROGRESS", "SHIPPED", "DELIVERED", "PICKED_UP"}),
    items="items",
    item_description="name",
    item_quantity="quantity",
    item_unit_price="unitPrice",
    item_line_total="linePrice",
    item_tax="lineTax",
    summary="priceDetails",
    subtotal="subTotal",
    tax="taxTotal",
    shipping="deliveryCharge",
    fee_keys=FEE_KEYS,
    discount_keys=DISCOUNT_KEYS,
    total="grandTotal",
    payments="payments",
    payment_amount="amount",
    payment_date="chargeDate",
)

CAPTURE_RULES = MappingProxyType(
    {
        RULE_ORDER_LIST: CaptureRule(kind=KIND_JSON, container_key="orders", many=True),
        RULE_ORDER_DOCUMENT: CaptureRule(
            kind=KIND_HTML, container_key="order", many=False, marker=DOCUMENT_MARKER
        ),
    }
)
