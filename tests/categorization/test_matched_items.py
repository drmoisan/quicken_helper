"""Tests for ``quicken_helper.categorization.matched_items``.

The functions are pure, so every test builds orders, match rows, and
transactions in memory. Every value is synthetic.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from quicken_helper.categorization.matched_items import (
    item_ref,
    matched_items,
    pipeline_items,
    refund_ref,
)
from quicken_helper.orders.match_repository import MatchRow
from quicken_helper.orders.matching.targets import TargetKind, TargetRef
from quicken_helper.orders.model import Order, OrderCharge, OrderItem, OrderRefund
from tests.categorization.fakes import txn

RETAILER = "example-retailer"
ORDER_DATE = date(2025, 3, 4)


def order(
    order_id: str, descriptions: tuple[str, ...], refunds: tuple[int, ...] = ()
) -> Order:
    """Return a synthetic order with the named items and one refund per position."""
    # One item per description; amounts are omitted because they are not read.
    items = tuple(
        OrderItem(
            description=description,
            quantity=Decimal(1),
            unit_price=None,
            line_total=None,
            item_tax=None,
            returned=position in refunds,
        )
        for position, description in enumerate(descriptions)
    )
    return Order(
        retailer=RETAILER,
        order_id=order_id,
        order_date=ORDER_DATE,
        items=items,
        charges=(OrderCharge(amount=Decimal("10.00"), charge_date=None),),
        # One refund of 1.00 per returned item position.
        refunds=tuple(
            OrderRefund(
                item_position=position, amount=Decimal("1.00"), refund_date=None
            )
            for position in refunds
        ),
        subtotal=None,
        tax=None,
        shipping=None,
        fees=None,
        discounts=None,
        total=None,
        charges_complete=False,
    )


def match(order_id: str, kind: TargetKind, position: int, key: str) -> MatchRow:
    """Return a stored match of one target to the transaction ``key``."""
    return MatchRow(
        target=TargetRef(RETAILER, order_id, kind, position),
        transaction_key=key,
        account="Checking",
        transaction_date=ORDER_DATE,
        transaction_amount=Decimal("-10.00"),
        status="manual",
    )


def test_refs_have_the_stable_format() -> None:
    """Item and refund references name the retailer, the order, and the position."""
    # Arrange / Act
    item = item_ref(RETAILER, "SYN-ORDER-0001", 2)
    refund = refund_ref(RETAILER, "SYN-ORDER-0001", 0)

    # Assert
    assert item == "example-retailer:SYN-ORDER-0001:item:2"
    assert refund == "example-retailer:SYN-ORDER-0001:refund:0"


def test_items_belong_to_the_lowest_position_charge_transaction() -> None:
    """Every item of an order is assigned to its first matched charge target."""
    # Arrange
    orders = [order("SYN-ORDER-0001", ("Synthetic widget", "Synthetic gadget"))]
    matches = [
        match("SYN-ORDER-0001", "charge", 1, "key-later"),
        match("SYN-ORDER-0001", "charge", 0, "key-first"),
    ]

    # Act
    result = matched_items(orders, matches)

    # Assert
    # Compare the reference, description, and transaction of each item.
    assert [
        (item.candidate.item_ref, item.candidate.description, item.transaction_id)
        for item in result
    ] == [
        ("example-retailer:SYN-ORDER-0001:item:0", "Synthetic widget", "key-first"),
        ("example-retailer:SYN-ORDER-0001:item:1", "Synthetic gadget", "key-first"),
    ]
    assert result[0].candidate.merchant == RETAILER
    assert result[0].purchase_date == ORDER_DATE
    assert result[0].candidate.returned_item_ref is None


def test_implied_target_carries_the_items() -> None:
    """An order matched only through an implied target still lists its items."""
    # Arrange
    orders = [order("SYN-ORDER-0001", ("Synthetic widget",))]
    matches = [match("SYN-ORDER-0001", "implied", 0, "key-implied")]

    # Act
    result = matched_items(orders, matches)

    # Assert
    assert len(result) == 1
    assert result[0].transaction_id == "key-implied"


def test_refund_is_linked_to_its_returned_item_and_own_transaction() -> None:
    """A matched refund is one entry on the refund's transaction."""
    # Arrange
    orders = [
        order("SYN-ORDER-0001", ("Synthetic widget", "Synthetic gadget"), refunds=(1,))
    ]
    matches = [match("SYN-ORDER-0001", "refund", 0, "key-refund")]

    # Act
    result = matched_items(orders, matches)

    # Assert
    assert len(result) == 1
    refund = result[0]
    assert refund.candidate.item_ref == "example-retailer:SYN-ORDER-0001:refund:0"
    assert refund.candidate.description == "Synthetic gadget"
    assert (
        refund.candidate.returned_item_ref == "example-retailer:SYN-ORDER-0001:item:1"
    )
    assert refund.transaction_id == "key-refund"


def test_unmatched_order_and_stale_refund_match_contribute_nothing() -> None:
    """An order without a match and a refund position the order lacks are skipped."""
    # Arrange
    orders = [
        order("SYN-ORDER-0001", ("Synthetic widget",)),
        order("SYN-ORDER-0002", ("Synthetic gadget",)),
    ]
    matches = [
        match("SYN-ORDER-0002", "refund", 3, "key-stale"),
        match("SYN-ORDER-0003", "charge", 0, "key-no-order"),
    ]

    # Act
    result = matched_items(orders, matches)

    # Assert
    assert result == ()


def test_pipeline_items_keep_only_loaded_transactions() -> None:
    """An item whose transaction is not loaded is omitted; the rest keep order."""
    # Arrange
    orders = [
        order("SYN-ORDER-0001", ("Synthetic widget",)),
        order("SYN-ORDER-0002", ("Synthetic gadget",)),
    ]
    matches = [
        match("SYN-ORDER-0001", "charge", 0, "key-loaded"),
        match("SYN-ORDER-0002", "charge", 0, "key-missing"),
    ]
    transaction = txn()

    # Act
    result = pipeline_items(matched_items(orders, matches), {"key-loaded": transaction})

    # Assert
    assert len(result) == 1
    assert result[0].candidate.description == "Synthetic widget"
    assert result[0].transaction is transaction
    assert result[0].transaction_id == "key-loaded"
    assert result[0].purchase_date == ORDER_DATE
