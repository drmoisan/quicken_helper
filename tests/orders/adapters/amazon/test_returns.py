"""Tests of ``quicken_helper.orders.adapters.amazon.returns``."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from export_builders import (
    ORDER_ONE,
    ORDER_THREE,
    ORDER_TWO,
    history_file,
    order_row,
    table_of,
)

from quicken_helper.orders.adapters.amazon.charges import FLAG_UNSHIPPED_ITEMS
from quicken_helper.orders.adapters.amazon.errors import (
    ExportOrderError,
    ExportValueError,
)
from quicken_helper.orders.adapters.amazon.mapper import OrderDraft, map_order_history
from quicken_helper.orders.adapters.amazon.returns import (
    FLAG_REFUND_UNLINKED,
    finalize_orders,
    link_returns,
)
from quicken_helper.orders.model import OrderRefund

RETURN_HEADER = ["Order ID", "ASIN", "Quantity", "Return Reason Code"]
REFUND_HEADER = ["Order ID", "ASIN", "Refund Amount", "Refund Date"]
REFUND_HEADER_NO_ASIN = ["Order ID", "Refund Amount"]


def _drafts(*rows: dict[str, str]) -> tuple[OrderDraft, ...]:
    """Map order-history rows to drafts.

    Args:
        *rows: The data rows.

    Returns:
        The drafts.
    """
    return map_order_history([history_file(rows)]).drafts


def _return(asin: str, quantity: str = "", order_id: str = ORDER_ONE) -> dict[str, str]:
    """Return one return-request row.

    Args:
        asin: The returned ASIN.
        quantity: The returned quantity text; empty means one unit.
        order_id: The order identifier.

    Returns:
        The row.
    """
    return {
        "Order ID": order_id,
        "ASIN": asin,
        "Quantity": quantity,
        "Return Reason Code": "SYNTH",
    }


def _refund(
    amount: str, asin: str = "", order_id: str = ORDER_ONE, refund_date: str = ""
) -> dict[str, str]:
    """Return one refund row.

    Args:
        amount: The refund amount text.
        asin: The ASIN, or empty.
        order_id: The order identifier.
        refund_date: The refund date text, or empty.

    Returns:
        The row.
    """
    return {
        "Order ID": order_id,
        "ASIN": asin,
        "Refund Amount": amount,
        "Refund Date": refund_date,
    }


def test_return_request_marks_matching_item() -> None:
    """A return row marks the item of its order and ASIN returned."""
    # Arrange
    drafts = _drafts(order_row(ASIN="B1"), order_row(ASIN="B2"))

    # Act
    result = finalize_orders(
        drafts, return_tables=[table_of(RETURN_HEADER, [_return("B2")])]
    )

    # Assert
    items = result.orders[0].order.items
    assert [item.returned for item in items] == [False, True]
    assert result.orphan_refund_count == 0


def test_duplicate_asin_marks_first_unmarked_lines_per_quantity() -> None:
    """Lines sharing an ASIN are marked in row order per returned quantity."""
    # Arrange: three one-unit lines of B1 and two return rows.
    drafts = _drafts(order_row(ASIN="B1"), order_row(ASIN="B1"), order_row(ASIN="B1"))
    returns = table_of(RETURN_HEADER, [_return("B1", "2"), _return("B1", "1")])
    single = table_of(RETURN_HEADER, [_return("B1")])

    # Act
    both = link_returns(drafts, return_tables=[returns])
    one = link_returns(drafts, return_tables=[single])

    # Assert
    assert both.links[ORDER_ONE].returned_positions == {0, 1, 2}
    assert one.links[ORDER_ONE].returned_positions == {0}


def test_multi_unit_line_covers_the_returned_quantity() -> None:
    """A two-unit line covers a two-unit return without marking the next line."""
    # Arrange
    drafts = _drafts(
        order_row(ASIN="B1", Quantity="2", Total_Owed="21.60"), order_row(ASIN="B1")
    )

    # Act
    result = link_returns(
        drafts, return_tables=[table_of(RETURN_HEADER, [_return("B1", "2")])]
    )

    # Assert
    assert result.links[ORDER_ONE].returned_positions == {0}


def test_return_without_asin_marks_nothing() -> None:
    """A return row without an ASIN cannot be matched and marks no item."""
    # Arrange
    drafts = _drafts(order_row())
    header = ["Order ID", "Product Name", "Return Reason"]
    rows = [{"Order ID": ORDER_ONE, "Product Name": "x", "Return Reason": "y"}]

    # Act
    result = link_returns(drafts, return_tables=[table_of(header, rows)])

    # Assert
    assert result.links[ORDER_ONE].returned_positions == set()
    assert result.orphan_refund_count == 0


def test_refund_linked_by_asin() -> None:
    """A refund with an ASIN links to the returned line of that ASIN."""
    # Arrange
    drafts = _drafts(order_row(ASIN="B1"), order_row(ASIN="B2"))
    returns = table_of(RETURN_HEADER, [_return("B1"), _return("B2")])
    refunds = table_of(
        REFUND_HEADER, [_refund("10.80", asin="B2", refund_date="2025-03-20T10:00:00Z")]
    )

    # Act
    result = finalize_orders(drafts, return_tables=[returns], refund_tables=[refunds])

    # Assert
    order = result.orders[0].order
    assert order.refunds == (
        OrderRefund(
            item_position=1, amount=Decimal("10.80"), refund_date=date(2025, 3, 20)
        ),
    )
    assert FLAG_REFUND_UNLINKED not in result.orders[0].flags


def test_refund_linked_to_the_single_returned_item() -> None:
    """A refund without an ASIN links to the order's only returned item."""
    # Arrange
    drafts = _drafts(order_row(ASIN="B1"), order_row(ASIN="B2"))
    returns = table_of(RETURN_HEADER, [_return("B2")])
    refunds = table_of(
        REFUND_HEADER_NO_ASIN, [{"Order ID": ORDER_ONE, "Refund Amount": "-5.00"}]
    )

    # Act
    result = finalize_orders(drafts, return_tables=[returns], refund_tables=[refunds])

    # Assert: the negative amount is stored by its magnitude.
    assert result.orders[0].order.refunds == (
        OrderRefund(item_position=1, amount=Decimal("5.00"), refund_date=None),
    )


def test_unlinked_refund_is_not_stored_and_flags_order() -> None:
    """A refund with no unique returned item is dropped and the order flagged."""
    # Arrange: two returned items and a refund without an ASIN; a second refund
    # names an ASIN that was not returned.
    drafts = _drafts(order_row(ASIN="B1"), order_row(ASIN="B2"), order_row(ASIN="B3"))
    returns = table_of(RETURN_HEADER, [_return("B1"), _return("B2")])
    no_asin = table_of(
        REFUND_HEADER_NO_ASIN, [{"Order ID": ORDER_ONE, "Refund Amount": "1.00"}]
    )
    wrong_asin = table_of(REFUND_HEADER, [_refund("1.00", asin="B3")])

    # Act
    result = finalize_orders(
        drafts, return_tables=[returns], refund_tables=[no_asin, wrong_asin]
    )

    # Assert
    assert result.orders[0].order.refunds == ()
    assert FLAG_REFUND_UNLINKED in result.orders[0].flags


def test_orphan_rows_are_counted_without_error() -> None:
    """Rows of unknown, wholly cancelled, or non-USD orders are orphans."""
    # Arrange: ORDER_TWO is wholly cancelled, ORDER_THREE is non-USD.
    drafts = _drafts(
        order_row(),
        order_row(Order_ID=ORDER_TWO, Order_Status="Cancelled"),
        order_row(Order_ID=ORDER_THREE, Currency="CAD"),
    )
    returns = table_of(
        RETURN_HEADER,
        [
            _return("B1", order_id=ORDER_TWO),
            _return("B1", order_id="111-1111111-1111111"),
        ],
    )
    refunds = table_of(REFUND_HEADER, [_refund("bad", order_id=ORDER_THREE)])

    # Act
    result = finalize_orders(drafts, return_tables=[returns], refund_tables=[refunds])

    # Assert: the unparsable amount of an orphan row is never read.
    assert result.orphan_refund_count == 3
    assert [final.order.order_id for final in result.orders] == [ORDER_ONE]


def test_refund_above_item_bound_raises_export_order_error() -> None:
    """Refunds above ``line_total + item_tax`` fail with check ``refund_item``."""
    # Arrange: the item bound is 10.00 + 0.80.
    drafts = _drafts(order_row(ASIN="B1"))
    returns = table_of(RETURN_HEADER, [_return("B1")])
    refunds = table_of(REFUND_HEADER, [_refund("10.81", asin="B1")])

    # Act
    with pytest.raises(ExportOrderError) as caught:
        finalize_orders(drafts, return_tables=[returns], refund_tables=[refunds])

    # Assert
    assert caught.value.check == "refund_item"
    assert caught.value.row_number == 2
    assert "10.81" not in str(caught.value)


def test_zero_refund_is_ignored() -> None:
    """A zero refund amount stores nothing and flags nothing."""
    # Arrange
    drafts = _drafts(order_row(ASIN="B1"))
    refunds = table_of(REFUND_HEADER, [_refund("0.00", asin="B1")])

    # Act
    result = finalize_orders(drafts, refund_tables=[refunds])

    # Assert
    assert result.orders[0].order.refunds == ()
    assert result.orders[0].flags == frozenset()


@pytest.mark.parametrize(
    ("row", "column"),
    [
        (_refund("Not Available", asin="B1"), "Refund Amount"),
        (_refund("ten", asin="B1"), "Refund Amount"),
        (_refund("1.00", asin="B1", refund_date="later"), "Refund Date"),
    ],
)
def test_bad_refund_cell_raises_value_error(row: dict[str, str], column: str) -> None:
    """An unreadable refund amount or date names the file, column, and row."""
    # Arrange
    drafts = _drafts(order_row(ASIN="B1"))
    returns = table_of(RETURN_HEADER, [_return("B1")])

    # Act
    with pytest.raises(ExportValueError) as caught:
        finalize_orders(
            drafts,
            return_tables=[returns],
            refund_tables=[table_of(REFUND_HEADER, [row])],
        )

    # Assert
    assert (caught.value.file_name, caught.value.column, caught.value.row_number) == (
        "Returns.csv",
        column,
        2,
    )


def test_bad_return_quantity_raises_value_error() -> None:
    """A return quantity that is not a positive integer is a value error."""
    # Arrange
    drafts = _drafts(order_row(ASIN="B1"))

    # Act
    with pytest.raises(ExportValueError) as caught:
        link_returns(
            drafts, return_tables=[table_of(RETURN_HEADER, [_return("B1", "0")])]
        )

    # Assert
    assert caught.value.column == "Quantity"


def test_refund_file_without_amount_column_links_nothing() -> None:
    """A refund entry lacking an amount column contributes nothing."""
    # Arrange
    drafts = _drafts(order_row())

    # Act
    result = link_returns(
        drafts, refund_tables=[table_of(["Order ID"], [{"Order ID": "unknown"}])]
    )

    # Assert
    assert result.orphan_refund_count == 0
    assert result.links[ORDER_ONE].refunds == []


def test_finalized_order_carries_charges_and_unshipped_flag() -> None:
    """Final orders carry derived charges and the unshipped flag."""
    # Arrange
    drafts = _drafts(
        order_row(),
        order_row(ASIN="B2", Ship_Date="", Carrier_Name_and_Tracking_Number=""),
    )

    # Act
    result = finalize_orders(drafts)

    # Assert
    final = result.orders[0]
    assert [charge.amount for charge in final.order.charges] == [Decimal("10.80")]
    assert FLAG_UNSHIPPED_ITEMS in final.flags
    assert final.order.charges_complete is False
