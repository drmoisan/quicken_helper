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

The eligibility handle of an item comes from ``classify_item`` when the
matched transaction is loaded, and otherwise from the stored categorizer
result of the item through ``eligible_from_stored_result``, so that an
analysis started without a loaded QIF can still ask for a judgment.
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
    eligible_from_stored_result,
)
from quicken_helper.categorization.matched_items import item_ref, matched_items
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.grocery.model import GroceryItem

if TYPE_CHECKING:
    from quicken_helper.categorization.records import ItemResult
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
            the loaded matched transaction, or by
            ``eligible_from_stored_result`` from the stored categorizer
            result when the transaction is not loaded.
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
    stored_result: ItemResult | None,
) -> GroceryEligibility | None:
    """Build the eligibility handle of one item.

    Args:
        candidate: The item before exclusion.
        purchase_date: The order date.
        transaction: The value of the loaded-transactions mapping for the
            item's transaction key, or ``None`` when the key is absent.
        stored_result: The stored categorizer result of the item for the
            active definition version, or ``None`` when there is none.

    Returns:
        GroceryEligibility | None: The handle of an eligible item; ``None``
        when the live decision excludes the item, when the stored result
        records an exclusion, or when the transaction is not loaded and no
        result is stored.
    """
    eligible: EligibleItem | None
    # Source of the decision. A loaded transaction gives the live
    # ``classify_item`` decision, which governs: an excluded outcome gives no
    # handle and the stored result is not consulted. Without a loaded
    # transaction (no QIF is loaded when the view starts the analysis, or
    # the mapping value is no transaction) the stored categorizer result
    # stands in, because upstream stored it only after ``classify_item`` ran
    # on the real transaction.
    if isinstance(transaction, ITransaction):
        decision = classify_item(candidate, transaction, _NO_INCOME_CATEGORIES)
        eligible = decision if isinstance(decision, EligibleItem) else None
    elif stored_result is None:
        eligible = None
    else:
        eligible = eligible_from_stored_result(
            candidate,
            result_item_ref=stored_result.item_ref,
            excluded_reason=stored_result.excluded_reason,
        )
    if eligible is None:
        return None
    return GroceryEligibility(item=eligible, purchase_date=purchase_date)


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
                whose key is absent gets its eligibility handle from its
                stored categorizer result, if it has one.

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
        # Stored result of each item reference for the active version.
        stored = {result.item_ref: result for result in results}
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
            stored_result = stored.get(reference)
            # A manual correction overrides the stored category of its item.
            category = corrections.get(
                reference, None if stored_result is None else stored_result.category
            )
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
                        stored_result,
                    ),
                )
            )
        return items
