"""Tests of ``parse_receipt`` (rules R1 to R7)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.orders.adapters.receipts.lines import LineKind
from quicken_helper.orders.adapters.receipts.parser import parse_receipt
from quicken_helper.orders.adapters.receipts.reconcile import ReceiptFlag

STORY_LINES = [
    "EXAMPLE MARKET",
    "2026-01-15",
    "Example Widget 6 PK 4.00",
    "Example Soda 2.00",
    "2 @ 1.00",
    "BOTTLE DEP 0.10",
    "SUBTOTAL 6.00",
    "TAX 0.25",
    "TOTAL 6.35",
]
STORY = "\n".join(STORY_LINES)
BODY = "Example Widget 4.00\nSUBTOTAL 4.00\nTOTAL 4.00"


def test_story_receipt_is_parsed() -> None:
    """The user-story receipt parses with no flag and the stated values."""
    # Arrange / Act
    result = parse_receipt(STORY)

    # Assert
    assert result.flags == ()
    assert [line.text for line in result.lines] == STORY_LINES
    assert [line.number for line in result.lines] == list(range(1, 10))
    assert result.merchant == "EXAMPLE MARKET"
    assert result.purchase_date == date(2026, 1, 15)
    widget, soda = result.items
    assert (widget.description, widget.quantity, widget.line_total) == (
        "Example Widget 6 PK",
        Decimal("1"),
        Decimal("4.00"),
    )
    assert (soda.description, soda.quantity, soda.unit_price, soda.line_total) == (
        "Example Soda",
        Decimal("2"),
        Decimal("1.00"),
        Decimal("2.00"),
    )
    (deposit,) = result.deposits
    assert (deposit.amount, deposit.linked_line) == (Decimal("0.10"), 4)
    assert result.deposit_placement == "outside"
    assert result.stated_subtotal == Decimal("6.00")
    assert result.tax == Decimal("0.25")
    assert result.stated_total == Decimal("6.35")
    amounts = [
        result.stated_subtotal,
        result.stated_total,
        result.tax,
        deposit.amount,
        *(item.line_total for item in result.items),
        *(item.unit_price for item in result.items),
    ]
    assert all(isinstance(amount, Decimal) for amount in amounts)


def test_changed_subtotal_is_unreconciled_with_quantity_one() -> None:
    """``SUBTOTAL 6.50`` is unreconciled; every item has quantity 1."""
    # Arrange / Act
    result = parse_receipt(STORY.replace("SUBTOTAL 6.00", "SUBTOTAL 6.50"))

    # Assert
    assert result.flags == (ReceiptFlag.UNRECONCILED,)
    assert [item.quantity for item in result.items] == [Decimal("1"), Decimal("1")]
    assert [item.line_total for item in result.items] == [
        Decimal("4.00"),
        Decimal("2.00"),
    ]
    assert result.stated_subtotal == Decimal("6.50")
    assert result.stated_total == Decimal("6.35")
    assert result.deposit_placement is None


@pytest.mark.parametrize(
    ("item_line", "quantity"),
    [
        ("Example Soda 3 @ 1.25 3.75", Decimal("3")),
        ("Example Soda 3 x 1.25 3.75", Decimal("3")),
        ("Example Soda 3 for 3.75 3.75", Decimal("3")),
        ("Example Soda QTY 3 3.75", Decimal("3")),
    ],
)
def test_accepted_count_unit_price_times_n_equals_line_total(
    item_line: str, quantity: Decimal
) -> None:
    """An accepted inline count has unit price times n equal to the line total."""
    # Arrange
    text = f"EXAMPLE MARKET\n2026-01-15\n{item_line}\nSUBTOTAL 3.75\nTOTAL 3.75"

    # Act
    result = parse_receipt(text)

    # Assert
    assert result.flags == ()
    (item,) = result.items
    assert item.quantity == quantity
    assert item.unit_price * item.quantity == item.line_total == Decimal("3.75")


@pytest.mark.parametrize(
    "lines",
    [
        "Example Soda 2.50\n2 @ 1.00",
        "Example Soda 3 @ 1.00 2.50",
        "Example Soda QTY 3 2.50\n",
        "Example Apples 1.25 @ 2.00 2.50",
        "Example Apples 2.50\n1.25 lb @ 2.00 /lb",
    ],
)
def test_failed_identity_keeps_quantity_one(lines: str) -> None:
    """A marker whose identity fails leaves quantity 1 and the printed total."""
    # Arrange
    text = f"EXAMPLE MARKET\n2026-01-15\n{lines}\nSUBTOTAL 2.50\nTOTAL 2.50"

    # Act
    result = parse_receipt(text)

    # Assert
    assert result.flags == ()
    (item,) = result.items
    assert (item.quantity, item.unit_price, item.line_total) == (
        Decimal("1"),
        Decimal("2.50"),
        Decimal("2.50"),
    )


def test_flagged_receipt_returns_every_line_and_quantity_one() -> None:
    """A flagged receipt keeps every line and accepts no count."""
    # Arrange
    text = STORY.replace("TOTAL 6.35", "TOTAL 7.00")

    # Act
    result = parse_receipt(text)

    # Assert
    assert result.flags == (ReceiptFlag.UNRECONCILED,)
    assert [line.text for line in result.lines] == text.split("\n")
    assert all(item.quantity == Decimal("1") for item in result.items)
    assert [line.kind for line in result.lines][4] is LineKind.QUANTITY_DETAIL


def test_deposit_is_separate_and_linked() -> None:
    """A deposit is its own line, linked to the nearest preceding item."""
    # Arrange
    text = (
        "EXAMPLE MARKET\n2026-01-15\nExample Widget 4.00\nExample Soda 2.00\n"
        "CRV 0.10\nREDEMPTION 0.05\nSUBTOTAL 6.00\nTOTAL 6.15"
    )

    # Act
    result = parse_receipt(text)

    # Assert
    assert result.flags == ()
    assert [(d.line_number, d.amount, d.linked_line) for d in result.deposits] == [
        (5, Decimal("0.10"), 4),
        (6, Decimal("0.05"), 4),
    ]
    assert [item.line_total for item in result.items] == [
        Decimal("4.00"),
        Decimal("2.00"),
    ]
    assert result.deposit_total == Decimal("0.15")


def test_deposit_without_preceding_item_has_empty_link() -> None:
    """A deposit before every item has no linked line."""
    # Arrange
    text = (
        "EXAMPLE MARKET\n2026-01-15\nDEPOSIT 0.10\nExample Soda 2.00\n"
        "SUBTOTAL 2.00\nTOTAL 2.10"
    )

    # Act
    result = parse_receipt(text)

    # Assert
    (deposit,) = result.deposits
    assert deposit.linked_line is None


def test_tax_fee_tip_deposit_and_discount_sums() -> None:
    """The result sums tax, fee, tip, deposit, and absolute discount lines."""
    # Arrange
    text = "\n".join(
        [
            "EXAMPLE MARKET",
            "2026-01-15",
            "Example Widget 10.00",
            "SAVINGS 1.00-",
            "DEPOSIT 0.20",
            "SUBTOTAL 9.00",
            "TAX 0.50",
            "BAG FEE 0.10",
            "DRIVER TIP 1.50",
            "TOTAL 11.30",
        ]
    )

    # Act
    result = parse_receipt(text)

    # Assert
    assert result.flags == ()
    assert (
        result.tax,
        result.fees,
        result.tips,
        result.deposit_total,
        result.discounts,
    ) == (
        Decimal("0.50"),
        Decimal("0.10"),
        Decimal("1.50"),
        Decimal("0.20"),
        Decimal("1.00"),
    )
    assert result.deposit_placement == "outside"


def test_merchant_param_header_and_missing() -> None:
    """The merchant param wins, then the header line; otherwise it is flagged."""
    # Arrange
    with_header = f"EXAMPLE MARKET\n2026-01-15\n{BODY}"
    without_header = f"2026-01-15\n{BODY}\nEXAMPLE FOOTER"

    # Act
    from_param = parse_receipt(with_header, merchant="  Example Shop  ")
    blank_param = parse_receipt(with_header, merchant="   ")
    missing = parse_receipt(without_header)

    # Assert
    assert from_param.merchant == "Example Shop"
    assert blank_param.merchant == "EXAMPLE MARKET"
    assert missing.merchant is None
    assert missing.flags == (ReceiptFlag.MERCHANT_MISSING,)


@pytest.mark.parametrize(
    ("date_line", "expected"),
    [
        ("2026-01-15", date(2026, 1, 15)),
        ("01/15/2026", date(2026, 1, 15)),
        ("01-15-2026", date(2026, 1, 15)),
        ("01/15/26", date(2026, 1, 15)),
        ("02/30/2026 03/01/2026", date(2026, 3, 1)),
        ("Visit 13/45/26\n2026-02-30\n2026-03-02", date(2026, 3, 2)),
    ],
)
def test_purchase_date_param_patterns_invalid_and_missing(
    date_line: str, expected: date
) -> None:
    """Each R7 pattern is read; invalid dates are skipped; the param wins."""
    # Arrange
    text = f"EXAMPLE MARKET\n{date_line}\n{BODY}"

    # Act
    from_text = parse_receipt(text)
    from_param = parse_receipt(text, purchase_date=date(2026, 2, 1))
    missing = parse_receipt(f"EXAMPLE MARKET\n{BODY}")

    # Assert
    assert from_text.purchase_date == expected
    assert from_param.purchase_date == date(2026, 2, 1)
    assert missing.purchase_date is None
    assert missing.flags == (ReceiptFlag.DATE_MISSING,)


def test_flags_are_reported_together() -> None:
    """Missing subtotal, merchant, and date are all reported at once."""
    # Arrange
    text = "Example Widget 4.00\nTOTAL 4.00"

    # Act
    result = parse_receipt(text)

    # Assert
    assert result.flags == (
        ReceiptFlag.SUBTOTAL_MISSING,
        ReceiptFlag.MERCHANT_MISSING,
        ReceiptFlag.DATE_MISSING,
    )
    assert result.stated_subtotal is None
    assert result.stated_total == Decimal("4.00")
