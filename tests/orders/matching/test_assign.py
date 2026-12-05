"""Tests of ``match_orders`` (matching rules 4 to 11)."""

from __future__ import annotations

import dataclasses
from datetime import date, timedelta
from decimal import Decimal

import pytest

from quicken_helper.orders.matching.assign import (
    MatchPair,
    MatchResult,
    PinnedPair,
    Rejection,
    ReviewItem,
    match_orders,
)
from quicken_helper.orders.matching.targets import TargetKind, TargetRef
from quicken_helper.orders.model import Order, OrderCharge
from quicken_helper.orders.transactions import SourceTransaction
from tests.orders.strategies import ORDER_DATE, RETAILER, matching_order, source_txn

SYNC_START = date(2025, 1, 1)
REFUND_DATE = date(2025, 3, 10)


def ref(
    order_id: str = "SYN-ORDER-0001", kind: TargetKind = "charge", position: int = 0
) -> TargetRef:
    """Return the target reference of the synthetic retailer."""
    return TargetRef(RETAILER, order_id, kind, position)


def run(
    orders: list[Order],
    txns: list[SourceTransaction],
    *,
    pinned: tuple[PinnedPair, ...] = (),
    rejections: tuple[Rejection, ...] = (),
) -> MatchResult:
    """Run ``match_orders`` with the fixed sync start."""
    return match_orders(
        orders, txns, sync_start=SYNC_START, pinned=pinned, rejections=rejections
    )


def charge_order(order_id: str = "SYN-ORDER-0001", *charges: str) -> Order:
    """Return an order dated ORDER_DATE with the given charges (20.00 by default)."""
    return matching_order(order_id, charges=charges or ("20.00",))


@pytest.mark.parametrize(
    ("offset", "pairs"), [(0, True), (5, True), (-1, False), (6, False)]
)
def test_charge_window_bounds(offset: int, pairs: bool) -> None:
    """A charge pairs on the order date through +5 days, not the day before or +6."""
    # Arrange
    txn = source_txn("-20.00", ORDER_DATE + timedelta(days=offset))

    # Act
    result = run([charge_order()], [txn])

    # Assert
    assert (result.pairs == (MatchPair(ref(), txn.key),)) is pairs


def test_charge_window_ignores_charge_date() -> None:
    """The window is anchored on the order date even when the charge date is later."""
    # Arrange
    late = ORDER_DATE + timedelta(days=7)
    order = dataclasses.replace(
        charge_order(),
        charges=(OrderCharge(amount=Decimal("20.00"), charge_date=late),),
    )
    on_order_date = source_txn("-20.00", ORDER_DATE)
    on_charge_date = source_txn("-20.00", late, payee="Synthetic Shop")

    # Act
    result = run([order], [on_order_date, on_charge_date])

    # Assert
    assert result.pairs == (MatchPair(ref(), on_order_date.key),)


@pytest.mark.parametrize(
    ("offset", "pairs"), [(0, True), (5, True), (-1, False), (6, False)]
)
def test_refund_window_bounds(offset: int, pairs: bool) -> None:
    """A refund pairs on its refund date through +5 days, not the day before or +6."""
    # Arrange
    order = matching_order(refunds=(("10.00", REFUND_DATE),))
    txn = source_txn("10.00", REFUND_DATE + timedelta(days=offset))

    # Act
    result = run([order], [txn])

    # Assert
    assert (result.pairs == (MatchPair(ref(kind="refund"), txn.key),)) is pairs


def test_refund_without_date_is_refund_date_unknown() -> None:
    """A refund without a date is reviewed as ``refund_date_unknown`` and not paired."""
    # Arrange
    order = matching_order(refunds=(("10.00", None),))

    # Act
    result = run([order], [source_txn("10.00", ORDER_DATE)])

    # Assert
    assert result.pairs == ()
    assert result.reviews == (
        ReviewItem(ref(kind="refund"), "refund_date_unknown", ()),
    )


def test_refund_does_not_pair_negative_transaction() -> None:
    """A refund does not pair a debit of its amount."""
    # Arrange
    order = matching_order(refunds=(("10.00", REFUND_DATE),))

    # Act
    result = run([order], [source_txn("-10.00", REFUND_DATE)])

    # Assert
    assert result.reviews == (ReviewItem(ref(kind="refund"), "no_candidate", ()),)


NON_CANDIDATES = {
    "amount_above": lambda: source_txn("-20.01"),
    "amount_below": lambda: source_txn("-19.99"),
    "transfer": lambda: source_txn("-20.00", is_transfer=True),
    "sentinel_date": lambda: source_txn("-20.00", None),
    "rejected": lambda: source_txn("-20.00"),
}


@pytest.mark.parametrize("case", list(NON_CANDIDATES))
def test_non_candidates(case: str) -> None:
    """Off-by-a-cent amounts, transfers, undated, and rejected pairs are not candidates."""
    # Arrange
    txn = NON_CANDIDATES[case]()
    rejections = (Rejection(ref(), txn.key),) if case == "rejected" else ()

    # Act
    result = run([charge_order()], [txn], rejections=rejections)

    # Assert
    assert result.pairs == ()
    assert result.reviews == (ReviewItem(ref(), "no_candidate", ()),)


def test_several_charges_pair_distinct_transactions() -> None:
    """Charges of 30.00 and 20.00 pair two distinct transactions."""
    # Arrange
    big = source_txn("-30.00")
    small = source_txn("-20.00")

    # Act
    result = run([charge_order("SYN-ORDER-0001", "30.00", "20.00")], [big, small])

    # Assert
    assert result.pairs == (
        MatchPair(ref(position=0), big.key),
        MatchPair(ref(position=1), small.key),
    )
    assert result.reviews == ()


def test_equal_amount_charges_of_one_order_are_ambiguous() -> None:
    """Two equal charges fitting two equal transactions are both ambiguous."""
    # Arrange
    first = source_txn("-20.00")
    second = source_txn("-20.00", payee="Synthetic Shop")
    keys = tuple(sorted([first.key, second.key]))

    # Act
    result = run([charge_order("SYN-ORDER-0001", "20.00", "20.00")], [first, second])

    # Assert
    assert result.pairs == ()
    assert result.reviews == (
        ReviewItem(ref(position=0), "ambiguous", keys),
        ReviewItem(ref(position=1), "ambiguous", keys),
    )


def test_shared_transaction_across_orders_is_ambiguous() -> None:
    """One transaction fitting targets of two orders makes both ambiguous."""
    # Arrange
    txn = source_txn("-20.00")

    # Act
    result = run(
        [charge_order("SYN-ORDER-0001"), charge_order("SYN-ORDER-0002")], [txn]
    )

    # Assert
    assert result.pairs == ()
    assert result.reviews == (
        ReviewItem(ref("SYN-ORDER-0001"), "ambiguous", (txn.key,)),
        ReviewItem(ref("SYN-ORDER-0002"), "ambiguous", (txn.key,)),
    )


def test_target_without_edge_is_no_candidate() -> None:
    """A charge with no transaction of its amount is ``no_candidate``."""
    # Act
    result = run([charge_order()], [source_txn("-30.00")])

    # Assert
    assert result.reviews == (ReviewItem(ref(), "no_candidate", ()),)


@pytest.mark.parametrize(
    ("amount", "offset", "pairs"),
    [("-40.00", 5, True), ("40.00", 0, False), ("-40.00", 6, False)],
)
def test_implied_target_pairs_by_charge_rules(
    amount: str, offset: int, pairs: bool
) -> None:
    """An implied target pairs a debit of its total within the charge window."""
    # Arrange
    txn = source_txn(amount, ORDER_DATE + timedelta(days=offset))

    # Act
    result = run([matching_order(total="40.00")], [txn])

    # Assert
    assert (result.pairs == (MatchPair(ref(kind="implied"), txn.key),)) is pairs


def test_pinned_target_and_key_are_removed() -> None:
    """A pinned target and key take no part; the other order loses its candidate."""
    # Arrange
    txn = source_txn("-20.00")
    pinned = (PinnedPair(ref("SYN-ORDER-0001"), txn.key),)

    # Act
    result = run(
        [charge_order("SYN-ORDER-0001"), charge_order("SYN-ORDER-0002")],
        [txn],
        pinned=pinned,
    )

    # Assert
    assert result.pairs == ()
    assert result.reviews == (ReviewItem(ref("SYN-ORDER-0002"), "no_candidate", ()),)


def test_result_sorted_with_sorted_candidate_keys() -> None:
    """Pairs, reviews, and candidate keys are sorted whatever the input order."""
    # Arrange
    orders = [
        charge_order("SYN-ORDER-0003", "30.00"),
        charge_order("SYN-ORDER-0002", "20.00"),
        charge_order("SYN-ORDER-0001", "20.00"),
    ]
    txns = [
        source_txn("-30.00"),
        source_txn("-20.00", payee="Synthetic Shop"),
        source_txn("-20.00"),
    ]

    # Act
    result = run(orders, txns)
    reversed_result = run(list(reversed(orders)), list(reversed(txns)))

    # Assert
    assert [p.target.order_id for p in result.pairs] == ["SYN-ORDER-0003"]
    assert [r.target.order_id for r in result.reviews] == [
        "SYN-ORDER-0001",
        "SYN-ORDER-0002",
    ]
    assert all(
        list(r.candidate_keys) == sorted(r.candidate_keys) for r in result.reviews
    )
    assert result == reversed_result


def test_order_dated_sync_start_is_matched() -> None:
    """An order dated on the sync start is matched (inclusive edge of rule 1)."""
    # Arrange
    order = matching_order(order_date=SYNC_START, charges=("20.00",))
    txn = source_txn("-20.00", SYNC_START)

    # Act
    result = run([order], [txn])

    # Assert
    assert result.pairs == (MatchPair(ref(), txn.key),)
    assert result.excluded_before_start_count == 0
