"""Tests for ``quicken_helper.splits.allocation`` (SB1, SB2, SB3)."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

import pytest
from hypothesis import given, settings, strategies as st

from quicken_helper.splits.allocation import (
    SubCentAmountError,
    allocate_cents,
    from_cents,
    is_exact_cents,
    to_cents,
)

PROPERTY_SETTINGS = settings(derandomize=True, database=None, deadline=None)


def _item_keys(count: int) -> list[tuple[int, str]]:
    """Return ``count`` synthetic item order keys in sequence order."""
    # One (sequence, item key) pair per share, unique by construction.
    return [(index, f"item-{index:04d}") for index in range(count)]


def test_allocation_sums_exactly_to_total() -> None:
    """A total that does not divide evenly still sums exactly."""
    shares = allocate_cents(1000, [1, 1, 1], _item_keys(3))

    assert sum(shares) == 1000
    assert sorted(shares) == [333, 333, 334]


def test_leftover_cents_go_to_largest_remainders() -> None:
    """Leftover cents go to the shares with the largest remainder first."""
    # Quotas: 10 * 1/6 = 1.67, 10 * 2/6 = 3.33, 10 * 3/6 = 5.0.
    shares = allocate_cents(10, [1, 2, 3], _item_keys(3))

    assert shares == [2, 3, 5]


def test_remainder_ties_break_by_ascending_order_key() -> None:
    """Equal remainders are resolved by the ascending order key."""
    keys = [(2, "item-c"), (0, "item-a"), (1, "item-b")]

    shares = allocate_cents(2, [1, 1, 1], keys)

    assert shares == [0, 1, 1]


def test_group_keys_break_ties_ordinally() -> None:
    """Group-level keys order ties by the ordinal (category, tag) key."""
    keys = [("Groceries", "trip"), ("Groceries", ""), ("Auto", "")]

    shares = allocate_cents(1, [1, 1, 1], keys)

    assert shares == [0, 0, 1]


def test_zero_weights_fall_back_to_equal_weights() -> None:
    """When every weight is zero, the total is split equally."""
    shares = allocate_cents(9, [0, 0, 0], _item_keys(3))

    assert shares == [3, 3, 3]


def test_negative_total_applies_sign_to_every_share() -> None:
    """A negative total yields negative shares with the same magnitudes."""
    positive = allocate_cents(1001, [2, 3, 5], _item_keys(3))

    negative = allocate_cents(-1001, [2, 3, 5], _item_keys(3))

    assert negative == [-share for share in positive]
    assert sum(negative) == -1001


def test_zero_total_yields_zero_shares() -> None:
    """A zero total allocates zero to every share."""
    assert allocate_cents(0, [1, 2], _item_keys(2)) == [0, 0]


@pytest.mark.parametrize(
    ("weights", "keys"),
    [
        ([], []),
        ([1, 2], [(0, "a")]),
        ([1, -1], [(0, "a"), (1, "b")]),
        ([1, 1], [(0, "a"), (0, "a")]),
    ],
)
def test_invalid_allocation_arguments_rejected(
    weights: list[int], keys: list[tuple[int, str]]
) -> None:
    """Empty, mismatched, negative, or duplicate-key arguments are rejected."""
    with pytest.raises(ValueError, match="(?i)allocation|weights"):
        allocate_cents(100, weights, keys)


@pytest.mark.parametrize(
    ("amount", "cents"),
    [
        (Decimal("-42.10"), -4210),
        (Decimal("42.1"), 4210),
        (Decimal("7"), 700),
        (Decimal("1E+2"), 10000),
        (Decimal("0.000"), 0),
        (Decimal("-0.010"), -1),
    ],
)
def test_to_cents_converts_exact_amounts(amount: Decimal, cents: int) -> None:
    """Exact amounts convert to integer cents regardless of exponent."""
    assert to_cents(amount) == cents
    assert is_exact_cents(amount)


@pytest.mark.parametrize("amount", [Decimal("0.001"), Decimal("-42.105")])
def test_sub_cent_amount_rejected(amount: Decimal) -> None:
    """An amount with a non-zero sub-cent digit raises ``SubCentAmountError``."""
    assert not is_exact_cents(amount)
    with pytest.raises(SubCentAmountError):
        to_cents(amount)


@pytest.mark.parametrize("amount", [Decimal("NaN"), Decimal("Infinity")])
def test_non_finite_amount_rejected(amount: Decimal) -> None:
    """NaN and infinite amounts are rejected as non-finite."""
    with pytest.raises(ValueError, match="finite"):
        to_cents(amount)


@pytest.mark.parametrize(
    ("cents", "text"),
    [(-4210, "-42.10"), (0, "0.00"), (5, "0.05"), (123456, "1234.56")],
)
def test_from_cents_returns_two_place_decimal(cents: int, text: str) -> None:
    """Integer cents convert back to a ``Decimal`` with exactly two places."""
    value = from_cents(cents)

    assert isinstance(value, Decimal)
    assert str(value) == text
    assert value.as_tuple().exponent == -2


_WEIGHT_LISTS = st.lists(
    st.integers(min_value=0, max_value=10_000), min_size=1, max_size=8
)


@PROPERTY_SETTINGS
@given(
    total=st.integers(min_value=-1_000_000, max_value=1_000_000), weights=_WEIGHT_LISTS
)
def test_allocation_sum_is_exact(total: int, weights: list[int]) -> None:
    """For every total and weight vector, the shares sum to the total."""
    shares = allocate_cents(total, weights, _item_keys(len(weights)))

    assert sum(shares) == total


@PROPERTY_SETTINGS
@given(
    total=st.integers(min_value=-1_000_000, max_value=1_000_000), weights=_WEIGHT_LISTS
)
def test_each_share_within_one_cent_of_quota(total: int, weights: list[int]) -> None:
    """Every share is within one cent of its exact quota and carries the sign."""
    shares = allocate_cents(total, weights, _item_keys(len(weights)))

    effective = weights if sum(weights) else [1] * len(weights)
    # Compare each share with its exact rational quota of the total.
    for share, weight in zip(shares, effective, strict=True):
        quota = Fraction(total * weight, sum(effective))
        assert abs(share - quota) < 1
        assert share == 0 or (share < 0) == (total < 0)
