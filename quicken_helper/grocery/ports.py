"""Narrow Protocols that the grocery core depends on.

The pure core (``analysis.py``, ``baseline.py``) reaches order items, the
judgment model, price sources, storage, and the list file only through these
Protocols. The adapters that bind them to upstream packages live in separate
modules, so this module imports only the grocery value types.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from typing import Protocol

from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineQuery,
    GroceryCorrection,
    GroceryItem,
    GroceryLine,
    GroceryLists,
    JudgmentRequest,
    JudgmentResult,
    LoadedLists,
    PriceCacheEntry,
    TransactionSummary,
)

__all__ = [
    "BaselinePriceSource",
    "GroceryItemSource",
    "GroceryJudge",
    "GroceryListStore",
    "GroceryRepository",
]


class GroceryItemSource(Protocol):
    """Supplies the grocery-categorized order items of matched orders."""

    def grocery_items(
        self,
        date_from: date | None,
        date_to: date | None,
        transactions: Mapping[str, object],
    ) -> Sequence[GroceryItem]:
        """Return the grocery items whose purchase date lies in the range.

        Args:
            date_from: Inclusive start date, or ``None`` for no lower bound.
            date_to: Inclusive end date, or ``None`` for no upper bound.
            transactions: Opaque mapping of the loaded transactions by
                transaction key, used to build each item's eligibility handle.

        Returns:
            Sequence[GroceryItem]: The items, each with its transaction key.
        """
        ...


class GroceryJudge(Protocol):
    """Classifies an item that matches no list entry."""

    def judge(
        self, request: JudgmentRequest, eligibility: object | None
    ) -> JudgmentResult:
        """Return the judgment for one item.

        Args:
            request: Description and merchant; nothing else is sent.
            eligibility: The item's opaque eligibility handle, or ``None``.

        Returns:
            JudgmentResult: The classification; low confidence when no
            judgment could be obtained. The method never prompts.
        """
        ...


class BaselinePriceSource(Protocol):
    """One step of the baseline price chain."""

    def lookup(self, query: BaselineQuery) -> BaselinePrice | None:
        """Return the price of the queried item, or ``None`` when unknown.

        Args:
            query: Baseline name, optional BLS mapping, and purchase date.

        Returns:
            BaselinePrice | None: The price with its source and period.
        """
        ...


class GroceryRepository(Protocol):
    """Storage of analysis results, caches, and corrections."""

    def store_transaction(
        self, summary: TransactionSummary, lines: Sequence[GroceryLine]
    ) -> None:
        """Replace the item rows and the summary row of one transaction key.

        Args:
            summary: The summary row, keyed by transaction key.
            lines: The complete item rows of the transaction, keyed by order
                key and item sequence.

        Returns:
            None. The rows and the summary are upserted, and the stored item
            rows of the summary's transaction key that are absent from
            ``lines`` are removed, all by this one operation.
        """
        ...

    def delete_transactions(self, transaction_keys: Sequence[str]) -> None:
        """Remove the summary rows and the item rows of transaction keys.

        Args:
            transaction_keys: The transaction keys to remove; an empty
                sequence writes nothing.

        Returns:
            None. The summaries and the item rows of the keys are removed by
            this one operation.
        """
        ...

    def item_lines(self) -> Sequence[GroceryLine]:
        """Return every stored item row."""
        ...

    def transaction_summaries(self) -> Sequence[TransactionSummary]:
        """Return every stored summary row."""
        ...

    def cached_prices(self, source: str, series_id: str) -> Sequence[PriceCacheEntry]:
        """Return the cached prices of one series.

        Args:
            source: Price source name.
            series_id: Series identifier.

        Returns:
            Sequence[PriceCacheEntry]: The cached periods, in any order.
        """
        ...

    def put_cached_price(self, entry: PriceCacheEntry) -> None:
        """Upsert one cached price, keyed by source, series, year, and period.

        Args:
            entry: The value to cache.

        Returns:
            None
        """
        ...

    def get_judgment(
        self, normalized_description: str, merchant: str, list_version: str
    ) -> JudgmentResult | None:
        """Return the cached judgment of the key, or ``None``.

        Args:
            normalized_description: Normalized item text.
            merchant: Merchant name.
            list_version: Version of the list file.

        Returns:
            JudgmentResult | None: The cached judgment.
        """
        ...

    def put_judgment(
        self,
        normalized_description: str,
        merchant: str,
        list_version: str,
        result: JudgmentResult,
    ) -> None:
        """Cache one judgment under the key.

        Args:
            normalized_description: Normalized item text.
            merchant: Merchant name.
            list_version: Version of the list file.
            result: The judgment to cache.

        Returns:
            None
        """
        ...

    def add_correction(self, correction: GroceryCorrection) -> None:
        """Record one user correction.

        Args:
            correction: The correction to record.

        Returns:
            None
        """
        ...

    def corrections(self) -> Sequence[GroceryCorrection]:
        """Return the recorded corrections in insertion order."""
        ...


class GroceryListStore(Protocol):
    """Access to the working list file."""

    def load(self) -> LoadedLists:
        """Return the active lists and the validation error of a rejected file."""
        ...

    def save(self, lists: GroceryLists) -> None:
        """Write ``lists`` as the working list file.

        Args:
            lists: The lists to store.

        Returns:
            None
        """
        ...
