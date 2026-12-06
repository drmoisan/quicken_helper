"""Tests for ``quicken_helper.splits.reconcile`` (SB11, SB13, SB14).

The inputs are builder model objects, because the merged ``Order`` type rejects
an order that fails an evaluated invariant at construction.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from quicken_helper.splits.flags import FlagReason
from quicken_helper.splits.model import FeeKind, SplitCharge, SplitOrder
from quicken_helper.splits.reconcile import linked_sub_order, reconcile
from tests.splits.split_factories import (
    build_input,
    categories,
    charge,
    fee,
    item,
    order,
)

_TWO_ITEMS = [item(1, "10.00"), item(2, "20.00")]
_CATEGORIES = categories(
    {"item-1": "Groceries", "item-2": "Household", "item-3": "Toys"}
)


def _linked_order(first: str, second: str) -> SplitOrder:
    """Return a two-item order with tax and shipping and two linked charges."""
    return order(
        [item(1, "10.00"), item(2, "30.00")],
        tax="2.00",
        shipping="4.00",
        total="46.00",
        charges=[charge(first, ["item-1"]), charge(second, ["item-2"])],
    )


def test_omitted_tax_shipping_fees_discounts_count_as_zero() -> None:
    """Omitted tax, shipping, and fee lines count as zero (SB11)."""
    split_order = order(_TWO_ITEMS, subtotal="30.00", total="30.00")

    outcome = reconcile(build_input("-30.00", split_order, _CATEGORIES))

    assert not outcome.blocked
    assert outcome.order is split_order
    assert outcome.flags == frozenset()


def test_omitted_subtotal_uses_item_line_total_sum() -> None:
    """An omitted subtotal takes the sum of the item line totals (SB11)."""
    split_order = order(_TWO_ITEMS, tax="1.00", total="31.00")

    outcome = reconcile(build_input("-31.00", split_order, _CATEGORIES))

    assert not outcome.blocked


def test_omitted_line_total_flags_order_unreconciled() -> None:
    """An omitted item line total flags ``order_unreconciled`` (SB11)."""
    split_order = order([item(1, "10.00"), item(2, None)], total="30.00")

    outcome = reconcile(build_input("-30.00", split_order, _CATEGORIES))

    assert outcome.flags == frozenset({FlagReason.ORDER_UNRECONCILED})
    assert outcome.blocked


def test_omitted_total_flags_order_unreconciled() -> None:
    """An omitted order total flags ``order_unreconciled`` (SB11)."""
    outcome = reconcile(build_input("-30.00", order(_TWO_ITEMS), _CATEGORIES))

    assert outcome.flags == frozenset({FlagReason.ORDER_UNRECONCILED})


@pytest.mark.parametrize(
    ("subtotal", "total"), [(None, "30.01"), ("29.99", "29.99"), ("30.00", "29.99")]
)
def test_failed_equation_after_substitution_flags_order_unreconciled(
    subtotal: str | None, total: str
) -> None:
    """A failed SB11 equation, with zero tolerance, flags ``order_unreconciled``."""
    split_order = order(_TWO_ITEMS, subtotal=subtotal, total=total)

    outcome = reconcile(build_input(f"-{total}", split_order, _CATEGORIES))

    assert outcome.flags == frozenset({FlagReason.ORDER_UNRECONCILED})
    assert outcome.order is None


@pytest.mark.parametrize(
    ("amount", "charges"), [("-29.99", []), ("-30.00", [charge("29.99")])]
)
def test_single_charge_mismatch_flags_charge_mismatch(
    amount: str, charges: list[SplitCharge]
) -> None:
    """A single-charge transaction or charge that differs from the total is flagged."""
    split_order = order(_TWO_ITEMS, total="30.00", charges=charges)

    outcome = reconcile(build_input(amount, split_order, _CATEGORIES))

    assert outcome.flags == frozenset({FlagReason.CHARGE_MISMATCH})


def test_linked_charge_builds_exact_sub_order() -> None:
    """A charge linked to its items becomes a sub-order equal to the charge (SB13)."""
    split_order = _linked_order("11.50", "34.50")

    outcome = reconcile(
        build_input("-11.50", split_order, _CATEGORIES, charge_position=0)
    )

    assert outcome.flags == frozenset()
    sub_order = outcome.order
    assert sub_order is not None
    assert [entry.item_key for entry in sub_order.items] == ["item-1"]
    assert (sub_order.tax, sub_order.shipping, sub_order.total) == (
        Decimal("0.50"),
        Decimal("1.00"),
        Decimal("11.50"),
    )


@pytest.mark.parametrize(
    ("first", "second", "amount"),
    [
        ("11.40", "34.60", "-11.40"),
        ("11.50", "34.00", "-11.50"),
        ("11.50", "34.50", "-11.00"),
    ],
)
def test_linked_charge_mismatch_flags_multi_charge_unreconciled(
    first: str, second: str, amount: str
) -> None:
    """A sub-order, charge sum, or charge amount that differs is flagged (SB13)."""
    split_order = _linked_order(first, second)

    outcome = reconcile(
        build_input(amount, split_order, _CATEGORIES, charge_position=0)
    )

    assert outcome.flags == frozenset({FlagReason.MULTI_CHARGE_UNRECONCILED})


def test_unlinked_charges_flag_charge_items_unknown() -> None:
    """Unlinked charges supply the charge amount and flag ``charge_items_unknown``."""
    split_order = order(
        [item(1, "10.00"), item(2, "30.00")],
        total="40.00",
        charges=[charge("12.00"), charge("28.00")],
    )

    outcome = reconcile(
        build_input("-28.00", split_order, _CATEGORIES, charge_position=1)
    )

    assert outcome.flags == frozenset({FlagReason.CHARGE_ITEMS_UNKNOWN})
    assert not outcome.blocked
    assert outcome.order is split_order
    assert outcome.charge_cents == 2800


def test_refund_scope_uses_returned_items() -> None:
    """A refund allocates its amount as-is over the returned items (SB14)."""
    split_order = order(
        [item(1, "10.00"), item(2, "30.00"), item(3, "5.00")], total="45.00"
    )

    outcome = reconcile(
        build_input(
            "8.00", split_order, _CATEGORIES, refund_item_keys=["item-2", "item-1"]
        )
    )

    assert outcome.refund_item_cents == {"item-1": 200, "item-2": 600}
    assert outcome.order is None


def test_refund_item_without_line_total_flags_order_unreconciled() -> None:
    """A returned item without a line total cannot be allocated."""
    split_order = order([item(1, None)], total="45.00")

    outcome = reconcile(
        build_input("8.00", split_order, _CATEGORIES, refund_item_keys=["item-1"])
    )

    assert outcome.flags == frozenset({FlagReason.ORDER_UNRECONCILED})


def test_sub_order_carries_fee_lines_and_linked_deposits() -> None:
    """Fee lines are shared by base and linked deposits follow their item."""
    split_order = order(
        [item(1, "10.00"), item(2, "30.00")],
        total="41.20",
        fee_lines=[
            fee(FeeKind.FEE, "1.00"),
            fee(FeeKind.DEPOSIT, "0.10", "item-1"),
            fee(FeeKind.DEPOSIT, "0.10", "item-2"),
        ],
        charges=[charge("10.35", ["item-1"]), charge("30.85", ["item-2"])],
    )

    sub_order = linked_sub_order(split_order, split_order.charges[0])

    assert [(line.kind, line.amount) for line in sub_order.fee_lines] == [
        (FeeKind.FEE, Decimal("0.25")),
        (FeeKind.DEPOSIT, Decimal("0.10")),
    ]
    assert sub_order.total == Decimal("10.35")


def test_charge_linking_every_item_takes_every_amount() -> None:
    """A charge linked to every item receives every order-level amount whole."""
    split_order = order(
        [item(1, "0.00"), item(2, "0.00")],
        tax="1.00",
        total="1.00",
        charges=[charge("1.00", ["item-1", "item-2"]), charge("0.00", ["item-1"])],
    )

    sub_order = linked_sub_order(split_order, split_order.charges[0])

    assert sub_order.total == Decimal("1.00")


def test_sub_order_needs_linked_charge() -> None:
    """A charge without item links cannot form a sub-order."""
    split_order = order(_TWO_ITEMS, total="30.00")

    with pytest.raises(ValueError, match="linked"):
        linked_sub_order(split_order, charge("30.00"))
