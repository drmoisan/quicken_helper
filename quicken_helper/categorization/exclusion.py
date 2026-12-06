"""Exclusion of items before categorization (D6).

``classify_item`` is a pure function evaluated before the precedence
pipeline. It returns, in this order:

1. ``Excluded(TRANSFER)`` when the matched transaction holds a transfer;
2. ``Excluded(INCOME)`` when the transaction or a split has an income category;
3. ``Excluded(INCOME)`` when the amount is positive and the item is no refund;
4. ``RefundItem`` for a refund linked to a returned item, which is never sent
   to the model and inherits the returned item's category;
5. ``EligibleItem`` otherwise.

``classify_item`` is the first constructor of ``EligibleItem``. The second
constructor is ``eligible_from_stored_result``, which builds the item from the
stored categorizer result of an item when its matched transaction is not
loaded; that result exists only because ``classify_item`` already ran on the
real transaction. Any other construction raises, so a request builder that
accepts only ``EligibleItem`` cannot receive an excluded item.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING

from quicken_helper.controllers.transfer_guard import holds_transfer

if TYPE_CHECKING:
    from quicken_helper.data_model.interfaces import ITransaction
    from quicken_helper.data_model.q_wrapper.q_category import QCategory

__all__ = [
    "CandidateItem",
    "EligibleItem",
    "Excluded",
    "ExclusionReason",
    "ItemClass",
    "RefundItem",
    "classify_item",
    "eligible_from_stored_result",
    "income_category_names",
]

# The capability that only ``classify_item`` passes to ``EligibleItem``.
_CONSTRUCTION_TOKEN = object()


class ExclusionReason(StrEnum):
    """Why an item is never categorized."""

    TRANSFER = "transfer"
    INCOME = "income"


@dataclass(frozen=True)
class CandidateItem:
    """One item of a matched transaction, before exclusion.

    Attributes:
        item_ref: The stable reference of the item.
        description: The item description.
        merchant: The retailer name of the order.
        returned_item_ref: For a refund, the reference of the returned item;
            ``None`` for an ordinary item.
    """

    item_ref: str
    description: str
    merchant: str
    returned_item_ref: str | None = None

    @property
    def is_refund(self) -> bool:
        """Return whether the item is a refund linked to a returned item."""
        return self.returned_item_ref is not None


@dataclass(frozen=True)
class Excluded:
    """An excluded item.

    Attributes:
        item_ref: The reference of the item.
        reason: Why the item is excluded.
    """

    item_ref: str
    reason: ExclusionReason


@dataclass(frozen=True)
class RefundItem:
    """A refund that inherits the category of its returned item.

    Attributes:
        item_ref: The reference of the refund.
        returned_item_ref: The reference of the returned item.
    """

    item_ref: str
    returned_item_ref: str


@dataclass(frozen=True)
class EligibleItem:
    """An item that passed exclusion and may be sent to the model.

    Instances come from ``classify_item`` and from
    ``eligible_from_stored_result`` only; the constructor needs the
    module-private construction token and raises without it.

    Attributes:
        item_ref: The reference of the item.
        description: The item description.
        merchant: The retailer name of the order.
    """

    item_ref: str
    description: str
    merchant: str
    token: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        """Reject construction outside ``classify_item``.

        Raises:
            TypeError: When the construction token is missing or wrong.
        """
        if self.token is not _CONSTRUCTION_TOKEN:
            raise TypeError("EligibleItem is constructed only by classify_item")


ItemClass = Excluded | RefundItem | EligibleItem


def _base_category(category: str) -> str:
    """Return a category without its class suffix (``Name/Class``), stripped."""
    return category.split("/", 1)[0].strip()


def income_category_names(categories: Iterable[QCategory]) -> frozenset[str]:
    """Return the names of the income categories of a QIF category list.

    Args:
        categories: The loaded ``!Type:Cat`` entries; may be empty.

    Returns:
        frozenset[str]: The stripped names whose ``income_category`` flag is set.
    """
    # Keep only the categories the QIF file marks as income.
    return frozenset(
        category.name.strip() for category in categories if category.income_category
    )


def classify_item(
    item: CandidateItem,
    transaction: ITransaction,
    income_categories: frozenset[str],
) -> ItemClass:
    """Classify one item of a matched transaction (D6).

    Args:
        item: The item to classify.
        transaction: The matched QIF transaction; it is not modified.
        income_categories: The income set (empty when no category list is loaded).

    Returns:
        ItemClass: ``Excluded``, ``RefundItem``, or ``EligibleItem``.
    """
    # Rule 1: a transfer on the transaction or on any split excludes the item.
    if holds_transfer(transaction):
        return Excluded(item.item_ref, ExclusionReason.TRANSFER)
    # Rule 2: an income category on the transaction or on any split.
    categories = [transaction.category]
    categories.extend(split.category for split in transaction.splits)
    if any(_base_category(category) in income_categories for category in categories):
        return Excluded(item.item_ref, ExclusionReason.INCOME)
    # Rule 3: an inflow that is not a refund of a returned item is income.
    if transaction.amount > 0 and not item.is_refund:
        return Excluded(item.item_ref, ExclusionReason.INCOME)
    # Rule 4: a linked refund is resolved from its returned item, never sent.
    if item.returned_item_ref is not None:
        return RefundItem(item.item_ref, item.returned_item_ref)
    return EligibleItem(
        item.item_ref, item.description, item.merchant, _CONSTRUCTION_TOKEN
    )


def eligible_from_stored_result(
    item: CandidateItem,
    *,
    result_item_ref: str,
    excluded_reason: str | None,
) -> EligibleItem | None:
    """Build the eligible item of a stored categorizer result.

    Premise: the categorization run stores a result row for an item only
    after ``classify_item`` ran on the real matched transaction of that item,
    and it records an exclusion (transfer or income) in the ``excluded_reason``
    of the row. A stored row without an exclusion reason therefore states
    that the item passed exclusion, and the item may be sent to the model
    without the transaction being loaded again.

    Args:
        item: The item the caller wants to send.
        result_item_ref: The item reference of the stored result row.
        excluded_reason: The ``excluded_reason`` of the stored result row;
            ``None`` when the row records no exclusion.

    Returns:
        EligibleItem | None: The eligible item with the reference,
        description, and merchant of ``item``; ``None`` when the row belongs
        to another item, records an exclusion, or ``item`` is a refund (a
        refund is resolved from its returned item and is never sent).
    """
    if (
        result_item_ref != item.item_ref
        or excluded_reason is not None
        or item.is_refund
    ):
        return None
    return EligibleItem(
        item.item_ref, item.description, item.merchant, _CONSTRUCTION_TOKEN
    )
