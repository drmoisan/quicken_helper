"""The grocery item source over stored orders, matches, and categories.

``OrdersGroceryItemSource`` implements the ``GroceryItemSource`` port. It
reads only stored state of the upstream packages:

- the stored orders (``OrderRepository.list_orders``), which upstream stores
  only when their totals reconcile;
- the stored matches of order targets (``MatchRepository.list_matches``);
- the stored categorizer results of the active category-definition version
  (``CategorizationRepository.item_results``) and the manual corrections
  (``CategorizationRepository.corrections``).

The items and their transaction key come from
``quicken_helper.categorization.matched_items.matched_items``: an unmatched
order yields no item, and every item of an order carries the transaction of
its lowest-position charge or implied target. The join to the categorizer
results is made here, on the item reference. This module imports no order
import service, constructs no transaction, and edits no upstream state.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING

from quicken_helper.categorization.exclusion import (
    CandidateItem,
    EligibleItem,
    classify_item,
)
from quicken_helper.categorization.matched_items import item_ref, matched_items
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.grocery.model import GroceryItem

if TYPE_CHECKING:
    from quicken_helper.categorization.repository import CategorizationRepository
    from quicken_helper.orders.match_repository import MatchRepository
    from quicken_helper.orders.model import Order, OrderItem
    from quicken_helper.orders.repository import OrderRepository

__all__ = ["GROCERY_CATEGORY", "GroceryEligibility", "OrdersGroceryItemSource"]

GROCERY_CATEGORY = "Food: Groceries"

# The income set of a run without a loaded category list, as ``categorize.run``
# passes it.
_NO_INCOME_CATEGORIES: frozenset[str] = frozenset()


@dataclass(frozen=True)
class GroceryEligibility:
    """The eligibility handle of one grocery item, for the judge.

    The pure core carries the handle as an opaque value; only this module
    and the judge adapter know its type.

    Attributes:
        item: The upstream eligible item, produced by ``classify_item`` from
            the real matched transaction.
        purchase_date: The order date of the item.
    """

    item: EligibleItem
    purchase_date: date


def _in_range(day: date, date_from: date | None, date_to: date | None) -> bool:
    """Return whether ``day`` lies inside the inclusive range.

    Args:
        day: The date to test.
        date_from: Inclusive start, or ``None`` for no lower bound.
        date_to: Inclusive end, or ``None`` for no upper bound.

    Returns:
        bool: ``True`` when ``day`` is on or between the given ends.
    """
    if date_from is not None and day < date_from:
        return False
    return date_to is None or day <= date_to


def _eligibility(
    candidate: CandidateItem,
    purchase_date: date,
    transaction: object | None,
) -> GroceryEligibility | None:
    """Build the eligibility handle of one item from its loaded transaction.

    Args:
        candidate: The item before exclusion.
        purchase_date: The order date.
        transaction: The loaded transaction of the item's transaction key, or
            ``None`` when it is not loaded.

    Returns:
        GroceryEligibility | None: The handle when the transaction is loaded
        and ``classify_item`` returns an eligible item; otherwise ``None``
        (no loaded transaction, a transfer, or income).
    """
    if not isinstance(transaction, ITransaction):
        return None
    result = classify_item(candidate, transaction, _NO_INCOME_CATEGORIES)
    if not isinstance(result, EligibleItem):
        return None
    return GroceryEligibility(item=result, purchase_date=purchase_date)


class OrdersGroceryItemSource:
    """Grocery item source bound to the orders and categorization storage.

    Purpose: supply the analysis with the grocery-categorized items of
    matched orders in a date range.

    Responsibilities: the join of orders, matches, results, and corrections,
    the date filter, the field mapping to ``GroceryItem``, and the
    eligibility handle. It writes nothing.

    Usage: construct with accessors of the three repositories and a callable
    that returns the active category-definition version; the analysis calls
    ``grocery_items`` once per run. No accessor is called at construction.

    Flow of ``grocery_items``: read the four stored collections; derive the
    matched items; drop refund entries; keep an item whose effective category
    (the manual correction when one exists, otherwise the stored result) is
    ``Food: Groceries`` and whose order date is in the range; map its fields.

    Invariants: the returned items are in order sequence and, inside an
    order, in item position.

    Side effects: four read transactions per call.
    """

    def __init__(
        self,
        *,
        orders: Callable[[], OrderRepository],
        matches: Callable[[], MatchRepository],
        categorization: Callable[[], CategorizationRepository],
        definition_version: Callable[[], str],
    ) -> None:
        """Store the accessors without calling them.

        Args:
            orders: Returns the order repository.
            matches: Returns the match repository.
            categorization: Returns the categorization repository.
            definition_version: Returns the version of the active category
                definition (its content hash).

        Returns:
            None
        """
        self._orders = orders
        self._matches = matches
        self._categorization = categorization
        self._definition_version = definition_version

    def grocery_items(
        self,
        date_from: date | None,
        date_to: date | None,
        transactions: Mapping[str, object],
    ) -> Sequence[GroceryItem]:
        """Return the grocery items whose order date lies in the range.

        Args:
            date_from: Inclusive start date, or ``None`` for no lower bound.
            date_to: Inclusive end date, or ``None`` for no upper bound.
            transactions: The loaded transactions by transaction key; an item
                whose key is absent gets no eligibility handle.

        Returns:
            Sequence[GroceryItem]: The items, each with its transaction key.

        Raises:
            StorageUnavailableError: When an accessor cannot reach storage.
        """
        orders = self._orders().list_orders()
        matches = self._matches().list_matches()
        categorization = self._categorization()
        results = categorization.item_results(self._definition_version())
        corrections = categorization.corrections()
        # Stored category of each item reference for the active version.
        stored = {result.item_ref: result.category for result in results}
        located: dict[str, tuple[Order, int, OrderItem]] = {}
        # Index every order item by its reference, so that a matched item
        # finds its order and position without parsing the reference text.
        for order in orders:
            for position, order_item in enumerate(order.items):
                reference = item_ref(order.retailer, order.order_id, position)
                located[reference] = (order, position, order_item)
        items: list[GroceryItem] = []
        # Keep the matched, grocery-categorized items of the date range.
        for matched in matched_items(orders, matches):
            candidate = matched.candidate
            # A refund entry describes a returned item, not a purchase line.
            if candidate.is_refund:
                continue
            reference = candidate.item_ref
            # A manual correction overrides the stored result of its item.
            category = corrections.get(reference, stored.get(reference))
            order, position, order_item = located[reference]
            if category != GROCERY_CATEGORY or not _in_range(
                order.order_date, date_from, date_to
            ):
                continue
            items.append(
                GroceryItem(
                    order_key=f"{order.retailer}:{order.order_id}",
                    item_sequence=position,
                    description=order_item.description,
                    merchant=order.retailer,
                    quantity=order_item.quantity,
                    unit_price=order_item.unit_price,
                    line_total=order_item.line_total,
                    returned=order_item.returned,
                    purchase_date=order.order_date,
                    transaction_key=matched.transaction_id,
                    eligibility=_eligibility(
                        candidate,
                        order.order_date,
                        transactions.get(matched.transaction_id),
                    ),
                )
            )
        return items
