"""Tests of the receipt order source adapter (rule R9, D8, D10, D14)."""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.orders.adapter import OrderSourceAdapter
from quicken_helper.orders.adapters.receipts.adapter import ReceiptAdapter
from quicken_helper.orders.adapters.receipts.parser import parse_receipt
from quicken_helper.orders.model import Order

STORY = (
    "EXAMPLE MARKET\n2026-01-15\nExample Widget 6 PK 4.00\nExample Soda 2.00\n"
    "2 @ 1.00\nBOTTLE DEP 0.10\nSUBTOTAL 6.00\nTAX 0.25\nTOTAL 6.35"
)
HEADER = "EXAMPLE MARKET\n2026-01-15\n"


def adapter_for(text: str) -> ReceiptAdapter:
    """Return the adapter of a synthetic receipt text."""
    return ReceiptAdapter(parse_receipt(text))


def test_story_receipt_maps_to_reconciled_order() -> None:
    """The story receipt maps to an order that passes every check (R9)."""
    # Arrange / Act
    orders = adapter_for(STORY).read()

    # Assert
    (order,) = orders
    assert (
        order.subtotal,
        order.tax,
        order.fees,
        order.shipping,
        order.discounts,
        order.total,
    ) == (
        Decimal("6.00"),
        Decimal("0.25"),
        Decimal("0.10"),
        Decimal("0"),
        Decimal("0"),
        Decimal("6.35"),
    )
    assert len(order.items) == 2
    assert order.unverified_checks == ()
    assert order.retailer == "EXAMPLE MARKET"
    assert order.order_date == date(2026, 1, 15)
    (charge,) = order.charges
    assert (charge.amount, charge.charge_date) == (Decimal("6.35"), date(2026, 1, 15))
    assert order.charges_complete is True


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (
            "Example Soda 2.00\nDEPOSIT 0.10\nSUBTOTAL 2.10\nTAX 0.20\nTOTAL 2.30",
            {"subtotal": "2.10", "fees": "0", "discounts": "0", "items": 2},
        ),
        (
            "Example Widget 4.00\nSUBTOTAL 4.00\nBAG FEE 0.10\nTOTAL 4.10",
            {"subtotal": "4.00", "fees": "0.10", "discounts": "0", "items": 1},
        ),
        (
            "Example Widget 4.00\nSUBTOTAL 4.00\nTIP 1.00\nTOTAL 5.00",
            {"subtotal": "4.00", "fees": "1.00", "discounts": "0", "items": 1},
        ),
        (
            "Example Widget 4.00\nCOUPON 0.50\nSUBTOTAL 3.50\nTOTAL 3.50",
            {"subtotal": "4.00", "fees": "0", "discounts": "0.50", "items": 1},
        ),
        (
            "Example Widget 4.00\nExample Gadget -1.00\nSUBTOTAL 3.00\nTOTAL 3.00",
            {"subtotal": "4.00", "fees": "0", "discounts": "1.00", "items": 1},
        ),
    ],
)
def test_legitimate_receipts_map_to_reconciled_orders(
    body: str, expected: dict[str, object]
) -> None:
    """Deposit-inside, bag fee, tip, and discount receipts build orders."""
    # Arrange
    adapter = adapter_for(HEADER + body)

    # Act
    orders = adapter.read()

    # Assert
    assert adapter.not_imported == ()
    (order,) = orders
    assert order.subtotal == Decimal(str(expected["subtotal"]))
    assert order.fees == Decimal(str(expected["fees"]))
    assert order.discounts == Decimal(str(expected["discounts"]))
    assert order.shipping == Decimal("0")
    assert len(order.items) == expected["items"]
    assert order.unverified_checks == ()


def test_deposit_inside_item_names_its_linked_line() -> None:
    """A deposit inside the subtotal becomes an item naming its linked line."""
    # Arrange / Act
    (order,) = adapter_for(
        HEADER + "Example Soda 2.00\nDEPOSIT 0.10\nSUBTOTAL 2.10\nTOTAL 2.10"
    ).read()

    # Assert
    assert [item.description for item in order.items] == [
        "Example Soda",
        "DEPOSIT 0.10 (deposit for line 3)",
    ]


def test_flagged_receipt_is_reported_not_built() -> None:
    """``SUBTOTAL 6.50`` is reported as ``receipt_flagged`` and not built."""
    # Arrange
    adapter = adapter_for(STORY.replace("SUBTOTAL 6.00", "SUBTOTAL 6.50"))

    # Act
    orders = adapter.read()

    # Assert
    assert orders == ()
    (entry,) = adapter.not_imported
    assert entry.reason == "receipt_flagged"
    assert entry.flags == ("unreconciled",)
    assert entry.order_identifier == adapter.order_identifier
    assert entry.stated.to_json() == {
        "subtotal": "6.50",
        "tax": "0.25",
        "shipping": None,
        "fees": "0",
        "discounts": "0",
        "total": "6.35",
    }


@pytest.mark.parametrize(
    ("text", "flag"),
    [
        (
            "2026-01-15\nExample Widget 4.00\nSUBTOTAL 4.00\nTOTAL 4.00",
            "merchant_missing",
        ),
        (
            "EXAMPLE MARKET\nExample Widget 4.00\nSUBTOTAL 4.00\nTOTAL 4.00",
            "date_missing",
        ),
    ],
)
def test_merchant_or_date_missing_is_reported_not_built(text: str, flag: str) -> None:
    """A receipt without a merchant or a date is reported and not built."""
    # Arrange
    adapter = adapter_for(text)

    # Act
    orders = adapter.read()

    # Assert
    assert orders == ()
    (entry,) = adapter.not_imported
    assert (entry.reason, entry.flags) == ("receipt_flagged", (flag,))
    assert adapter.retailer in {"EXAMPLE MARKET", "unknown-merchant"}


def test_receipt_without_total_line_reports_null_stated_total() -> None:
    """A receipt with no ``total`` line is reported with a null stated total."""
    # Arrange
    adapter = adapter_for(HEADER + "Example Widget 4.00\nSUBTOTAL 4.00")

    # Act
    orders = adapter.read()

    # Assert
    assert orders == ()
    (entry,) = adapter.not_imported
    assert entry.reason == "receipt_flagged"
    assert entry.stated.subtotal == Decimal("4.00")
    assert entry.stated.total is None


def test_zero_total_receipt_reports_positivity() -> None:
    """A reconciled receipt with a zero total fails ``positivity`` on the charge."""
    # Arrange
    adapter = adapter_for(HEADER + "Example Widget 0.00\nSUBTOTAL 0.00\nTOTAL 0.00")

    # Act
    orders = adapter.read()

    # Assert
    assert orders == ()
    (entry,) = adapter.not_imported
    assert (entry.reason, entry.flags) == ("positivity", ())
    assert entry.stated.total == Decimal("0.00")


def test_order_identifier_is_stable_and_content_derived() -> None:
    """The identifier is ``receipt-`` and 16 hex digits of the normalized text."""
    # Arrange
    first = adapter_for(STORY)
    second = adapter_for(STORY)
    crlf = adapter_for(STORY.replace("\n", "\r\n"))
    other = adapter_for(STORY.replace("TAX 0.25", "TAX 0.26"))

    # Act / Assert
    assert first.order_identifier == second.order_identifier == crlf.order_identifier
    assert re.fullmatch(r"receipt-[0-9a-f]{16}", first.order_identifier)
    assert other.order_identifier != first.order_identifier
    (order,) = first.read()
    assert order.order_id == first.order_identifier


def test_adapter_satisfies_order_source_adapter_protocol() -> None:
    """The adapter type-checks as ``OrderSourceAdapter`` and returns orders."""
    # Arrange
    adapter: OrderSourceAdapter = adapter_for(STORY)

    # Act
    orders = adapter.read(cancellation=None)

    # Assert
    assert len(orders) == 1
    assert all(isinstance(order, Order) for order in orders)
    assert all(order.retailer == adapter.retailer for order in orders)
    assert isinstance(type(adapter).retailer, property)


def test_unflagged_result_without_merchant_is_rejected() -> None:
    """A result without flags but without a merchant is a programming error."""
    # Arrange
    result = replace(parse_receipt(STORY), merchant=None)

    # Act / Assert
    with pytest.raises(ValueError, match="merchant"):
        ReceiptAdapter(result)
