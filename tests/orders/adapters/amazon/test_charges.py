"""Tests of ``quicken_helper.orders.adapters.amazon.charges``."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from export_builders import history_file, order_row

from quicken_helper.orders.adapters.amazon.charges import (
    FLAG_UNSHIPPED_ITEMS,
    derive_charges,
)
from quicken_helper.orders.adapters.amazon.mapper import ItemDraft, map_order_history
from quicken_helper.orders.model import OrderCharge, OrderItem


def _item(
    row_number: int,
    total_owed: str,
    *,
    ship_date: date | None = None,
    tracking: str | None = None,
) -> ItemDraft:
    """Build an item draft with the fields charge derivation reads.

    Args:
        row_number: The spreadsheet row number.
        total_owed: The row's Total Owed.
        ship_date: The ship date or ``None``.
        tracking: The tracking token or ``None``.

    Returns:
        The draft.
    """
    item = OrderItem(
        description="Synthetic Widget",
        quantity=Decimal(1),
        unit_price=None,
        line_total=None,
        item_tax=None,
    )
    return ItemDraft(
        item=item,
        asin=f"B{row_number}",
        row_number=row_number,
        total_owed=Decimal(total_owed),
        ship_date=ship_date,
        tracking=tracking,
    )


def test_two_shipments_give_two_charges() -> None:
    """Rows of two tracking tokens give one charge each."""
    # Act
    result = derive_charges(
        [
            _item(2, "10.80", ship_date=date(2025, 3, 6), tracking="TRKA"),
            _item(3, "5.40", ship_date=date(2025, 3, 8), tracking="TRKB"),
        ]
    )

    # Assert
    assert result.charges == (
        OrderCharge(amount=Decimal("10.80"), charge_date=date(2025, 3, 6)),
        OrderCharge(amount=Decimal("5.40"), charge_date=date(2025, 3, 8)),
    )
    assert result.unshipped_items is False


def test_rows_sharing_a_key_are_summed() -> None:
    """Rows with one tracking token, or one ship date without a token, are summed."""
    # Act
    result = derive_charges(
        [
            _item(2, "10.80", ship_date=date(2025, 3, 6), tracking="TRKA"),
            _item(3, "1.20", ship_date=date(2025, 3, 6), tracking="TRKA"),
            _item(4, "2.00", ship_date=date(2025, 3, 9)),
            _item(5, "3.00", ship_date=date(2025, 3, 9)),
        ]
    )

    # Assert
    assert [charge.amount for charge in result.charges] == [
        Decimal("12.00"),
        Decimal("5.00"),
    ]


def test_unshipped_rows_give_flag_and_no_charge() -> None:
    """A row without tracking or ship date adds no charge and flags the order."""
    # Act
    result = derive_charges([_item(2, "10.80", tracking="TRKA"), _item(3, "4.00")])

    # Assert
    assert [charge.amount for charge in result.charges] == [Decimal("10.80")]
    assert result.charges[0].charge_date is None
    assert result.unshipped_items is True
    assert FLAG_UNSHIPPED_ITEMS == "unshipped_items"


def test_zero_sum_shipment_yields_no_charge() -> None:
    """A shipment whose Total Owed values sum to zero yields no charge."""
    # Act
    result = derive_charges(
        [
            _item(2, "5.00", tracking="TRKA"),
            _item(3, "-5.00", tracking="TRKA"),
            _item(4, "0.00", tracking="TRKB"),
        ]
    )

    # Assert
    assert result.charges == ()
    assert result.unshipped_items is False


def test_charge_date_is_earliest_ship_date_of_group() -> None:
    """A shipment's charge is dated by the earliest ship date of its rows."""
    # Act
    result = derive_charges(
        [
            _item(2, "1.00", ship_date=date(2025, 3, 9), tracking="TRKA"),
            _item(3, "1.00", ship_date=date(2025, 3, 7), tracking="TRKA"),
            _item(4, "1.00", tracking="TRKA"),
        ]
    )

    # Assert
    assert result.charges[0].charge_date == date(2025, 3, 7)


def test_sentinel_ship_fields_from_the_export() -> None:
    """Sentinel tracking falls back to the ship date; both sentinels mean unshipped."""
    # Arrange: the mapper turns sentinels into None before charge derivation.
    rows = [
        order_row(Carrier_Name_and_Tracking_Number="Not Available"),
        order_row(
            ASIN="B2",
            Ship_Date="Not Available",
            Carrier_Name_and_Tracking_Number="Not Available",
        ),
    ]
    draft = map_order_history([history_file(rows)]).drafts[0]

    # Act
    result = derive_charges(draft.items)

    # Assert
    assert result.charges == (
        OrderCharge(amount=Decimal("10.80"), charge_date=date(2025, 3, 6)),
    )
    assert result.unshipped_items is True


def test_amounts_are_quantized_half_even_after_summation() -> None:
    """The group sum is rounded to cents once, with banker's rounding."""
    # Act
    result = derive_charges(
        [
            _item(2, "1.0025", tracking="TRKA"),
            _item(3, "1.0025", tracking="TRKA"),
            _item(4, "2.015", tracking="TRKB"),
        ]
    )

    # Assert: the tie 2.005 rounds down to the even 2.00 (half-up would give
    # 2.01), and the tie 2.015 rounds up to the even 2.02; each row alone would
    # round to 1.00, so the rounding happens after summation.
    assert [charge.amount for charge in result.charges] == [
        Decimal("2.00"),
        Decimal("2.02"),
    ]
    assert all(charge.amount.as_tuple().exponent == -2 for charge in result.charges)


def test_charges_sorted_by_date_then_row_with_unknown_dates_last() -> None:
    """Charges are ordered by date, then first row, with undated ones last."""
    # Act
    result = derive_charges(
        [
            _item(2, "1.00", tracking="TRKA"),
            _item(3, "2.00", ship_date=date(2025, 3, 9), tracking="TRKB"),
            _item(4, "3.00", ship_date=date(2025, 3, 5), tracking="TRKC"),
            _item(5, "4.00", ship_date=date(2025, 3, 9), tracking="TRKD"),
        ]
    )

    # Assert
    assert [charge.amount for charge in result.charges] == [
        Decimal("3.00"),
        Decimal("2.00"),
        Decimal("4.00"),
        Decimal("1.00"),
    ]


def test_identical_input_gives_identical_output() -> None:
    """Deriving twice from the same rows gives equal results."""
    # Arrange
    items = [
        _item(2, "1.00", ship_date=date(2025, 3, 9), tracking="TRKA"),
        _item(3, "2.00", ship_date=date(2025, 3, 5)),
        _item(4, "3.00"),
    ]

    # Act
    first = derive_charges(items)
    second = derive_charges(list(items))

    # Assert
    assert first == second
