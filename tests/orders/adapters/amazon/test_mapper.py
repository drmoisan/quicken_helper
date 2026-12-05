"""Tests of ``quicken_helper.orders.adapters.amazon.mapper``."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from export_builders import (
    HISTORY_FILE,
    ORDER_ONE,
    ORDER_TWO,
    history_file,
    order_row,
)

from quicken_helper.orders.adapters.amazon.columns import REQUIRED_COLUMNS
from quicken_helper.orders.adapters.amazon.errors import (
    ExportOrderError,
    ExportValueError,
)
from quicken_helper.orders.adapters.amazon.mapper import (
    FLAG_AMOUNT_RECONCILIATION,
    FLAG_PARTIAL_GIFT_PAYMENT,
    RETAILER,
    MappedExport,
    OrderDraft,
    build_order,
    map_order_history,
)
from quicken_helper.orders.model import Order

PLANTED_AMOUNT = "987654.31"


def _map(*rows: dict[str, str]) -> MappedExport:
    """Map rows of one order-history file.

    Args:
        *rows: The data rows.

    Returns:
        The mapped export.
    """
    return map_order_history([history_file(rows)])


def _only_draft(*rows: dict[str, str]) -> OrderDraft:
    """Map rows that form exactly one order and return its draft.

    Args:
        *rows: The data rows.

    Returns:
        The single draft.
    """
    mapped = _map(*rows)
    assert len(mapped.drafts) == 1
    return mapped.drafts[0]


def _only_order(*rows: dict[str, str]) -> Order:
    """Map and build exactly one order.

    Args:
        *rows: The data rows.

    Returns:
        The constructed order.
    """
    return build_order(_only_draft(*rows))


def test_line_total_is_quantity_times_unit_price_not_total_owed() -> None:
    """The line total is the pre-tax product, never the row's Total Owed."""
    # Arrange
    row = order_row(Quantity="3", Unit_Price="2.50", Unit_Price_Tax="0.20")
    row["Total Owed"] = "8.10"

    # Act
    order = _only_order(row)

    # Assert
    assert order.items[0].line_total == Decimal("7.50")
    assert order.items[0].quantity == Decimal(3)
    assert order.items[0].unit_price == Decimal("2.50")
    assert order.retailer == RETAILER
    assert order.order_id == ORDER_ONE


def test_item_tax_is_quantity_times_unit_price_tax() -> None:
    """The item tax is the per-unit tax times the quantity."""
    # Act
    order = _only_order(order_row(Quantity="4", Unit_Price_Tax="0.15"))

    # Assert
    assert order.items[0].item_tax == Decimal("0.60")


def test_reconciled_order_total_is_sum_of_total_owed() -> None:
    """A reconciling order keeps the summed Total Owed as its total."""
    # Arrange: two rows of 10.00 + 0.80 and shipping 1.00 on one row.
    first = order_row()
    second = order_row(ASIN="B000SYNTH2", Shipping_Charge="1.00", Total_Owed="11.80")

    # Act
    draft = _only_draft(first, second)
    order = build_order(draft)

    # Assert
    assert order.total == Decimal("22.60")
    assert order.subtotal == Decimal("20.00")
    assert order.tax == Decimal("1.60")
    assert order.shipping == Decimal("1.00")
    assert order.fees == Decimal("0")
    assert order.charges_complete is False
    assert FLAG_AMOUNT_RECONCILIATION not in draft.flags


def test_unreconciled_order_has_no_total_and_amount_reconciliation_flag() -> None:
    """An order whose equation fails has no total and is flagged."""
    # Act
    draft = _only_draft(order_row(Total_Owed="11.00"))
    order = build_order(draft)

    # Assert
    assert order.total is None
    assert FLAG_AMOUNT_RECONCILIATION in draft.flags
    assert "order_total" in order.unverified_checks


def test_sentinel_unit_price_leaves_line_total_and_subtotal_none() -> None:
    """A ``Not Available`` unit price leaves line total and subtotal unknown."""
    # Act
    draft = _only_draft(order_row(Unit_Price="Not Available"), order_row(ASIN="B2"))
    order = build_order(draft)

    # Assert
    assert order.items[0].unit_price is None
    assert order.items[0].line_total is None
    assert order.subtotal is None
    assert order.total is None
    assert FLAG_AMOUNT_RECONCILIATION in draft.flags


def test_sentinel_unit_price_tax_leaves_item_tax_and_tax_none() -> None:
    """A ``Not Available`` unit tax leaves item tax and order tax unknown."""
    # Act
    order = _only_order(order_row(Unit_Price_Tax="Not Available"))

    # Assert
    assert order.items[0].item_tax is None
    assert order.tax is None


def test_sub_cent_product_leaves_line_total_none() -> None:
    """A product that is not a whole number of cents is left unknown, not rounded."""
    # Act
    order = _only_order(order_row(Quantity="3", Unit_Price="0.333"))

    # Assert
    assert order.items[0].unit_price == Decimal("0.333")
    assert order.items[0].line_total is None
    assert order.subtotal is None


def test_discounts_use_absolute_total_discounts() -> None:
    """A negative, quote-wrapped discount counts by its magnitude."""
    # Arrange: 10.00 + 0.80 - 2.00 = 8.80.
    row = order_row(Total_Discounts="'-2.00'", Total_Owed="8.80")

    # Act
    draft = _only_draft(row)

    # Assert
    assert draft.discounts == Decimal("2.00")
    assert draft.total == Decimal("8.80")


def test_negative_unit_price_raises_export_order_error() -> None:
    """A negative unit price fails positivity and names file, row, and check."""
    # Arrange: the planted amounts must not appear in the error text.
    row = order_row(Unit_Price=f"-{PLANTED_AMOUNT}", Total_Owed=PLANTED_AMOUNT)
    draft = _only_draft(order_row(ASIN="B0"), row)

    # Act
    with pytest.raises(ExportOrderError) as caught:
        build_order(draft)

    # Assert
    assert caught.value.file_name == HISTORY_FILE
    assert caught.value.row_number == 2
    assert caught.value.check == "positivity"
    assert PLANTED_AMOUNT not in str(caught.value)


def test_cancelled_rows_are_excluded_and_counted() -> None:
    """Rows whose status contains ``cancel`` are dropped and counted."""
    # Arrange: a wholly cancelled order and a partly cancelled one.
    rows = [
        order_row(Order_ID=ORDER_TWO, Order_Status="Cancelled", Unit_Price="Bad"),
        order_row(ASIN="B1"),
        order_row(ASIN="B2", Order_Status="CANCELLATION requested"),
    ]

    # Act
    mapped = _map(*rows)

    # Assert
    assert mapped.cancelled_row_count == 2
    assert [draft.order_id for draft in mapped.drafts] == [ORDER_ONE]
    assert [item.asin for item in mapped.drafts[0].items] == ["B1"]


def test_non_usd_order_skipped_and_counted() -> None:
    """An order with any non-USD row is skipped unparsed and counted."""
    # Arrange: the EUR row carries a comma decimal that USD parsing would reject.
    rows = [
        order_row(Order_ID=ORDER_TWO, ASIN="B1"),
        order_row(Order_ID=ORDER_TWO, ASIN="B2", Currency="EUR", Unit_Price="9,99"),
        order_row(),
    ]

    # Act
    mapped = _map(*rows)

    # Assert
    assert mapped.skipped_non_usd_count == 1
    assert [draft.order_id for draft in mapped.drafts] == [ORDER_ONE]
    assert "EUR" not in repr(build_order(mapped.drafts[0]))


def test_order_date_is_earliest_row_date() -> None:
    """The order date is the earliest UTC date of the order's rows."""
    # Arrange
    rows = [
        order_row(Order_Date="2025-03-07T10:00:00Z"),
        order_row(ASIN="B2", Order_Date="2025-03-05T23:30:00-05:00"),
        order_row(ASIN="B3", Order_Date="2025-03-09T00:00:00Z"),
    ]

    # Act
    order = _only_order(*rows)

    # Assert
    assert order.order_date == date(2025, 3, 6)


def test_rows_grouped_by_order_id_across_files() -> None:
    """Rows of one order in two order-history files form one order."""
    # Arrange
    first = history_file([order_row(ASIN="B1")], file_name="Retail.OrderHistory.1.csv")
    second = history_file(
        [order_row(ASIN="B2"), order_row(Order_ID=ORDER_TWO)],
        file_name="Retail.OrderHistory.2.csv",
    )

    # Act
    mapped = map_order_history([first, second])

    # Assert
    assert [draft.order_id for draft in mapped.drafts] == [ORDER_ONE, ORDER_TWO]
    assert [item.asin for item in mapped.drafts[0].items] == ["B1", "B2"]
    assert mapped.drafts[0].file_name == "Retail.OrderHistory.1.csv"
    assert len(build_order(mapped.drafts[0]).items) == 2


def test_sentinel_product_name_raises_export_value_error() -> None:
    """A ``Not Available`` product name is a value error naming the cell."""
    # Act
    with pytest.raises(ExportValueError) as caught:
        _map(order_row(), order_row(ASIN="B2", Product_Name="Not Available"))

    # Assert
    assert caught.value.file_name == HISTORY_FILE
    assert caught.value.column == "Product Name"
    assert caught.value.row_number == 3
    assert "Not Available" not in caught.value.detail


def test_sentinel_shipping_charge_counts_as_zero() -> None:
    """Missing and ``Not Available`` shipping values both add zero."""
    # Act
    draft = _only_draft(
        order_row(Shipping_Charge=""),
        order_row(ASIN="B2", Shipping_Charge="Not Available"),
    )

    # Assert
    assert draft.shipping == Decimal("0")
    assert draft.total == Decimal("21.60")


def test_gift_payment_adds_partial_gift_payment_flag() -> None:
    """A gift or promotional label flags the order; a card label does not."""
    # Act
    gift = _only_draft(
        order_row(Payment_Instrument_Type="Synthetic Card"),
        order_row(ASIN="B2", Payment_Instrument_Type="Gift Certificate/Card"),
    )
    promo = _only_draft(order_row(Payment_Instrument_Type="Promotional Balance"))
    card = _only_draft(order_row(Payment_Instrument_Type="Synthetic Card"))

    # Assert
    assert FLAG_PARTIAL_GIFT_PAYMENT in gift.flags
    assert FLAG_PARTIAL_GIFT_PAYMENT in promo.flags
    assert FLAG_PARTIAL_GIFT_PAYMENT not in card.flags
    assert "Gift Certificate" not in repr(gift)
    assert "Gift Certificate" not in repr(build_order(gift))


def test_no_mapped_object_holds_a_payment_or_address_value() -> None:
    """Payment labels and address columns appear in no draft or order."""
    # Arrange
    header = [*REQUIRED_COLUMNS, "Shipping Address", "Billing Address"]
    row = order_row(Payment_Instrument_Type="SYNTHBRAND - PAYLABEL")
    row["Shipping Address"] = "SYNTHADDRESSONE"
    row["Billing Address"] = "SYNTHADDRESSTWO"

    # Act
    mapped = map_order_history([history_file([row], header=header)])
    text = repr(mapped) + repr(build_order(mapped.drafts[0]))

    # Assert
    assert "PAYLABEL" not in text
    assert "SYNTHADDRESS" not in text


def test_alias_columns_are_read() -> None:
    """``Original Quantity`` and ``Total Amount`` feed quantity and total."""
    # Arrange
    header = [
        {"Quantity": "Original Quantity", "Total Owed": "Total Amount"}.get(name, name)
        for name in REQUIRED_COLUMNS
    ]
    row = order_row(Quantity="2", Total_Owed="21.60")
    row["Original Quantity"] = row.pop("Quantity")
    row["Total Amount"] = row.pop("Total Owed")

    # Act
    mapped = map_order_history([history_file([row], header=header)])

    # Assert
    assert mapped.drafts[0].items[0].item.quantity == Decimal(2)
    assert mapped.drafts[0].total == Decimal("21.60")


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("Quantity", "1.5"),
        ("Unit Price", "ten"),
        ("Total Owed", "Not Available"),
        ("Total Discounts", "Not Available"),
        ("Shipping Charge", "free"),
        ("Order Date", "Not Available"),
        ("Ship Date", "soon"),
        ("Order ID", " "),
    ],
)
def test_bad_cell_raises_value_error_naming_the_column(column: str, value: str) -> None:
    """Each unparsable required cell raises a value error naming its column."""
    # Arrange
    row = order_row()
    row[column] = value

    # Act
    with pytest.raises(ExportValueError) as caught:
        _map(row)

    # Assert
    assert caught.value.column == column
    assert caught.value.row_number == 2


def test_ship_fields_are_kept_on_the_draft_only() -> None:
    """Ship date and tracking are read into the draft; sentinels become ``None``."""
    # Act
    draft = _only_draft(
        order_row(),
        order_row(
            ASIN="B2", Ship_Date="Not Available", Carrier_Name_and_Tracking_Number=""
        ),
    )

    # Assert
    assert draft.items[0].ship_date == date(2025, 3, 6)
    assert draft.items[0].tracking == "SYNTHCARRIER(TRKA)"
    assert draft.items[1].ship_date is None
    assert draft.items[1].tracking is None
    assert draft.items[0].total_owed == Decimal("10.80")
