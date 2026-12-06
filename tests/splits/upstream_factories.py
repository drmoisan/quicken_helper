"""Synthetic upstream objects for the split adapter and review service tests.

Every value is synthetic: retailer ``example``, order ``order-0001``,
transaction keys ``txn-000<n>``, payee ``Example Store``, items
``Example Widget`` and ``Example Gadget``.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from quicken_helper.categorization.records import ItemResult
from quicken_helper.orders.match_repository import MatchRow
from quicken_helper.orders.matching.targets import TargetKind, TargetRef
from quicken_helper.orders.model import Order, OrderCharge, OrderItem, OrderRefund
from quicken_helper.orders.transactions import SourceTransaction

RETAILER = "example"
ORDER_ID = "order-0001"
DEFINITION_VERSION = "definition-0001"


def ref(position: int) -> str:
    """Return the categorizer item reference of item ``position``."""
    return f"{RETAILER}:{ORDER_ID}:item:{position}"


def refund_key(position: int) -> str:
    """Return the categorizer refund reference of refund ``position``."""
    return f"{RETAILER}:{ORDER_ID}:refund:{position}"


def stored_item(
    description: str, line_total: str, *, returned: bool = False
) -> OrderItem:
    """Return a stored order item of quantity one."""
    return OrderItem(
        description=description,
        quantity=Decimal(1),
        unit_price=Decimal(line_total),
        line_total=Decimal(line_total),
        item_tax=None,
        returned=returned,
    )


def two_item_order(
    *,
    fees: str | None = None,
    discounts: str | None = None,
    charges: Sequence[str] = (),
    returned: bool = False,
) -> Order:
    """Return a stored order of 30.00 + 12.10 with optional fees and discounts.

    The total is the subtotal plus fees minus discounts; tax and shipping are
    zero. A ``returned`` order marks item 1 returned and refunds 12.10 for it.
    """
    subtotal = Decimal("42.10")
    fee_value = Decimal(fees) if fees is not None else None
    discount_value = Decimal(discounts) if discounts is not None else None
    total = subtotal + (fee_value or 0) - (discount_value or 0)
    return Order(
        retailer=RETAILER,
        order_id=ORDER_ID,
        order_date=date(2026, 1, 10),
        items=(
            stored_item("Example Widget", "30.00"),
            stored_item("Example Gadget", "12.10", returned=returned),
        ),
        charges=tuple(
            OrderCharge(amount=Decimal(amount), charge_date=None) for amount in charges
        ),
        refunds=(
            (OrderRefund(item_position=1, amount=Decimal("12.10"), refund_date=None),)
            if returned
            else ()
        ),
        subtotal=subtotal,
        tax=Decimal("0.00"),
        shipping=Decimal("0.00"),
        fees=fee_value,
        discounts=discount_value,
        total=total,
        charges_complete=bool(charges),
    )


def match(
    amount: str,
    *,
    key: str = "txn-0001",
    kind: TargetKind = "implied",
    position: int = 0,
    day: date | None = date(2026, 1, 15),
) -> MatchRow:
    """Return a stored match of the synthetic order's target to ``key``."""
    return MatchRow(
        target=TargetRef(
            retailer=RETAILER, order_id=ORDER_ID, kind=kind, position=position
        ),
        transaction_key=key,
        account="Example Card",
        transaction_date=day,
        transaction_amount=Decimal(amount),
        status="auto",
    )


def result(
    reference: str,
    category: str | None,
    *,
    flag: str | None = None,
    transaction_id: str = "txn-0001",
) -> ItemResult:
    """Return a stored categorization result of ``reference``."""
    return ItemResult(
        item_ref=reference,
        definition_version=DEFINITION_VERSION,
        run_id="run-0001",
        transaction_id=transaction_id,
        category=category,
        flag_reason=flag,
    )


def source(
    key: str = "txn-0001", *, day: date | None = date(2026, 1, 16)
) -> SourceTransaction:
    """Return a loaded QIF transaction of payee ``Example Store``."""
    return SourceTransaction(
        key=key,
        account="Example Card",
        account_type="CCard",
        date=day,
        amount=Decimal("-42.10"),
        payee="Example Store",
        check_number="",
        is_transfer=False,
    )
