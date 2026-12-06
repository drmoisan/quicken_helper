"""Tests of the unit table, size parsing, and conversion in ``grocery.units``."""

from __future__ import annotations

from decimal import Decimal

import pytest

from quicken_helper.grocery.units import (
    ParsedSize,
    convert,
    dimension,
    pack_in_baseline_units,
    parse_size,
    strip_size_tokens,
)


def _d(text: str) -> Decimal:
    """Return ``text`` as a ``Decimal``."""
    return Decimal(text)


# Every unit of the PD-UNIT table against its stated relation, and the
# reverse direction where the result is an exact decimal.
_TABLE_PAIRS = [
    ("16", "oz", "lb", "1"),
    ("1", "lb", "oz", "16"),
    ("1", "lb", "lb", "1"),
    ("2.5", "lbs", "lb", "2.5"),
    ("453.59237", "g", "lb", "1"),
    ("1", "lb", "g", "453.59237"),
    ("1", "kg", "g", "1000"),
    ("500", "g", "kg", "0.5"),
    ("0.45359237", "kg", "lb", "1"),
    ("128", "fl oz", "gal", "1"),
    ("1", "gal", "fl oz", "128"),
    ("8", "pt", "gal", "1"),
    ("1", "gal", "pt", "8"),
    ("4", "qt", "gal", "1"),
    ("1", "qt", "pt", "2"),
    ("1", "gal", "gal", "1"),
    ("3785.411784", "ml", "gal", "1"),
    ("1", "gal", "ml", "3785.411784"),
    ("1", "l", "ml", "1000"),
    ("3.785411784", "l", "gal", "1"),
    ("12", "ct", "each", "12"),
    ("12", "count", "each", "12"),
    ("3", "each", "each", "3"),
    ("1", "dozen", "each", "12"),
    ("1", "doz", "each", "12"),
    ("12", "ct", "dozen", "1"),
    ("18", "each", "doz", "1.5"),
]


@pytest.mark.parametrize(("amount", "from_unit", "to_unit", "expected"), _TABLE_PAIRS)
def test_converts_each_table_pair_exactly(
    amount: str, from_unit: str, to_unit: str, expected: str
) -> None:
    """Each table pair converts to the exact ``Decimal`` value."""
    # Act
    result = convert(_d(amount), from_unit, to_unit)

    # Assert
    assert isinstance(result, Decimal)
    assert result == _d(expected)


_SIZE_FORMS = [
    ("chicken nuggets 24 oz", "24", "oz"),
    ("milk 1gal", "1", "gal"),
    ("water 6 x 16.9 fl oz", "101.4", "fl oz"),
    ("soda 12 pk 12 oz", "144", "oz"),
    ("yogurt 4-pack 5.3 oz", "21.2", "oz"),
    ("eggs 12 ct", "12", "ct"),
    ("eggs 18 count", "18", "count"),
    ("eggs dozen large", "1", "dozen"),
    ("eggs doz", "1", "doz"),
]


@pytest.mark.parametrize(("description", "amount", "unit"), _SIZE_FORMS)
def test_parses_each_size_form(description: str, amount: str, unit: str) -> None:
    """Each recognized size form parses to its total amount and unit."""
    # Act
    size = parse_size(description)

    # Assert
    assert size == ParsedSize(amount=_d(amount), unit=unit)


@pytest.mark.parametrize(
    "description",
    ["bananas", "cream 1/2 gal", "7 grain bread", "version 2.5", "2 liter cola"],
)
def test_parse_size_returns_none_without_a_size_form(description: str) -> None:
    """Text with no recognized size form parses to no size."""
    # Act / Assert
    assert parse_size(description) is None


def test_parse_size_ignores_case_and_fluid_ounce_spelling() -> None:
    """Unit spelling is case-insensitive and ``FL. OZ`` is fluid ounces."""
    # Act
    upper = parse_size("JUICE 64 FL. OZ")
    pounds = parse_size("Rice 5 LB")

    # Assert
    assert upper == ParsedSize(amount=_d("64"), unit="fl oz")
    assert pounds == ParsedSize(amount=_d("5"), unit="lb")


@pytest.mark.parametrize(
    ("from_unit", "to_unit"),
    [("lb", "gal"), ("fl oz", "oz"), ("g", "ml"), ("each", "lb"), ("gal", "dozen")],
)
def test_refuses_mass_volume_conversion(from_unit: str, to_unit: str) -> None:
    """No conversion exists across dimensions."""
    # Act / Assert
    assert convert(_d("1"), from_unit, to_unit) is None


def test_convert_returns_none_for_unknown_unit() -> None:
    """A unit outside the closed table has no conversion and no dimension."""
    # Act / Assert
    assert convert(_d("1"), "bushel", "lb") is None
    assert convert(_d("1"), "lb", "bushel") is None
    assert dimension("bushel") is None
    assert dimension("LB") == "mass"


def test_bare_oz_is_fl_oz_only_for_volume_baseline() -> None:
    """A bare ``oz`` is volume for a volume baseline and mass otherwise."""
    # Act
    volume = pack_in_baseline_units("juice 64 oz", _d("1"), "gal")
    mass = pack_in_baseline_units("chicken nuggets 24 oz", _d("1"), "lb")
    count = pack_in_baseline_units("eggs 24 oz", _d("1"), "dozen")

    # Assert
    assert volume.pack_size == _d("0.5")
    assert volume.pack_unit == "oz"
    assert volume.reason is None
    assert mass.pack_size == _d("1.5")
    assert mass.reason is None
    assert count.pack_size is None
    assert count.reason == "unit_mismatch"


@pytest.mark.parametrize("baseline_unit", ["each", "dozen"])
def test_count_baseline_uses_quantity_without_size(baseline_unit: str) -> None:
    """With no parsed size and a count baseline, the quantity is the count."""
    # Act
    pack = pack_in_baseline_units("large eggs", _d("2"), baseline_unit)

    # Assert
    assert pack.pack_size == _d("1")
    assert pack.pack_unit is None
    assert pack.reason is None


def test_count_size_converts_into_dozen_baseline() -> None:
    """A parsed count converts into a ``dozen`` baseline."""
    # Act
    pack = pack_in_baseline_units("eggs 18 ct", _d("1"), "dozen")

    # Assert
    assert pack.pack_size == _d("1.5")
    assert pack.pack_unit == "ct"


def test_first_size_expression_is_used() -> None:
    """When a description holds two size expressions, the first one is used."""
    # Act
    size = parse_size("ground beef 2 lb tray 32 oz")
    pack = pack_in_baseline_units("ground beef 2 lb tray 32 oz", _d("1"), "lb")

    # Assert
    assert size == ParsedSize(amount=_d("2"), unit="lb")
    assert pack.pack_size == _d("2")


@pytest.mark.parametrize(
    ("description", "quantity", "baseline_unit", "reason"),
    [
        ("chicken breast", "1", "lb", "size_unparsed"),
        ("chicken broth 64 fl oz", "1", "lb", "unit_mismatch"),
        ("rice 5 lb", "1", "bushel", "unit_mismatch"),
        ("bananas", "2.1", "lb", "weight_unit_unknown"),
        ("loose eggs", "1.5", "dozen", "weight_unit_unknown"),
    ],
)
def test_fallback_reason_codes(
    description: str, quantity: str, baseline_unit: str, reason: str
) -> None:
    """Each fallback input yields its reason code and no pack size."""
    # Act
    pack = pack_in_baseline_units(description, _d(quantity), baseline_unit)

    # Assert
    assert pack.pack_size is None
    assert pack.reason == reason


def test_strip_size_tokens_removes_every_size_expression() -> None:
    """Every size expression is removed; other text is kept."""
    # Act
    stripped = strip_size_tokens("eggs 12 ct large 24 oz dozen")

    # Assert
    assert stripped.split() == ["eggs", "large"]
