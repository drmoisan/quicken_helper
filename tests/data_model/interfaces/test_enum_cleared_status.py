"""Comparison and serialization tests for ``EnumClearedStatus``.

The ordering puts ``RECONCILED`` first, then ``CLEARED``; ``NOT_CLEARED`` and
``UNKNOWN`` are not ordered before any member. A non-enum operand yields
``NotImplemented`` from both ``__eq__`` and ``__lt__``.
"""

from __future__ import annotations

import pytest

from quicken_helper.data_model.interfaces import EnumClearedStatus

RECONCILED = EnumClearedStatus.RECONCILED
CLEARED = EnumClearedStatus.CLEARED
NOT_CLEARED = EnumClearedStatus.NOT_CLEARED
UNKNOWN = EnumClearedStatus.UNKNOWN


def test_eq_and_lt_with_non_enum_operand() -> None:
    """A non-enum operand gives ``NotImplemented`` and never compares equal."""
    # Arrange
    status = CLEARED

    # Act
    eq_result = status.__eq__("*")
    lt_result = status.__lt__("*")

    # Assert
    assert eq_result is NotImplemented
    assert lt_result is NotImplemented
    assert (status == "*") is False


@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [
        (RECONCILED, RECONCILED, False),
        (RECONCILED, CLEARED, True),
        (RECONCILED, NOT_CLEARED, True),
        (RECONCILED, UNKNOWN, True),
        (CLEARED, RECONCILED, False),
        (CLEARED, CLEARED, False),
        (CLEARED, NOT_CLEARED, True),
        (CLEARED, UNKNOWN, True),
        (NOT_CLEARED, RECONCILED, False),
        (NOT_CLEARED, CLEARED, False),
        (NOT_CLEARED, NOT_CLEARED, False),
        (NOT_CLEARED, UNKNOWN, False),
        (UNKNOWN, RECONCILED, False),
        (UNKNOWN, CLEARED, False),
        (UNKNOWN, NOT_CLEARED, False),
        (UNKNOWN, UNKNOWN, False),
    ],
)
def test_lt_orders_each_member_pair(
    left: EnumClearedStatus, right: EnumClearedStatus, expected: bool
) -> None:
    """``__lt__`` ranks reconciled before cleared before the remaining members."""
    # Act
    result = left < right

    # Assert
    assert result is expected


@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [(CLEARED, EnumClearedStatus("*"), True), (CLEARED, RECONCILED, False)],
)
def test_eq_compares_member_values(
    left: EnumClearedStatus, right: EnumClearedStatus, expected: bool
) -> None:
    """Members are equal to themselves and unequal to other members."""
    # Act
    result = left == right

    # Assert
    assert result is expected


def test_to_dict_returns_type_and_value() -> None:
    """``to_dict`` returns the enum type name and the member's QIF character."""
    # Act
    result = RECONCILED.to_dict()

    # Assert
    assert result == {"type": "ClearedStatus", "value": "R"}
