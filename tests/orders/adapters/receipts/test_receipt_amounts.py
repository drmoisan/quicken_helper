"""Tests of the receipt amount token (rule R2)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from quicken_helper.orders.adapters.receipts.amounts import find_amount_token


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("ITEM 4.00", Decimal("4.00")),
        ("ITEM $4.00", Decimal("4.00")),
        ("ITEM -4.00", Decimal("-4.00")),
        ("ITEM 4.00-", Decimal("-4.00")),
        ("ITEM 1,234.00", Decimal("1234.00")),
        ("ITEM 4.00   ", Decimal("4.00")),
    ],
)
def test_amount_token_accepts_valid_forms(line: str, expected: Decimal) -> None:
    """Each valid R2 form at the end of a line yields its exact Decimal value."""
    # Arrange / Act
    token = find_amount_token(line)

    # Assert
    assert token is not None, line
    assert token.value == expected
    assert isinstance(token.value, Decimal)


@pytest.mark.parametrize(
    "line",
    ["ITEM 4.0", "ITEM 4.000", "ITEM -4.00-", "ITEM 4.00 EACH", "ITEM 1,23.00"],
)
def test_amount_token_rejects_invalid_forms(line: str) -> None:
    """Too few or too many decimals, two signs, or trailing text give no token."""
    # Arrange / Act
    token = find_amount_token(line)

    # Assert
    assert token is None, line


def test_amount_token_sign_and_commas() -> None:
    """Commas are removed and either sign position negates the value."""
    # Arrange / Act
    grouped = find_amount_token("BIG ITEM 12,345,678.90")
    leading = find_amount_token("COUPON -$1,000.00")
    trailing = find_amount_token("COUPON 1,000.00-")

    # Assert
    assert grouped is not None and grouped.value == Decimal("12345678.90")
    assert leading is not None and leading.value == Decimal("-1000.00")
    assert trailing is not None and trailing.value == Decimal("-1000.00")
    assert grouped.start == len("BIG ITEM ")


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("ITEM4.00", None),
        ("ITEM$4.00", None),
        ("ITEM-4.00", None),
        ("ITEM 4.00", Decimal("4.00")),
        ("4.00", Decimal("4.00")),
    ],
)
def test_amount_token_requires_whitespace_or_line_start_before_it(
    line: str, expected: Decimal | None
) -> None:
    """A token glued to preceding text is not a token; whitespace or start is."""
    # Arrange / Act
    token = find_amount_token(line)

    # Assert
    if expected is None:
        assert token is None, line
    else:
        assert token is not None and token.value == expected, line
