"""Tests of receipt interpretations and reconciliation (rule R5)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from hypothesis import given, strategies as st

from quicken_helper.orders.adapters.receipts.lines import (
    LineKind,
    ReceiptLine,
    classify_lines,
    split_lines,
)
from quicken_helper.orders.adapters.receipts.reconcile import (
    INTERPRETATION_CAP,
    ReceiptFlag,
    enumerate_interpretations,
    interpretation_count,
    kind_sum,
    reconcile,
)


def classify(text: str) -> tuple[ReceiptLine, ...]:
    """Return the classified lines of a synthetic receipt text."""
    return classify_lines(split_lines(text))


STORY = (
    "EXAMPLE MARKET\n2026-01-15\nExample Widget 6 PK 4.00\nExample Soda 2.00\n"
    "2 @ 1.00\nBOTTLE DEP 0.10\nSUBTOTAL 6.00\nTAX 0.25\nTOTAL 6.35"
)


def test_kind_sum_rejects_money_line_without_amount() -> None:
    """A money-kind line without an amount is a programming error, not a zero."""
    # Arrange
    lines = (ReceiptLine(number=1, text="TAX", kind=LineKind.TAX, amount=None),)

    # Act / Assert
    with pytest.raises(ValueError, match="line 1 has no amount"):
        kind_sum(lines, LineKind.TAX)


def test_single_passing_interpretation_is_accepted() -> None:
    """The story receipt has one passing reading, with the soda count of 2."""
    # Arrange
    lines = classify(STORY)

    # Act
    result = reconcile(lines)

    # Assert
    assert result.flags == ()
    assert result.accepted is not None
    soda = result.accepted.items[1]
    assert (soda.description, soda.quantity, soda.unit_price, soda.line_total) == (
        "Example Soda",
        Decimal("2"),
        Decimal("1.00"),
        Decimal("2.00"),
    )
    assert result.accepted.items[0].quantity == Decimal("1")
    assert result.accepted.deposit_placement == "outside"


def test_total_off_by_one_cent_is_unreconciled() -> None:
    """A total that differs from the checks by 0.01 is flagged unreconciled."""
    # Arrange
    lines = classify(STORY.replace("TOTAL 6.35", "TOTAL 6.36"))

    # Act
    result = reconcile(lines)

    # Assert
    assert result.flags == (ReceiptFlag.UNRECONCILED,)
    assert result.accepted is None


def test_marker_fitting_above_and_below_is_ambiguous() -> None:
    """A standalone marker whose identity holds above and below is ambiguous."""
    # Arrange
    lines = classify(
        "EXAMPLE MARKET\nExample Soda 2.00\n2 @ 1.00\nExample Juice 2.00\n"
        "SUBTOTAL 4.00\nTOTAL 4.00"
    )

    # Act
    result = reconcile(lines)

    # Assert
    assert result.flags == (ReceiptFlag.AMBIGUOUS,)
    assert result.accepted is None


def test_equivalent_interpretations_are_accepted() -> None:
    """Two subtotal lines with the same value give agreeing readings."""
    # Arrange
    lines = classify(
        "EXAMPLE MARKET\nExample Widget 4.00\nSUBTOTAL 4.00\nSUBTOTAL 4.00\n"
        "TOTAL 4.00"
    )

    # Act
    interpretations = enumerate_interpretations(lines)
    result = reconcile(lines)

    # Assert
    assert interpretations is not None and len(interpretations) == 2
    assert result.flags == ()
    assert result.accepted is not None
    assert result.accepted.subtotal_line == 3


def test_missing_subtotal_and_missing_total_flags() -> None:
    """A missing subtotal or total line is flagged, and both are reported."""
    # Arrange
    no_subtotal = classify("Example Widget 4.00\nTOTAL 4.00")
    no_total = classify("Example Widget 4.00\nSUBTOTAL 4.00")
    neither = classify("Example Widget 4.00")

    # Act / Assert
    assert reconcile(no_subtotal).flags == (ReceiptFlag.SUBTOTAL_MISSING,)
    assert reconcile(no_total).flags == (ReceiptFlag.TOTAL_MISSING,)
    assert reconcile(neither).flags == (
        ReceiptFlag.SUBTOTAL_MISSING,
        ReceiptFlag.TOTAL_MISSING,
    )


def test_too_many_interpretations_flag_evaluates_none() -> None:
    """Nine discount-keyword lines give 512 combinations; none is evaluated."""
    # Arrange
    coupons = "\n".join(f"COUPON {index}.00" for index in range(1, 10))
    lines = classify(f"Example Widget 50.00\n{coupons}\nSUBTOTAL 5.00\nTOTAL 5.00")

    # Act
    count = interpretation_count(lines)
    interpretations = enumerate_interpretations(lines)
    result = reconcile(lines)

    # Assert
    assert count == 512 > INTERPRETATION_CAP
    assert interpretations is None
    assert result.flags == (ReceiptFlag.TOO_MANY_INTERPRETATIONS,)


def test_deposits_inside_or_outside_subtotal() -> None:
    """The accepted reading records whether deposits sit inside the subtotal."""
    # Arrange
    inside = classify(
        "Example Soda 2.00\nDEPOSIT 0.10\nSUBTOTAL 2.10\nTAX 0.20\nTOTAL 2.30"
    )
    outside = classify(
        "Example Soda 2.00\nDEPOSIT 0.10\nSUBTOTAL 2.00\nTAX 0.20\nTOTAL 2.30"
    )

    # Act
    inside_result = reconcile(inside)
    outside_result = reconcile(outside)

    # Assert
    assert inside_result.accepted is not None
    assert inside_result.accepted.deposit_placement == "inside"
    assert outside_result.accepted is not None
    assert outside_result.accepted.deposit_placement == "outside"


def test_discount_keyword_line_alternatives() -> None:
    """A non-negative discount-keyword line is read as a discount or an item."""
    # Arrange
    as_discount = classify(
        "Example Widget 4.00\nCOUPON 0.50\nSUBTOTAL 3.50\nTOTAL 3.50"
    )
    as_item = classify("Example Widget 4.00\nCOUPON 0.50\nSUBTOTAL 4.50\nTOTAL 4.50")

    # Act
    discount_result = reconcile(as_discount)
    item_result = reconcile(as_item)

    # Assert
    assert discount_result.accepted is not None
    assert discount_result.accepted.discount_lines == (2,)
    assert discount_result.accepted.discounts == Decimal("0.50")
    assert item_result.accepted is not None
    assert item_result.accepted.discount_lines == ()
    assert [item.line_number for item in item_result.accepted.items] == [1, 2]


def test_several_subtotal_or_total_lines_are_each_candidates() -> None:
    """With two subtotal or two total lines, the passing line is the stated one."""
    # Arrange
    receipts = {
        "first subtotal": (
            "Example Widget 4.00\nSUBTOTAL 4.00\nSUBTOTAL 9.00\nTOTAL 4.00",
            Decimal("4.00"),
            Decimal("4.00"),
        ),
        "second subtotal": (
            "Example Widget 4.00\nSUBTOTAL 9.00\nSUBTOTAL 4.00\nTOTAL 4.00",
            Decimal("4.00"),
            Decimal("4.00"),
        ),
        "first total": (
            "Example Widget 4.00\nSUBTOTAL 4.00\nTOTAL 4.25\nTAX 0.25\nTOTAL 9.99",
            Decimal("4.00"),
            Decimal("4.25"),
        ),
        "second total": (
            "Example Widget 4.00\nSUBTOTAL 4.00\nTAX 0.25\nTOTAL 9.99\nTOTAL 4.25",
            Decimal("4.00"),
            Decimal("4.25"),
        ),
    }

    # Act / Assert: each receipt is accepted with the passing line's amount.
    for name, (text, subtotal, total) in receipts.items():
        result = reconcile(classify(text))
        assert result.flags == (), name
        assert result.accepted is not None, name
        assert result.accepted.stated_subtotal == subtotal, name
        assert result.accepted.stated_total == total, name


@given(
    st.lists(st.integers(min_value=0, max_value=99_999), min_size=1, max_size=6),
    st.integers(min_value=0, max_value=9_999),
)
def test_accepted_interpretation_sums_equal_stated_values(
    item_cents: list[int], tax_cents: int
) -> None:
    """An accepted reading's item sums and charges equal the stated values."""
    # Arrange
    items = [Decimal(cents).scaleb(-2) for cents in item_cents]
    tax = Decimal(tax_cents).scaleb(-2)
    subtotal = sum(items, Decimal("0"))
    item_lines = "\n".join(
        f"Example Item {index} {amount:.2f}" for index, amount in enumerate(items)
    )
    lines = classify(
        f"{item_lines}\nSUBTOTAL {subtotal:.2f}\nTAX {tax:.2f}\n"
        f"TOTAL {subtotal + tax:.2f}"
    )

    # Act
    result = reconcile(lines)

    # Assert
    assert result.accepted is not None
    accepted = result.accepted
    assert sum(item.line_total for item in accepted.items) == accepted.stated_subtotal
    assert (
        accepted.stated_subtotal + kind_sum(lines, LineKind.TAX)
        == accepted.stated_total
    )
