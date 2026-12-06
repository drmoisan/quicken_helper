"""Tests of receipt count markers and the line identity (rule R4, D11)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from quicken_helper.orders.adapters.receipts.quantities import (
    CountMarker,
    identity_holds,
    parse_inline_marker,
    parse_standalone_marker,
    unit_price_for,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2 @ 1.00", CountMarker(n=2, op="@", price=Decimal("1.00"))),
        ("3 x $0.50", CountMarker(n=3, op="x", price=Decimal("0.50"))),
        ("3 X 0.50", CountMarker(n=3, op="x", price=Decimal("0.50"))),
        ("2 for 3.00", CountMarker(n=2, op="for", price=Decimal("3.00"))),
        ("  QTY 4 ", CountMarker(n=4, op="qty", price=None)),
    ],
)
def test_count_marker_forms_parse(text: str, expected: CountMarker) -> None:
    """Each count marker form parses standalone and inline to the same marker."""
    # Arrange
    inline_text = f"Example Widget {text.strip()} "

    # Act
    standalone = parse_standalone_marker(text)
    inline = parse_inline_marker(inline_text)

    # Assert
    assert standalone == expected
    assert inline == expected


@pytest.mark.parametrize(
    ("marker", "line_total", "holds"),
    [
        (CountMarker(n=2, op="@", price=Decimal("1.00")), Decimal("2.00"), True),
        (CountMarker(n=2, op="@", price=Decimal("1.00")), Decimal("2.50"), False),
        (CountMarker(n=3, op="x", price=Decimal("0.50")), Decimal("1.50"), True),
        (CountMarker(n=3, op="for", price=Decimal("3.00")), Decimal("3.00"), True),
        (CountMarker(n=3, op="for", price=Decimal("1.00")), Decimal("1.00"), False),
        (CountMarker(n=2, op="for", price=Decimal("3.00")), Decimal("4.00"), False),
        (CountMarker(n=4, op="qty", price=None), Decimal("2.00"), True),
        (CountMarker(n=3, op="qty", price=None), Decimal("1.00"), False),
    ],
)
def test_line_identity_holds_or_fails(
    marker: CountMarker, line_total: Decimal, holds: bool
) -> None:
    """The identity is exact; a QTY or group share not exact to cents fails."""
    # Arrange / Act
    result = identity_holds(marker, line_total)

    # Assert
    assert result is holds


def test_unit_price_of_accepted_count_and_rejection() -> None:
    """The unit price is line total over n; a failed identity raises."""
    # Arrange
    marker = CountMarker(n=2, op="for", price=Decimal("3.00"))

    # Act
    unit = unit_price_for(marker, Decimal("3.00"))

    # Assert
    assert unit == Decimal("1.50")
    with pytest.raises(ValueError, match="identity"):
        unit_price_for(marker, Decimal("4.00"))


@pytest.mark.parametrize(
    "text",
    [
        "Example Widget 6 PK",
        "Example Widget 12 CT",
        "Example Widget PACK OF 12",
        "6 PK",
    ],
)
def test_pack_markers_never_change_quantity(text: str) -> None:
    """Pack markers describe the product and are never count markers."""
    # Arrange / Act
    inline = parse_inline_marker(text)
    standalone = parse_standalone_marker(text)

    # Assert
    assert inline is None
    assert standalone is None


@pytest.mark.parametrize(
    "text", ["1.25 @ 2.00", "0.5 x 3.00", "Example Apples 1.25 @ 2.00 /lb"]
)
def test_weighed_marker_is_not_a_count(text: str) -> None:
    """A quantity with a decimal point is a weight, never a count."""
    # Arrange / Act
    inline = parse_inline_marker(text)
    standalone = parse_standalone_marker(text)

    # Assert
    assert inline is None
    assert standalone is None
