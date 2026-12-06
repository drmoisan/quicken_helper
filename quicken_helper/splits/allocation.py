"""Integer-cent money conversion and the largest-remainder allocator (SB1, SB2).

Money enters the split builder as ``Decimal`` and is converted to integer cents
before any arithmetic, so binary floating point never holds money and the
result does not depend on the ``decimal`` context precision. ``allocate_cents``
divides an integer-cent total over weighted shares with the Hamilton
(largest-remainder) method, which keeps the sum exact and every share within
one cent of its exact quota. The module performs no I/O.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

__all__ = [
    "SubCentAmountError",
    "allocate_cents",
    "from_cents",
    "is_exact_cents",
    "to_cents",
]


class SubCentAmountError(ValueError):
    """Raised when a money amount carries digits below one cent.

    The split builder never rounds an input amount (SB2); a caller that meets
    this error flags the transaction ``sub_cent_amount`` instead of building
    splits.
    """


def _cents_or_none(amount: Decimal) -> int | None:
    """Return the exact integer-cent value of an amount, or ``None``.

    Args:
        amount: A finite ``Decimal`` amount.

    Returns:
        The amount in integer cents, or ``None`` when the amount has a
        non-zero digit below one cent.

    Raises:
        ValueError: When the amount is NaN or infinite.
    """
    if not amount.is_finite():
        raise ValueError("A money amount must be finite.")
    sign, digits, exponent = amount.as_tuple()
    # The exponent of a finite Decimal is an int, so ``int`` keeps its value.
    shift = int(exponent) + 2
    magnitude = int("".join(str(digit) for digit in digits))
    # A non-negative shift scales the digits up to cents exactly; a negative
    # shift is exact only when every digit below one cent is zero.
    if shift >= 0:
        cents = magnitude * 10**shift
    else:
        divisor = 10**-shift
        if magnitude % divisor:
            return None
        cents = magnitude // divisor
    return -cents if sign else cents


def is_exact_cents(amount: Decimal) -> bool:
    """Return whether an amount has no non-zero digit below one cent.

    Args:
        amount: A finite ``Decimal`` amount.

    Returns:
        ``True`` when ``to_cents`` would accept the amount.

    Raises:
        ValueError: When the amount is NaN or infinite.
    """
    return _cents_or_none(amount) is not None


def to_cents(amount: Decimal) -> int:
    """Convert an exact ``Decimal`` amount to integer cents.

    Args:
        amount: A finite ``Decimal`` amount, for example ``Decimal("-42.10")``.

    Returns:
        The amount in integer cents, for example ``-4210``.

    Raises:
        SubCentAmountError: When the amount has a non-zero sub-cent digit.
        ValueError: When the amount is NaN or infinite.
    """
    cents = _cents_or_none(amount)
    if cents is None:
        raise SubCentAmountError("The amount has digits below one cent.")
    return cents


def from_cents(cents: int) -> Decimal:
    """Convert integer cents to a ``Decimal`` with exactly two places.

    The value is built from its digit tuple, so the conversion is exact and
    independent of the ``decimal`` context.

    Args:
        cents: The amount in integer cents.

    Returns:
        The amount as a ``Decimal`` with exponent -2, for example
        ``Decimal("-42.10")`` for ``-4210``.
    """
    digits = tuple(int(character) for character in str(abs(cents)))
    return Decimal((1 if cents < 0 else 0, digits, -2))


def allocate_cents[KeyT: (
    tuple[int, str],
    tuple[str, str],
)](total: int, weights: Sequence[int], order_keys: Sequence[KeyT]) -> list[int]:
    """Allocate an integer-cent total over weighted shares (SB1).

    ``abs(total)`` is divided by the Hamilton method: each share receives the
    floor of its exact quota, and the leftover cents go one each to the shares
    with the largest remainder, ties broken by ascending order key. When every
    weight is zero, every weight is treated as one. The sign of ``total`` is
    applied to every share at the end.

    Args:
        total: The amount to allocate, in integer cents; may be negative.
        weights: One non-negative integer weight per share.
        order_keys: One unique key per share: (sequence, item key) for item
            shares and (category, tag) for group shares.

    Returns:
        One integer-cent share per weight, in input order; the shares sum to
        ``total`` exactly and each is within one cent of its exact quota.

    Raises:
        ValueError: When the sequences are empty or differ in length, a weight
            is negative, or an order key repeats.
    """
    if not weights or len(weights) != len(order_keys):
        raise ValueError(
            "Weights and order keys must be non-empty and equal in length."
        )
    if any(weight < 0 for weight in weights):
        raise ValueError("Allocation weights must be non-negative.")
    if len(set(order_keys)) != len(order_keys):
        raise ValueError("Allocation order keys must be unique.")
    magnitude = abs(total)
    # An all-zero weight vector has no proportions, so every share is weighted
    # equally instead (the SB1 fallback).
    effective = list(weights) if sum(weights) else [1] * len(weights)
    weight_total = sum(effective)
    shares = [magnitude * weight // weight_total for weight in effective]
    remainders = [magnitude * weight % weight_total for weight in effective]
    leftover = magnitude - sum(shares)
    # Rank shares by largest remainder, then ascending order key, and give the
    # leftover cents to the first ``leftover`` shares of that ranking.
    ranking = sorted(
        range(len(effective)), key=lambda index: (-remainders[index], order_keys[index])
    )
    for index in ranking[:leftover]:
        shares[index] += 1
    # Apply the sign of the total last so the magnitudes above stay positive.
    return [-share for share in shares] if total < 0 else shares
