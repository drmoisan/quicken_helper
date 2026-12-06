"""Tests of lossless receipt lines and line kinds (rules R1 and R3)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from hypothesis import given, strategies as st

from quicken_helper.orders.adapters.receipts.lines import (
    LineKind,
    classify_lines,
    normalize_newlines,
    split_lines,
)


def test_normalize_newlines_replaces_crlf_and_lone_cr_only() -> None:
    """CRLF and lone CR become LF; every other character is unchanged."""
    # Arrange
    other_whitespace = "\tA  \x0cB\x0bC D "

    # Act / Assert
    assert normalize_newlines("A\r\nB") == "A\nB"
    assert normalize_newlines("A\rB") == "A\nB"
    assert normalize_newlines("A\r\n\rB") == "A\n\nB"
    assert normalize_newlines("A\n\nB") == "A\n\nB"
    assert normalize_newlines(other_whitespace) == other_whitespace
    lines = split_lines(other_whitespace)
    assert len(lines) == 1
    assert lines[0].text == other_whitespace


@given(st.text())
def test_split_lines_is_lossless(text: str) -> None:
    """Joining the line texts with LF gives the normalized input back."""
    # Arrange / Act
    lines = split_lines(text)

    # Assert
    assert "\n".join(line.text for line in lines) == normalize_newlines(text)
    assert [line.number for line in lines] == list(range(1, len(lines) + 1))


def test_classify_preserves_count_order_and_text() -> None:
    """Classification keeps every line, in order, with its text unchanged."""
    # Arrange
    lines = split_lines(
        "EXAMPLE MARKET\n  Example Widget 4.00  \n\nSUBTOTAL 4.00\nTOTAL 4.00"
    )

    # Act
    classified = classify_lines(lines)

    # Assert
    assert [(line.number, line.text) for line in classified] == [
        (line.number, line.text) for line in lines
    ]
    assert all(line.kind is not None for line in classified)


@pytest.mark.parametrize(
    ("text", "kind", "amount"),
    [
        ("2 @ 1.00", LineKind.QUANTITY_DETAIL, None),
        ("EXAMPLE MARKET", LineKind.OTHER, None),
        ("SUBTOTAL 6.00", LineKind.SUBTOTAL, Decimal("6.00")),
        ("BOTTLE DEP 0.10", LineKind.DEPOSIT, Decimal("0.10")),
        ("TAX 0.25", LineKind.TAX, Decimal("0.25")),
        ("GRATUITY 1.00", LineKind.TIP, Decimal("1.00")),
        ("BAG FEE 0.10", LineKind.FEE, Decimal("0.10")),
        ("TOTAL 6.35", LineKind.TOTAL, Decimal("6.35")),
        ("VISA 6.35", LineKind.PAYMENT, Decimal("6.35")),
        ("COUPON 0.50", LineKind.DISCOUNT, Decimal("0.50")),
        ("Example Widget 6 PK 4.00", LineKind.ITEM, Decimal("4.00")),
    ],
)
def test_each_kind_matches_its_rule(
    text: str, kind: LineKind, amount: Decimal | None
) -> None:
    """A synthetic line matching one R3 rule receives that rule's kind."""
    # Arrange / Act
    (line,) = classify_lines(split_lines(text))

    # Assert
    assert line.kind is kind
    assert line.amount == amount


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("3 x 1.00", LineKind.QUANTITY_DETAIL),
        ("SUB TOTAL TAX 6.00", LineKind.SUBTOTAL),
        ("DEPOSIT TAX 0.10", LineKind.DEPOSIT),
        ("TAX TOTAL 0.25", LineKind.TAX),
        ("DELIVERY TIP 2.00", LineKind.TIP),
        ("SHIPPING TOTAL 3.00", LineKind.FEE),
        ("TOTAL PAYMENT 6.35", LineKind.TOTAL),
        ("CASH DISCOUNT 1.00", LineKind.PAYMENT),
        ("Example Gadget -1.00", LineKind.DISCOUNT),
    ],
)
def test_lowest_order_kind_wins(text: str, kind: LineKind) -> None:
    """A line matching several rules gets the kind with the lowest order."""
    # Arrange / Act
    (line,) = classify_lines(split_lines(text))

    # Assert
    assert line.kind is kind


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("subtotal 6.00", LineKind.SUBTOTAL),
        ("Sales Tax 0.25", LineKind.TAX),
        ("Taxable Example Widget 3.00", LineKind.ITEM),
        ("Example Totally Widget 3.00", LineKind.ITEM),
        ("Example Tipple 3.00", LineKind.ITEM),
        ("qty 2", LineKind.QUANTITY_DETAIL),
        ("Sub-Total 6.00", LineKind.SUBTOTAL),
    ],
)
def test_keywords_match_whole_words_case_insensitively(
    text: str, kind: LineKind
) -> None:
    """Keywords match in any case and only as whole words."""
    # Arrange / Act
    (line,) = classify_lines(split_lines(text))

    # Assert
    assert line.kind is kind
