"""Builders and Hypothesis strategies of the matching tests.

``tests/orders/strategies.py`` re-exports every public name of this module, so
tests import them from ``strategies`` (or ``tests.orders.strategies``). The
module is separate only to keep each test-support file below 500 lines.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from hypothesis import strategies as st

from quicken_helper.orders.matching.assign import PinnedPair, Rejection
from quicken_helper.orders.matching.targets import order_targets
from quicken_helper.orders.model import Order, OrderCharge, OrderItem, OrderRefund
from quicken_helper.orders.transactions import SourceTransaction, transaction_key

__all__ = ["MatchScenario", "match_scenarios", "matching_order", "source_txn"]

_RETAILER = "example-retailer"
_ORDER_ID = "SYN-ORDER-0001"
_ORDER_DATE = date(2025, 3, 4)

SCENARIO_SYNC_START = date(2025, 1, 10)
SCENARIO_AMOUNTS = ("10.00", "20.00", "30.00")
_ORDER_FIRST_DAY = date(2025, 1, 5)


def _returned_item() -> OrderItem:
    """Return a returned item whose line amounts are omitted.

    Returns:
        The item; a refund against it has an unverified bound.
    """
    return OrderItem(
        description="Synthetic widget",
        quantity=Decimal("1"),
        unit_price=None,
        line_total=None,
        item_tax=None,
        returned=True,
    )


def matching_order(
    order_id: str = _ORDER_ID,
    *,
    order_date: date = _ORDER_DATE,
    charges: tuple[str, ...] = (),
    refunds: tuple[tuple[str, date | None], ...] = (),
    total: str | None = None,
    retailer: str = _RETAILER,
) -> Order:
    """Return an order for matching tests with only the matching-relevant fields.

    Each refund gets its own returned item with omitted line amounts, so the
    refund bound is unverified; totals other than ``total`` are omitted and the
    charge list is incomplete, so no total check can fail.

    Args:
        order_id: Order identifier.
        order_date: Order date.
        charges: Charge amounts as decimal text.
        refunds: (amount text, refund date) pairs.
        total: Order total as decimal text, or ``None``.
        retailer: Retailer identifier.

    Returns:
        The constructed order.
    """
    return Order(
        retailer=retailer,
        order_id=order_id,
        order_date=order_date,
        # One returned item per refund keeps every refund position valid.
        items=tuple(_returned_item() for _ in refunds),
        charges=tuple(
            OrderCharge(amount=Decimal(text), charge_date=None) for text in charges
        ),
        # Refund ``position`` targets the item of the same index.
        refunds=tuple(
            OrderRefund(item_position=position, amount=Decimal(text), refund_date=when)
            for position, (text, when) in enumerate(refunds)
        ),
        subtotal=None,
        tax=None,
        shipping=None,
        fees=None,
        discounts=None,
        total=None if total is None else Decimal(total),
        charges_complete=False,
    )


def source_txn(
    amount: str,
    txn_date: date | None = _ORDER_DATE,
    *,
    payee: str = "Synthetic Store",
    is_transfer: bool = False,
    account: str = "Checking",
    account_type: str = "Bank",
    ordinal: int = 0,
) -> SourceTransaction:
    """Return a loaded transaction whose key is derived from its fields.

    Args:
        amount: Signed amount as decimal text.
        txn_date: Transaction date or ``None``.
        payee: Payee text; vary it to obtain distinct keys.
        is_transfer: Transfer flag.
        account: Account name.
        account_type: Account type.
        ordinal: Occurrence ordinal.

    Returns:
        The transaction.
    """
    value = Decimal(amount)
    return SourceTransaction(
        key=transaction_key(account, account_type, txn_date, value, payee, "", ordinal),
        account=account,
        account_type=account_type,
        date=txn_date,
        amount=value,
        payee=payee,
        check_number="",
        is_transfer=is_transfer,
    )


@dataclass(frozen=True, kw_only=True)
class MatchScenario:
    """One generated input of ``match_orders``.

    Attributes:
        orders: The orders.
        transactions: The transactions (distinct keys).
        sync_start: The sync start date (always 2025-01-10).
        pinned: Pinned pairs; each target and each key occurs at most once.
        rejections: Rejected (target, key) pairs.
    """

    orders: tuple[Order, ...]
    transactions: tuple[SourceTransaction, ...]
    sync_start: date
    pinned: tuple[PinnedPair, ...]
    rejections: tuple[Rejection, ...]


def _days(first: date, count: int) -> st.SearchStrategy[date]:
    """Return a strategy of the ``count`` consecutive days from ``first``.

    Args:
        first: The first day.
        count: The number of days.

    Returns:
        The strategy.
    """
    return st.integers(0, count - 1).map(lambda offset: first + timedelta(days=offset))


@st.composite
def _scenario_order(draw: st.DrawFn, index: int) -> Order:
    """Draw one scenario order with id ``SYN-ORDER-<index>``.

    Each order has one returned item with omitted line amounts, so every drawn
    combination of charges, refund, and total constructs.

    Args:
        draw: The Hypothesis draw function.
        index: The order index, which makes the id distinct.

    Returns:
        The order.
    """
    amounts = st.sampled_from(SCENARIO_AMOUNTS)
    order_dates = _days(_ORDER_FIRST_DAY, 16)
    charges = draw(st.lists(amounts, max_size=2))
    refund_dates = st.one_of(st.none(), order_dates)
    refunds = draw(st.lists(st.tuples(amounts, refund_dates), max_size=1))
    total = draw(st.one_of(st.none(), amounts))
    return Order(
        retailer=_RETAILER,
        order_id=f"SYN-ORDER-{index:04d}",
        order_date=draw(order_dates),
        items=(_returned_item(),),
        charges=tuple(
            OrderCharge(amount=Decimal(a), charge_date=None) for a in charges
        ),
        # The single refund, when drawn, refunds item 0.
        refunds=tuple(
            OrderRefund(item_position=0, amount=Decimal(a), refund_date=when)
            for a, when in refunds
        ),
        subtotal=None,
        tax=None,
        shipping=None,
        fees=None,
        discounts=None,
        total=None if total is None else Decimal(total),
        charges_complete=False,
    )


@st.composite
def _scenario_transaction(draw: st.DrawFn, ordinal: int) -> SourceTransaction:
    """Draw one scenario transaction; ``ordinal`` keeps its key distinct.

    Args:
        draw: The Hypothesis draw function.
        ordinal: The transaction index, used as the key ordinal.

    Returns:
        The transaction.
    """
    magnitude = draw(st.sampled_from(SCENARIO_AMOUNTS))
    amount = magnitude if draw(st.booleans()) else f"-{magnitude}"
    txn_date = draw(st.one_of(st.none(), _days(_ORDER_FIRST_DAY, 27)))
    return source_txn(
        amount, txn_date, is_transfer=draw(st.booleans()), ordinal=ordinal
    )


@st.composite
def match_scenarios(draw: st.DrawFn) -> MatchScenario:
    """Draw a matching scenario per the [P3-T1] strategy contract.

    One to four orders dated 2025-01-05 to 2025-01-20, zero to six
    transactions dated 2025-01-05 to 2025-01-31 or undated, pinned pairs drawn
    as a partial one-to-one assignment of targets to keys, and rejections drawn
    as a subset of every (target, key) combination.

    Args:
        draw: The Hypothesis draw function.

    Returns:
        The scenario.
    """
    order_count = draw(st.integers(1, 4))
    # Index-based ids keep the order ids distinct.
    orders = tuple(draw(_scenario_order(index)) for index in range(order_count))
    txn_count = draw(st.integers(0, 6))
    # Index-based ordinals keep the transaction keys distinct.
    transactions = tuple(draw(_scenario_transaction(i)) for i in range(txn_count))
    # Every target of every order, including pre-start orders.
    refs = [target.ref for order in orders for target in order_targets(order)]
    keys = [txn.key for txn in transactions]
    shuffled_refs = draw(st.permutations(refs))
    shuffled_keys = draw(st.permutations(keys))
    pin_count = draw(st.integers(0, min(len(refs), len(keys))))
    # Zip the shuffled lists so each target and each key is pinned at most once.
    pinned = tuple(
        PinnedPair(ref, key)
        for ref, key in zip(
            shuffled_refs[:pin_count], shuffled_keys[:pin_count], strict=True
        )
    )
    combos = [(ref, key) for ref in refs for key in keys]
    rejected = draw(st.lists(st.sampled_from(combos), unique=True)) if combos else []
    return MatchScenario(
        orders=orders,
        transactions=transactions,
        sync_start=SCENARIO_SYNC_START,
        pinned=pinned,
        rejections=tuple(Rejection(ref, key) for ref, key in rejected),
    )
