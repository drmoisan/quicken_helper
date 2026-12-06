"""Unit tests for ``quicken_helper.splits.builder.build_splits`` (SB3 to SB19)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from quicken_helper.splits.builder import build_splits
from quicken_helper.splits.flags import NO_SPLIT_REASONS, FlagReason, SplitMode
from quicken_helper.splits.model import BuildInput, BuildResult, FeeKind
from tests.splits.split_factories import (
    build_input,
    categories,
    charge,
    fee,
    item,
    order,
)

_GROCERIES_HOUSEHOLD = categories(
    {
        "item-1": "Groceries",
        "item-2": "Household",
        "item-3": "Groceries",
        "item-4": "Groceries",
    },
    tags={"item-3": "Trip"},
)


def _summary(result: BuildResult) -> list[tuple[int, str, str, str, tuple[str, ...]]]:
    """Return (position, category, tag, amount, item keys) of each split."""
    # One tuple per split, so a test compares the whole output at once.
    return [
        (split.position, split.category, split.tag, str(split.amount), split.item_keys)
        for split in result.splits
    ]


def _four_item_input(mode: SplitMode) -> BuildInput:
    """Return a four-item purchase of 20.00 in the given mode."""
    split_order = order(
        [item(1, "10.00"), item(2, "5.00"), item(3, "2.00"), item(4, "3.00")],
        total="20.00",
    )
    return build_input("-20.00", split_order, _GROCERIES_HOUSEHOLD, mode=mode)


def test_per_category_tag_mode_groups_by_category_and_tag() -> None:
    """One split per (category, tag) group, ordered by the ordinal key (SB15)."""
    result = build_splits(_four_item_input(SplitMode.PER_CATEGORY_TAG))

    assert _summary(result) == [
        (0, "Groceries", "", "-13.00", ("item-1", "item-4")),
        (1, "Groceries", "Trip", "-2.00", ("item-3",)),
        (2, "Household", "", "-5.00", ("item-2",)),
    ]
    assert result.splits[0].memo == "Example Item 1; Example Item 4"
    assert result.flags == ()


def test_per_item_mode_one_split_per_item_in_sequence() -> None:
    """``per_item`` mode yields one split per item in order-line sequence (SB15)."""
    result = build_splits(_four_item_input(SplitMode.PER_ITEM))

    assert _summary(result) == [
        (0, "Groceries", "", "-10.00", ("item-1",)),
        (1, "Household", "", "-5.00", ("item-2",)),
        (2, "Groceries", "Trip", "-2.00", ("item-3",)),
        (3, "Groceries", "", "-3.00", ("item-4",)),
    ]
    assert [split.memo for split in result.splits][1] == "Example Item 2"


def test_zero_splits_dropped() -> None:
    """A zero split is dropped while its item stays in the item list (SB15)."""
    split_order = order([item(1, "10.00"), item(2, "0.00")], total="10.00")

    result = build_splits(build_input("-10.00", split_order, _GROCERIES_HOUSEHOLD))

    assert _summary(result) == [(0, "Groceries", "", "-10.00", ("item-1",))]
    assert result.item_keys == ("item-1", "item-2")
    assert result.item_amounts["item-2"] == Decimal("0.00")


def test_all_zero_flags_zero_amount() -> None:
    """When every split would be zero, ``zero_amount`` is flagged without splits."""
    split_order = order([item(1, "0.00"), item(2, "0.00")], total="0.00")

    result = build_splits(build_input("0.00", split_order, _GROCERIES_HOUSEHOLD))

    assert result.splits == ()
    assert result.flags == (FlagReason.ZERO_AMOUNT,)


def _tip_input(lines: list[str], tip: str, mode: SplitMode) -> BuildInput:
    """Return a purchase of the given line totals plus a tip line."""
    items = [item(index + 1, line) for index, line in enumerate(lines)]
    total = sum((Decimal(line) for line in lines), Decimal(tip))
    split_order = order(items, total=str(total), fee_lines=[fee(FeeKind.TIP, tip)])
    item_categories = categories(
        {"item-1": "Groceries", "item-2": "Household", "item-3": "Household"}
    )
    return build_input(f"-{total}", split_order, item_categories, mode=mode)


def test_tip_goes_to_largest_group() -> None:
    """The whole tip goes to the group with the largest pre-tip amount (SB9)."""
    result = build_splits(
        _tip_input(["10.00", "20.00"], "3.00", SplitMode.PER_CATEGORY_TAG)
    )

    assert _summary(result) == [
        (0, "Groceries", "", "-10.00", ("item-1",)),
        (1, "Household", "", "-23.00", ("item-2",)),
    ]


def test_tip_tie_uses_ordinal_smallest_key() -> None:
    """Equal pre-tip groups give the tip to the ordinal-smallest key (SB9)."""
    result = build_splits(
        _tip_input(["10.00", "10.00"], "1.00", SplitMode.PER_CATEGORY_TAG)
    )

    assert _summary(result)[0] == (0, "Groceries", "", "-11.00", ("item-1",))


def test_per_item_tip_goes_to_largest_item_in_group() -> None:
    """In ``per_item`` mode the tip goes to the largest item of the largest group."""
    result = build_splits(
        _tip_input(["4.00", "6.00", "8.00"], "1.00", SplitMode.PER_ITEM)
    )

    assert [str(split.amount) for split in result.splits] == ["-4.00", "-6.00", "-9.00"]


def test_category_field_too_long_flagged_untruncated() -> None:
    """A ``category/tag`` value over 40 characters is flagged, not truncated (SB17)."""
    category = "Household:Cleaning Supplies:Kitchen"
    split_order = order([item(1, "5.00")], total="5.00")
    item_categories = categories({"item-1": category}, tags={"item-1": "Weekend"})

    result = build_splits(build_input("-5.00", split_order, item_categories))

    assert result.flags == (FlagReason.CATEGORY_FIELD_TOO_LONG,)
    assert (result.splits[0].category, result.splits[0].tag) == (category, "Weekend")


def test_manual_tag_override_wins() -> None:
    """A manual tag override takes precedence over the result tag (SB19)."""
    split_order = order([item(3, "2.00")], total="2.00")

    result = build_splits(
        build_input(
            "-2.00", split_order, _GROCERIES_HOUSEHOLD, tag_overrides={"item-3": "Gift"}
        )
    )

    assert result.splits[0].tag == "Gift"


def test_result_tag_used_without_override() -> None:
    """Without an override, the tag of the (synthetic) result is used (SB19)."""
    split_order = order([item(3, "2.00")], total="2.00")

    result = build_splits(build_input("-2.00", split_order, _GROCERIES_HOUSEHOLD))

    assert result.splits[0].tag == "Trip"


def test_refund_splits_positive_and_exact() -> None:
    """A refund splits into the returned items' categories, positive and exact (SB14)."""
    split_order = order(
        [item(1, "10.00"), item(2, "30.00"), item(4, "5.00")], total="45.00"
    )

    result = build_splits(
        build_input(
            "8.00",
            split_order,
            _GROCERIES_HOUSEHOLD,
            refund_item_keys=["item-1", "item-2"],
        )
    )

    assert _summary(result) == [
        (0, "Groceries", "", "2.00", ("item-1",)),
        (1, "Household", "", "6.00", ("item-2",)),
    ]
    assert sum(split.amount for split in result.splits) == Decimal("8.00")


@pytest.mark.parametrize("mode", list(SplitMode))
def test_unlinked_charge_splits_sum_to_charge(mode: SplitMode) -> None:
    """An unlinked charge is allocated across the output units (SB13)."""
    split_order = order(
        [item(1, "10.00"), item(2, "30.00"), item(4, "5.00")],
        total="45.00",
        charges=[charge("15.00"), charge("30.00")],
    )

    result = build_splits(
        build_input(
            "-15.00", split_order, _GROCERIES_HOUSEHOLD, mode=mode, charge_position=0
        )
    )

    assert FlagReason.CHARGE_ITEMS_UNKNOWN in result.flags
    assert sum(split.amount for split in result.splits) == Decimal("-15.00")
    assert result.item_amounts == {
        "item-1": Decimal("-3.33"),
        "item-2": Decimal("-10.00"),
        "item-4": Decimal("-1.67"),
    }


def test_linked_charge_splits_sum_to_charge() -> None:
    """A linked charge builds splits of its sub-order only, summing to the charge."""
    split_order = order(
        [item(1, "10.00"), item(2, "30.00")],
        tax="2.00",
        shipping="4.00",
        total="46.00",
        charges=[charge("11.50", ["item-1"]), charge("34.50", ["item-2"])],
    )

    result = build_splits(
        build_input("-34.50", split_order, _GROCERIES_HOUSEHOLD, charge_position=1)
    )

    assert _summary(result) == [(0, "Household", "", "-34.50", ("item-2",))]
    assert result.item_keys == ("item-2",)


def _no_split_cases() -> dict[FlagReason, BuildInput]:
    """Return one triggering input per SB12 no-split reason."""
    two = [item(1, "10.00"), item(2, "20.00")]
    return {
        FlagReason.ORDER_UNRECONCILED: build_input(
            "-30.00", order(two, total="30.01"), _GROCERIES_HOUSEHOLD
        ),
        FlagReason.CHARGE_MISMATCH: build_input(
            "-29.99", order(two, total="30.00"), _GROCERIES_HOUSEHOLD
        ),
        FlagReason.MULTI_CHARGE_UNRECONCILED: build_input(
            "-10.00",
            order(two, total="30.00", charges=[charge("10.00"), charge("19.99")]),
            _GROCERIES_HOUSEHOLD,
            charge_position=0,
        ),
        FlagReason.TAX_INCONSISTENT: build_input(
            "-30.95",
            order(
                [item(1, "10.00", tax="0.50"), item(2, "20.00", tax="0.50")],
                tax="0.95",
                total="30.95",
            ),
            _GROCERIES_HOUSEHOLD,
        ),
        FlagReason.SUB_CENT_AMOUNT: build_input(
            "-30.00",
            order([item(1, "10.001"), item(2, "20.00")], total="30.00"),
            _GROCERIES_HOUSEHOLD,
        ),
        FlagReason.MISSING_CATEGORY: build_input(
            "-30.00", order(two, total="30.00"), categories({"item-1": "Groceries"})
        ),
        FlagReason.ZERO_AMOUNT: build_input(
            "0.00", order([item(1, "0.00")], total="0.00"), _GROCERIES_HOUSEHOLD
        ),
    }


@pytest.mark.parametrize("reason", sorted(NO_SPLIT_REASONS))
def test_every_no_split_reason_yields_no_splits(reason: FlagReason) -> None:
    """Each SB12 no-split reason is produced by its input and leaves no splits."""
    result = build_splits(_no_split_cases()[reason])

    assert reason in result.flags
    assert result.splits == ()
    assert not result.has_splits
    assert result.item_amounts == {}


def _flagged_input(flags: frozenset[FlagReason]) -> BuildInput:
    """Return a one-item purchase whose result carries the given item flags."""
    split_order = order([item(1, "5.00")], total="5.00")
    item_categories = categories({"item-1": "Groceries"}, flags={"item-1": flags})
    return build_input("-5.00", split_order, item_categories)


def test_item_low_confidence_flag_copied_from_result() -> None:
    """A low-confidence result flags the transaction and keeps the splits."""
    flags = frozenset({FlagReason.ITEM_LOW_CONFIDENCE})

    result = build_splits(_flagged_input(flags))

    assert result.flags == (FlagReason.ITEM_LOW_CONFIDENCE,)
    assert result.item_flags == {"item-1": flags}
    assert result.has_splits


def test_item_review_flag_copied_from_result() -> None:
    """A review result flags the transaction and keeps the splits."""
    flags = frozenset({FlagReason.ITEM_REVIEW})

    result = build_splits(_flagged_input(flags))

    assert result.flags == (FlagReason.ITEM_REVIEW,)
    assert result.item_flags == {"item-1": flags}
    assert result.has_splits


def test_unflagged_results_add_no_item_flags() -> None:
    """Unflagged results add no transaction or item flags."""
    result = build_splits(_flagged_input(frozenset()))

    assert result.flags == ()
    assert result.item_flags == {}


def test_no_split_result_keeps_copied_item_flags() -> None:
    """A no-split result still reports the copied item flags."""
    split_order = order([item(1, "5.00")], total="9.00")
    item_categories = categories(
        {"item-1": "Groceries"}, flags={"item-1": frozenset({FlagReason.ITEM_REVIEW})}
    )

    result = build_splits(build_input("-5.00", split_order, item_categories))

    assert result.flags == (FlagReason.ORDER_UNRECONCILED, FlagReason.ITEM_REVIEW)


def test_deposit_and_unknown_flags_keep_splits() -> None:
    """``deposit_unlinked`` and ``fee_kinds_unknown`` keep the built splits."""
    split_order = order(
        [item(1, "10.00")],
        total="10.30",
        fee_lines=[fee(FeeKind.DEPOSIT, "0.10"), fee(FeeKind.UNKNOWN, "0.20")],
    )

    result = build_splits(build_input("-10.30", split_order, _GROCERIES_HOUSEHOLD))

    assert result.flags == (FlagReason.DEPOSIT_UNLINKED, FlagReason.FEE_KINDS_UNKNOWN)
    assert str(result.splits[0].amount) == "-10.30"
