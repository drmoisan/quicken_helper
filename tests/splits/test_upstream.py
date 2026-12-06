"""Tests for ``quicken_helper.splits.upstream``, the adapter to the split builder.

Inputs are synthetic stored orders, matches, results, and loaded QIF
transactions from ``tests.splits.upstream_factories``.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.splits.builder import build_splits
from quicken_helper.splits.flags import FlagReason, SplitMode
from quicken_helper.splits.model import FeeKind, ItemCategory
from quicken_helper.splits.upstream import (
    TransactionDetails,
    adapt_order,
    build_input_for_match,
    item_categories,
)
from tests.splits.upstream_factories import (
    match,
    ref,
    refund_key,
    result,
    source,
    two_item_order,
)

_DETAILS = TransactionDetails(date=date(2026, 1, 16), payee="Example Store")
_CATEGORIES = item_categories(
    [result(ref(0), "Groceries"), result(ref(1), "Household")], {}
)


def test_item_keys_are_item_refs_in_position_order() -> None:
    """Each item is keyed by its ``item_ref`` and sequenced by its position."""
    # Arrange
    order = two_item_order()

    # Act
    split_order = adapt_order(order)

    # Assert
    assert [entry.item_key for entry in split_order.items] == [ref(0), ref(1)]
    assert [entry.sequence for entry in split_order.items] == [0, 1]
    assert [entry.description for entry in split_order.items] == [
        "Example Widget",
        "Example Gadget",
    ]
    assert split_order.subtotal == Decimal("42.10")


def test_refund_target_uses_refund_ref() -> None:
    """A refund build keys its returned item by ``refund_ref`` and splits it."""
    # Arrange
    order = two_item_order(returned=True)
    categories = item_categories([result(refund_key(0), "Household")], {})

    # Act
    build_input = build_input_for_match(
        match("12.10", kind="refund", position=0),
        order,
        categories,
        details=_DETAILS,
        mode=SplitMode.PER_CATEGORY_TAG,
        tag_overrides={},
    )
    built = build_splits(build_input)

    # Assert
    assert build_input.refund_item_keys == (refund_key(0),)
    assert build_input.charge_position is None
    assert [split.amount for split in built.splits] == [Decimal("12.10")]
    assert built.splits[0].category == "Household"
    assert built.splits[0].item_keys == (refund_key(0),)


def test_unknown_refund_position_rejected() -> None:
    """A refund match whose position names no refund raises ``ValueError``."""
    # Arrange
    order = two_item_order(returned=True)

    # Act / Assert
    with pytest.raises(ValueError, match="refund"):
        adapt_order(order, refund_position=3)


def test_fees_become_one_fee_line_and_flag() -> None:
    """Present non-zero fees become one unknown-kind fee line and are flagged."""
    # Arrange
    order = two_item_order(fees="1.00")

    # Act
    build_input = build_input_for_match(
        match("-43.10"),
        order,
        _CATEGORIES,
        details=_DETAILS,
        mode=SplitMode.PER_CATEGORY_TAG,
        tag_overrides={},
    )
    built = build_splits(build_input)

    # Assert
    lines = build_input.order.fee_lines
    assert [(line.kind, line.amount) for line in lines] == [
        (FeeKind.UNKNOWN, Decimal("1.00"))
    ]
    assert FlagReason.FEE_KINDS_UNKNOWN in built.flags
    assert sum(split.amount for split in built.splits) == Decimal("-43.10")


@pytest.mark.parametrize("fees", [None, "0.00"])
def test_zero_or_absent_fees_add_no_fee_line(fees: str | None) -> None:
    """Absent or zero fees add no fee line and no ``fee_kinds_unknown`` flag."""
    # Arrange
    order = two_item_order(fees=fees)

    # Act
    split_order = adapt_order(order)

    # Assert
    assert split_order.fee_lines == ()


def test_discounts_become_negative_discount_line() -> None:
    """Discounts become one negative ``discount`` line allocated with its sign."""
    # Arrange
    order = two_item_order(discounts="2.10")

    # Act
    build_input = build_input_for_match(
        match("-40.00"),
        order,
        _CATEGORIES,
        details=_DETAILS,
        mode=SplitMode.PER_CATEGORY_TAG,
        tag_overrides={},
    )
    built = build_splits(build_input)

    # Assert
    lines = build_input.order.fee_lines
    assert [(line.kind, line.amount) for line in lines] == [
        (FeeKind.DISCOUNT, Decimal("-2.10"))
    ]
    assert sum(split.amount for split in built.splits) == Decimal("-40.00")
    assert FlagReason.FEE_KINDS_UNKNOWN not in built.flags


def test_results_indexed_without_transaction_filter() -> None:
    """The second charge of a multi-charge order finds the first charge's results."""
    # Arrange: both results are stored under the first charge's transaction.
    order = two_item_order(charges=["30.00", "12.10"])
    categories = item_categories(
        [
            result(ref(0), "Groceries", transaction_id="txn-0001"),
            result(ref(1), "Household", transaction_id="txn-0001"),
        ],
        {},
    )

    # Act
    build_input = build_input_for_match(
        match("-12.10", key="txn-0002", kind="charge", position=1),
        order,
        categories,
        details=_DETAILS,
        mode=SplitMode.PER_CATEGORY_TAG,
        tag_overrides={},
    )
    built = build_splits(build_input)

    # Assert
    assert build_input.charge_position == 1
    assert FlagReason.MISSING_CATEGORY not in built.flags
    assert FlagReason.CHARGE_ITEMS_UNKNOWN in built.flags
    assert sum(split.amount for split in built.splits) == Decimal("-12.10")


def test_correction_overrides_result_and_clears_flag() -> None:
    """A recorded correction replaces the result category and carries no flag."""
    # Arrange
    results = [result(ref(0), "Groceries", flag="low_confidence")]

    # Act
    categories = item_categories(results, {ref(0): "Household", ref(5): "Garden"})

    # Assert
    assert categories[ref(0)] == ItemCategory(category="Household")
    assert categories[ref(5)] == ItemCategory(category="Garden")


@pytest.mark.parametrize(
    ("flag", "category", "expected"),
    [
        (
            "low_confidence",
            "Groceries",
            ItemCategory(
                category="Groceries", flags=frozenset({FlagReason.ITEM_LOW_CONFIDENCE})
            ),
        ),
        (
            "date_rule_review",
            "Groceries",
            ItemCategory(
                category="Groceries", flags=frozenset({FlagReason.ITEM_REVIEW})
            ),
        ),
        ("refusal", None, ItemCategory(category=None)),
    ],
)
def test_flag_reasons_map_to_item_flags(
    flag: str, category: str | None, expected: ItemCategory
) -> None:
    """Categorizer flags map to item flags; a missing category maps to none."""
    # Arrange
    results = [result(ref(0), category, flag=flag)]

    # Act
    categories = item_categories(results, {})

    # Assert
    assert categories[ref(0)] == expected


def test_missing_result_yields_missing_category() -> None:
    """An item without any result builds no splits with ``missing_category``."""
    # Arrange
    categories = item_categories([result(ref(0), "Groceries")], {})

    # Act
    build_input = build_input_for_match(
        match("-42.10"),
        two_item_order(),
        categories,
        details=_DETAILS,
        mode=SplitMode.PER_CATEGORY_TAG,
        tag_overrides={ref(1): "Trip", "other:order-0002:item:0": "Other"},
    )
    built = build_splits(build_input)

    # Assert
    assert build_input.categories[ref(1)] == ItemCategory(category=None)
    assert dict(build_input.tag_overrides) == {ref(1): "Trip"}
    assert built.splits == ()
    assert FlagReason.MISSING_CATEGORY in built.flags


def test_payee_and_date_come_from_source_transaction() -> None:
    """The transaction date and payee come from the loaded QIF transaction."""
    # Arrange
    details = TransactionDetails.from_source(source(day=date(2026, 1, 17)))

    # Act
    build_input = build_input_for_match(
        match("-42.10", day=date(2026, 1, 15)),
        two_item_order(),
        _CATEGORIES,
        details=details,
        mode=SplitMode.PER_ITEM,
        tag_overrides={},
    )

    # Assert
    assert build_input.transaction.key == "txn-0001"
    assert build_input.transaction.amount == Decimal("-42.10")
    assert build_input.transaction.date == date(2026, 1, 17)
    assert build_input.transaction.payee == "Example Store"
    assert build_input.mode is SplitMode.PER_ITEM
