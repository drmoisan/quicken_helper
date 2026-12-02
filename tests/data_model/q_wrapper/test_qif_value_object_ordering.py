"""Equality, ordering, hashing, and serialization tests for the small QIF value objects.

Covers ``QSplit``, ``QTag``, ``QAccount``, ``QCategory``, and ``QifHeader``: the
result of comparing with a foreign type, each ``__lt__`` branch, hash stability for
equal objects, and ``to_dict``. ``QAccount.to_dict`` raises ``NotImplementedError``
by design, and that designed behavior is asserted.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Protocol

import pytest

from quicken_helper.data_model.q_wrapper.q_account import QAccount
from quicken_helper.data_model.q_wrapper.q_category import QCategory
from quicken_helper.data_model.q_wrapper.q_split import QSplit
from quicken_helper.data_model.q_wrapper.q_tag import QTag
from quicken_helper.data_model.q_wrapper.qif_header import QifHeader


class Ordered(Protocol):
    """Structural type for the value objects: rich comparison and hashing."""

    def __lt__(self, other: object) -> bool:
        """Return True when this object orders before ``other``."""
        ...

    def __eq__(self, other: object) -> bool:
        """Return the equality result for ``other``."""
        ...

    def __hash__(self) -> int:
        """Return the hash consistent with ``__eq__``."""
        ...


@pytest.mark.parametrize(
    ("value", "expected_eq"),
    [
        (QSplit(category="Food", amount=Decimal("1")), NotImplemented),
        (QTag(name="trip"), False),
        (QAccount(name="Checking"), False),
        (QCategory(name="Food"), False),
        (QifHeader(code="!Type:Bank"), False),
    ],
    ids=["QSplit", "QTag", "QAccount", "QCategory", "QifHeader"],
)
def test_eq_returns_notimplemented_for_foreign_type(
    value: Ordered, expected_eq: object
) -> None:
    """``__eq__`` rejects a foreign operand and ``__lt__`` returns ``NotImplemented``."""
    # Arrange
    foreign = 3.5

    # Act
    eq_result = value.__eq__(foreign)
    lt_result = value.__lt__(foreign)

    # Assert
    assert eq_result is expected_eq
    assert lt_result is NotImplemented
    assert (value == foreign) is False


@pytest.mark.parametrize(
    ("low", "high"),
    [
        (QSplit("A", Decimal("1")), QSplit("B", Decimal("1"))),
        (QSplit("A", Decimal("1"), tag="a"), QSplit("A", Decimal("1"), tag="b")),
        (QSplit("A", Decimal("1")), QSplit("A", Decimal("2"))),
        (QSplit("A", Decimal("1"), memo="a"), QSplit("A", Decimal("1"), memo="b")),
        (QTag(name="alpha"), QTag(name="beta")),
        (QAccount(name="A"), QAccount(name="B")),
        (QAccount(name="A", type="Bank"), QAccount(name="A", type="Cash")),
        (QCategory(name="Auto"), QCategory(name="Bills")),
        (QifHeader(code="!Type:Bank"), QifHeader(code="!Type:Cash")),
    ],
    ids=[
        "split-category",
        "split-tag",
        "split-amount",
        "split-memo",
        "tag-name",
        "account-name",
        "account-type",
        "category-name",
        "header-code",
    ],
)
def test_lt_branches(low: Ordered, high: Ordered) -> None:
    """Each ordering branch puts ``low`` before ``high`` and not the reverse."""
    # Act
    forward = low < high
    backward = high < low

    # Assert
    assert forward is True
    assert backward is False


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (
            QSplit("Food", Decimal("1"), memo="m", tag="t"),
            QSplit("Food", Decimal("1"), memo="m", tag="t"),
        ),
        (QTag(name="trip", description="a"), QTag(name="trip", description="b")),
        (
            QAccount(name="Checking", type="Bank"),
            QAccount(name="Checking", type="Bank"),
        ),
        (QCategory(name="Food", description="a"), QCategory(name="Food")),
        (QifHeader(code="!Type:Bank", description="x"), QifHeader(code="!Type:Bank")),
    ],
    ids=["QSplit", "QTag", "QAccount", "QCategory", "QifHeader"],
)
def test_hash_is_stable_for_equal_objects(first: Ordered, second: Ordered) -> None:
    """Equal value objects share a hash and are not less than each other."""
    # Act
    equal = first == second

    # Assert
    assert equal is True
    assert hash(first) == hash(second)
    assert (first < second) is False


def test_to_dict_serializes_value_objects() -> None:
    """``to_dict`` of each value object returns its documented keys."""
    # Arrange
    split = QSplit("Food", Decimal("-2.50"), memo="lunch", tag="work")
    bare_split = QSplit("Food", Decimal("1"))
    tag = QTag(name="trip", description="Vacation")
    category = QCategory(name="Food", tax_related=True, tax_schedule="A")
    header = QifHeader(code="!Type:Bank", description="Bank", type="Bank")

    # Act
    results = (
        split.to_dict(),
        bare_split.to_dict(),
        tag.to_dict(),
        category.to_dict(),
        header.to_dict(),
    )

    # Assert
    assert results[0] == {
        "category": "Food",
        "amount": "-2.50",
        "memo": "lunch",
        "tag": "work",
    }
    assert results[1] == {"category": "Food", "amount": "1"}
    assert results[2] == {"name": "trip", "description": "Vacation"}
    assert results[3] == {
        "name": "Food",
        "description": "",
        "tax_related": "True",
        "tax_schedule": "A",
        "income_category": "False",
        "expense_category": "False",
    }
    assert results[4] == {"code": "!Type:Bank", "description": "Bank", "type": "Bank"}


def test_split_emit_qif_writes_tag_and_memo_lines() -> None:
    """``QSplit.emit_qif`` writes the category with tag, the memo, and the amount."""
    # Arrange
    split = QSplit("Food", Decimal("-2.50"), memo="lunch", tag="work")

    # Act
    lines = split.emit_qif().split("\n")

    # Assert
    assert lines == ["SFood/work", "Elunch", "$-2.50"]


@pytest.mark.parametrize(
    ("with_header", "expected"),
    [
        (True, "!Type:Tag\nNtrip\nDVacation\n^"),
        (False, "Ntrip\nDVacation"),
    ],
)
def test_tag_emit_qif_with_and_without_header(with_header: bool, expected: str) -> None:
    """``QTag.emit_qif`` prefixes the tag header and caret only when requested."""
    # Arrange
    tag = QTag(name="trip", description="Vacation")

    # Act
    result = tag.emit_qif(with_header=with_header)

    # Assert
    assert result == expected


def test_qaccount_to_dict_raises_not_implemented() -> None:
    """``QAccount.to_dict`` raises ``NotImplementedError`` by design."""
    # Arrange
    account = QAccount(name="Checking")

    # Act / Assert
    with pytest.raises(NotImplementedError, match="not implemented"):
        account.to_dict()
