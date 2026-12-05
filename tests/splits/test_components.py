"""Tests for ``quicken_helper.splits.components`` (SB4 to SB10)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.splits.components import allocate_components, line_cents
from quicken_helper.splits.flags import FlagReason, SplitMode
from quicken_helper.splits.model import (
    BuildInput,
    BuildResult,
    BuiltSplit,
    FeeKind,
    ItemCategory,
    SplitCharge,
    SplitFeeLine,
    SplitOrder,
    SplitOrderItem,
    SplitTransaction,
    ordered_flags,
)
from tests.splits.split_factories import fee, item, order


def test_item_keeps_line_total_and_listed_tax() -> None:
    """SB4: each item keeps its own line total and its listed tax."""
    result = allocate_components(
        order([item(1, "10.00", tax="0.70"), item(2, "5.00")], tax="0.70")
    )

    assert dict(result.item_cents) == {"item-1": 1070, "item-2": 500}
    assert result.flags == frozenset()


def test_residual_tax_uses_explicit_taxable_flag() -> None:
    """SB5: the residual tax goes only to items flagged taxable."""
    items = [item(1, "10.00", taxable=True), item(2, "30.00", taxable=False)]

    result = allocate_components(order(items, tax="1.00"))

    assert dict(result.item_cents) == {"item-1": 1100, "item-2": 3000}


def test_residual_tax_falls_back_to_listed_tax_items() -> None:
    """SB5: without taxable flags the residual goes to items with listed tax."""
    items = [
        item(1, "10.00", tax="0.50"),
        item(2, "30.00"),
        item(3, "20.00", tax="0.20"),
    ]

    result = allocate_components(order(items, tax="1.70"))

    assert dict(result.item_cents) == {"item-1": 1083, "item-2": 3000, "item-3": 2087}


def test_residual_tax_falls_back_to_all_items() -> None:
    """SB5: without flags or listed tax the residual goes to every item."""
    result = allocate_components(
        order([item(1, "10.00"), item(2, "30.00")], tax="1.00")
    )

    assert dict(result.item_cents) == {"item-1": 1025, "item-2": 3075}


def test_small_negative_residual_accepted() -> None:
    """SB5: a negative residual of at most one cent per taxable item is accepted."""
    items = [item(1, "10.00", tax="0.51"), item(2, "10.00", tax="0.50")]

    result = allocate_components(order(items, tax="1.00"))

    assert dict(result.item_cents) == {"item-1": 1050, "item-2": 1050}
    assert FlagReason.TAX_INCONSISTENT not in result.flags


def test_large_negative_residual_flags_tax_inconsistent() -> None:
    """SB5: a larger negative residual flags ``tax_inconsistent``."""
    items = [item(1, "10.00", tax="0.51"), item(2, "10.00", tax="0.50")]

    result = allocate_components(order(items, tax="0.98"))

    assert result.flags == frozenset({FlagReason.TAX_INCONSISTENT})


def test_fees_and_discounts_allocated_like_tax() -> None:
    """SB6: fees and discounts go over the taxable set by line total, with sign."""
    items = [
        item(1, "10.00", tax="0.10"),
        item(2, "30.00", tax="0.30"),
        item(3, "5.00"),
    ]
    lines = [fee(FeeKind.FEE, "4.00"), fee(FeeKind.DISCOUNT, "-2.00")]

    result = allocate_components(order(items, tax="0.40", fee_lines=lines))

    assert dict(result.item_cents) == {"item-1": 1060, "item-2": 3180, "item-3": 500}
    assert result.flags == frozenset()


def test_shipping_allocated_over_every_item() -> None:
    """SB7: shipping goes over every item, taxable or not, by line total."""
    items = [item(1, "10.00", tax="0.10"), item(2, "30.00")]

    result = allocate_components(order(items, tax="0.10", shipping="4.00"))

    assert dict(result.item_cents) == {"item-1": 1110, "item-2": 3300}


def test_linked_deposit_added_to_item() -> None:
    """SB8: a deposit linked to an item is added to that item only."""
    items = [item(1, "10.00"), item(2, "5.00")]
    lines = [fee(FeeKind.DEPOSIT, "0.10", item_key="item-2")]

    result = allocate_components(order(items, fee_lines=lines))

    assert dict(result.item_cents) == {"item-1": 1000, "item-2": 510}
    assert result.flags == frozenset()


def test_unlinked_deposit_allocated_like_fee_and_flagged() -> None:
    """SB8: an unlinked deposit is allocated like a fee and flagged."""
    lines = [fee(FeeKind.DEPOSIT, "0.40")]

    result = allocate_components(
        order([item(1, "10.00"), item(2, "30.00")], fee_lines=lines)
    )

    assert dict(result.item_cents) == {"item-1": 1010, "item-2": 3030}
    assert result.flags == frozenset({FlagReason.DEPOSIT_UNLINKED})


def test_unknown_fee_kinds_treated_as_fees_and_flagged() -> None:
    """SB10: a line of unknown kind is allocated like a fee and flagged."""
    lines = [fee(FeeKind.UNKNOWN, "2.00")]

    result = allocate_components(
        order([item(1, "10.00"), item(2, "30.00")], fee_lines=lines)
    )

    assert dict(result.item_cents) == {"item-1": 1050, "item-2": 3150}
    assert result.flags == frozenset({FlagReason.FEE_KINDS_UNKNOWN})


def test_tips_are_held_for_the_builder() -> None:
    """SB9: tip lines are summed and not allocated to items."""
    lines = [fee(FeeKind.TIP, "1.50"), fee(FeeKind.TIP, "0.50")]

    result = allocate_components(order([item(1, "10.00")], fee_lines=lines))

    assert result.tip_cents == 200
    assert dict(result.item_cents) == {"item-1": 1000}


def test_line_cents_rejects_omitted_line_total() -> None:
    """Allocation needs a line total for every item."""
    with pytest.raises(ValueError, match="line total"):
        line_cents(item(1, None))


@pytest.mark.parametrize(
    "build",
    [
        lambda: SplitTransaction(key="", amount=Decimal("-1.00")),
        lambda: SplitTransaction(key="txn-0001", amount=Decimal("NaN")),
        lambda: SplitOrderItem(
            item_key="", sequence=0, description="x", line_total=None
        ),
        lambda: SplitOrderItem(
            item_key="item-1", sequence=-1, description="x", line_total=None
        ),
        lambda: SplitOrderItem(
            item_key="item-1", sequence=0, description="x", line_total=Decimal("-1")
        ),
        lambda: SplitFeeLine(kind=FeeKind.FEE, amount=Decimal("1"), item_key="item-1"),
        lambda: SplitCharge(amount=Decimal("-1")),
        lambda: SplitCharge(amount=Decimal("1"), item_keys=()),
        lambda: SplitCharge(amount=Decimal("1"), item_keys=("a", "a")),
        lambda: ItemCategory(category=""),
        lambda: ItemCategory(
            category="Food", flags=frozenset({FlagReason.ZERO_AMOUNT})
        ),
        lambda: order([]),
        lambda: order([item(1, "1.00"), item(1, "2.00")]),
        lambda: order([item(1, "1.00")], total="NaN"),
        lambda: order([item(1, "1.00")], fee_lines=[fee(FeeKind.DEPOSIT, "1", "x")]),
        lambda: order(
            [item(1, "1.00")],
            charges=[SplitCharge(amount=Decimal("1"), item_keys=("x",))],
        ),
    ],
)
def test_model_rejects_invalid_values(build: object) -> None:
    """Every model type validates its invariants at construction."""
    assert callable(build)
    with pytest.raises(ValueError, match="."):
        build()


def test_order_without_identity_rejected() -> None:
    """An order needs a retailer and an order id."""
    with pytest.raises(ValueError, match="retailer"):
        SplitOrder(retailer="", order_id="order-0001", items=(item(1, "1.00"),))


def test_order_item_lookup_and_sorted_items() -> None:
    """``item`` finds an item by key and ``sorted_items`` orders by sequence."""
    split_order = order([item(2, "2.00"), item(1, "1.00")])

    assert split_order.item("item-2").sequence == 2
    assert [entry.item_key for entry in split_order.sorted_items()] == [
        "item-1",
        "item-2",
    ]
    with pytest.raises(KeyError):
        split_order.item("item-9")


def _transaction() -> SplitTransaction:
    """Return a synthetic transaction."""
    return SplitTransaction(
        key="txn-0001",
        amount=Decimal("-42.10"),
        date=date(2026, 1, 1),
        payee="Example Store",
    )


@pytest.mark.parametrize(
    ("charges", "charge_position", "refund_keys"),
    [
        ((), 0, None),
        (
            (SplitCharge(amount=Decimal("1")), SplitCharge(amount=Decimal("2"))),
            None,
            None,
        ),
        ((), 0, ("item-1",)),
        ((), None, ()),
        ((), None, ("item-9",)),
        ((), None, ("item-1", "item-1")),
    ],
)
def test_build_input_rejects_invalid_targets(
    charges: tuple[SplitCharge, ...],
    charge_position: int | None,
    refund_keys: tuple[str, ...] | None,
) -> None:
    """A build input validates its charge position and refund item keys."""
    split_order = order([item(1, "3.00")], charges=charges)

    with pytest.raises(ValueError, match="(?i)charge|refund"):
        BuildInput(
            transaction=_transaction(),
            order=split_order,
            categories={},
            mode=SplitMode.PER_ITEM,
            charge_position=charge_position,
            refund_item_keys=refund_keys,
        )


def test_build_result_rejects_unordered_flags_and_no_split_with_splits() -> None:
    """A result keeps flags ordered and never pairs a no-split reason with splits."""
    split = BuiltSplit(
        position=0, category="Food", tag="", memo="", amount=Decimal("-1.00"), items=()
    )
    with pytest.raises(ValueError, match="declaration order"):
        BuildResult(
            splits=(),
            flags=(FlagReason.ITEM_REVIEW, FlagReason.ORDER_UNRECONCILED),
            item_keys=(),
        )
    with pytest.raises(ValueError, match="no-split"):
        BuildResult(splits=(split,), flags=(FlagReason.ZERO_AMOUNT,), item_keys=())
    assert ordered_flags([FlagReason.ITEM_REVIEW, FlagReason.ZERO_AMOUNT]) == (
        FlagReason.ZERO_AMOUNT,
        FlagReason.ITEM_REVIEW,
    )
