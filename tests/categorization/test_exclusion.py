"""Tests for ``quicken_helper.categorization.exclusion``."""

from __future__ import annotations

import pytest
from fakes import MERCHANT, candidate, eligible, refund_candidate, txn

from quicken_helper.categorization.exclusion import (
    EligibleItem,
    Excluded,
    ExclusionReason,
    RefundItem,
    classify_item,
    income_category_names,
)
from quicken_helper.data_model.q_wrapper.q_category import QCategory

INCOME = frozenset({"Salary"})


def test_bracketed_transfer_on_the_transaction_is_excluded() -> None:
    """A transfer category on the transaction excludes the item as ``transfer``."""
    # Arrange
    transaction = txn(category="[Savings]")

    # Act
    result = classify_item(candidate(), transaction, frozenset())

    # Assert
    assert result == Excluded(candidate().item_ref, ExclusionReason.TRANSFER)


def test_transfer_on_a_split_is_excluded() -> None:
    """A transfer category on any split excludes the item as ``transfer``."""
    # Arrange
    transaction = txn(category="Home", split_categories=("Food", "[Savings]"))

    # Act
    result = classify_item(candidate(), transaction, frozenset())

    # Assert
    assert result == Excluded(candidate().item_ref, ExclusionReason.TRANSFER)


@pytest.mark.parametrize(
    ("category", "split_categories"),
    [
        ("Salary", ()),
        ("Salary/Class", ()),
        ("Home", ("Food", "Salary")),
    ],
)
def test_income_category_is_excluded(
    category: str, split_categories: tuple[str, ...]
) -> None:
    """An income category on the transaction or a split excludes the item as ``income``."""
    # Arrange
    transaction = txn(category=category, split_categories=split_categories)

    # Act
    result = classify_item(candidate(), transaction, INCOME)

    # Assert
    assert result == Excluded(candidate().item_ref, ExclusionReason.INCOME)


def test_positive_non_refund_inflow_is_excluded_as_income() -> None:
    """An inflow whose item is not a refund is excluded as ``income``."""
    # Arrange
    transaction = txn("12.50", category="Home")

    # Act
    result = classify_item(candidate(), transaction, frozenset())

    # Assert
    assert result == Excluded(candidate().item_ref, ExclusionReason.INCOME)


def test_linked_refund_is_a_refund_item() -> None:
    """A refund linked to a returned item is returned as ``RefundItem``, not sent."""
    # Arrange
    refund = refund_candidate(position=0, item_position=1)

    # Act
    result = classify_item(refund, txn("5.00"), frozenset())

    # Assert
    assert result == RefundItem(refund.item_ref, candidate(1).item_ref)


def test_transfer_takes_precedence_over_a_refund() -> None:
    """A refund on a transfer transaction is excluded as ``transfer``."""
    # Arrange
    refund = refund_candidate()

    # Act
    result = classify_item(refund, txn("5.00", category="[Savings]"), INCOME)

    # Assert
    assert result == Excluded(refund.item_ref, ExclusionReason.TRANSFER)


def test_eligible_outflow_returns_an_eligible_item() -> None:
    """An outflow without a transfer or an income category is eligible."""
    # Arrange
    item = candidate(description="Building blocks set")

    # Act
    result = classify_item(item, txn("-25.00", category="Home"), INCOME)

    # Assert
    assert isinstance(result, EligibleItem)
    assert (result.item_ref, result.description, result.merchant) == (
        item.item_ref,
        "Building blocks set",
        MERCHANT,
    )
    assert result == eligible(description="Building blocks set")


def test_direct_eligible_item_construction_raises() -> None:
    """Constructing ``EligibleItem`` outside the exclusion function raises."""
    # Arrange / Act / Assert
    with pytest.raises(TypeError, match="classify_item"):
        EligibleItem("ref", "Synthetic widget", MERCHANT)
    with pytest.raises(TypeError, match="classify_item"):
        EligibleItem("ref", "Synthetic widget", MERCHANT, object())


def test_income_category_names_keeps_only_income_categories() -> None:
    """The income set holds the stripped names of the income categories."""
    # Arrange
    categories = [
        QCategory(name=" Salary ", income_category=True),
        QCategory(name="Food", expense_category=True),
    ]

    # Act
    names = income_category_names(categories)

    # Assert
    assert names == frozenset({"Salary"})
