"""Serialization, equality, and ordering tests for ``ExcelSplit``."""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import pytest

from quicken_helper.data_model.excel.excel_split import ExcelSplit
from quicken_helper.data_model.q_wrapper.q_split import QSplit


def test_to_dict_serializes_fields() -> None:
    """``to_dict`` returns every field, with the amount as text."""
    # Arrange
    split = ExcelSplit(
        category="Food", amount=Decimal("-3.50"), memo="m", tag="t", rationale="r"
    )

    # Act
    result = split.to_dict()

    # Assert
    assert result == {
        "category": "Food",
        "amount": "-3.50",
        "memo": "m",
        "tag": "t",
        "rationale": "r",
    }


def test_emit_qif_raises_not_implemented() -> None:
    """``emit_qif`` raises ``NotImplementedError`` because Excel splits are not exported."""
    # Arrange
    split = ExcelSplit(category="Food")

    # Act / Assert
    with pytest.raises(NotImplementedError, match="does not support QIF export"):
        split.emit_qif()


def test_eq_and_hash_agree() -> None:
    """Equal splits share a hash, a QIF split with equal fields compares equal, and a foreign type does not."""
    # Arrange
    first = ExcelSplit(category="Food", amount=Decimal("1"), memo="m", rationale="a")
    second = ExcelSplit(category="Food", amount=Decimal("1"), memo="m", rationale="b")
    qif_split = QSplit(category="Food", amount=Decimal("1"), memo="m")

    # Act
    same = first == second
    cross_type = first == qif_split
    foreign = first.__eq__("Food")

    # Assert
    assert same is True
    assert hash(first) == hash(second)
    assert cross_type is True
    assert foreign is NotImplemented


@pytest.mark.parametrize(
    ("field_name", "low", "high"),
    [
        ("category", "Auto", "Bills"),
        ("tag", "a", "b"),
        ("amount", Decimal("1"), Decimal("2")),
        ("memo", "a", "b"),
    ],
)
def test_lt_orders_by_each_field(field_name: str, low: object, high: object) -> None:
    """Each field decides ordering when every earlier field in the chain is equal."""
    # Arrange
    base = ExcelSplit(category="Food", amount=Decimal("5"), memo="m", tag="t")
    lower = replace(base, **{field_name: low})
    higher = replace(base, **{field_name: high})

    # Act
    forward = lower < higher
    backward = higher < lower

    # Assert
    assert forward is True
    assert backward is False


def test_lt_returns_notimplemented_for_foreign_type() -> None:
    """``__lt__`` returns ``NotImplemented`` for a non-split operand."""
    # Arrange
    split = ExcelSplit(category="Food")

    # Act
    result = split.__lt__(1)

    # Assert
    assert result is NotImplemented
