"""Equality, ordering, and serialization tests for ``QSecurity``.

The tests cover the ``NotImplemented`` return for a foreign operand, each step of
the ``__lt__`` field chain, and the optional keys written by ``to_dict``.
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import pytest

from quicken_helper.data_model.q_wrapper.q_security import QSecurity


def test_eq_returns_notimplemented_for_non_security() -> None:
    """``__eq__`` and ``__lt__`` return ``NotImplemented`` for a non-security operand."""
    # Arrange
    security = QSecurity(name="ACME")

    # Act
    eq_result = security.__eq__(42)
    lt_result = security.__lt__(42)

    # Assert
    assert eq_result is NotImplemented
    assert lt_result is NotImplemented
    assert (security == 42) is False


@pytest.mark.parametrize(
    ("field_name", "low", "high"),
    [
        ("name", "AAA", "BBB"),
        ("price", Decimal("1"), Decimal("2")),
        ("quantity", Decimal("1"), Decimal("2")),
        ("commission", Decimal("1"), Decimal("2")),
        ("transfer_amount", Decimal("1"), Decimal("2")),
    ],
)
def test_lt_orders_by_each_field(field_name: str, low: object, high: object) -> None:
    """Each field decides ordering when every earlier field in the chain is equal."""
    # Arrange
    base = QSecurity(name="ACME", price=Decimal("5"), quantity=Decimal("5"))
    lower = replace(base, **{field_name: low})
    higher = replace(base, **{field_name: high})

    # Act
    forward = lower < higher
    backward = higher < lower

    # Assert
    assert forward is True
    assert backward is False


def test_lt_equal_securities_are_not_less() -> None:
    """Fully equal securities compare equal, share a hash, and are not less."""
    # Arrange
    first = QSecurity(name="ACME", price=Decimal("1"))
    second = QSecurity(name="ACME", price=Decimal("1"))

    # Act
    result = first < second

    # Assert
    assert result is False
    assert first == second
    assert hash(first) == hash(second)


def test_to_dict_serializes_fields() -> None:
    """``to_dict`` writes the name and every non-zero numeric field as text."""
    # Arrange
    security = QSecurity(
        name="ACME",
        price=Decimal("10.5"),
        quantity=Decimal("3"),
        commission=Decimal("1.25"),
        transfer_amount=Decimal("32.75"),
    )

    # Act
    result = security.to_dict()

    # Assert
    assert result == {
        "name": "ACME",
        "price": "10.5",
        "quantity": "3",
        "commission": "1.25",
        "transfer_amount": "32.75",
    }


def test_to_dict_omits_zero_fields() -> None:
    """``to_dict`` writes only the name when every numeric field is zero."""
    # Arrange
    security = QSecurity(name="ACME")

    # Act
    result = security.to_dict()

    # Assert
    assert result == {"name": "ACME"}
