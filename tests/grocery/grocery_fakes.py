"""In-memory fakes of the grocery ports and synthetic item builders.

Every value is invented. The fakes record their calls so tests can assert
what the code under test asked of each port.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineQuery,
    GroceryClass,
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

PURCHASE_DATE = date(2026, 1, 15)


def d(text: str) -> Decimal:
    """Return ``text`` as a ``Decimal``."""
    return Decimal(text)


def make_item(
    description: str,
    *,
    sequence: int = 0,
    line_total: str | None = "1.00",
    quantity: str = "1",
    unit_price: str | None = "1.00",
    order_key: str = "example-retailer:SYN-ORDER-0001",
    transaction_key: str = "txn-0001",
    merchant: str = "Example Market",
    returned: bool = False,
    purchase_date: date = PURCHASE_DATE,
    eligibility: object | None = None,
) -> GroceryItem:
    """Build one synthetic grocery item with defaults for every field."""
    return GroceryItem(
        order_key=order_key,
        item_sequence=sequence,
        description=description,
        merchant=merchant,
        quantity=Decimal(quantity),
        unit_price=None if unit_price is None else Decimal(unit_price),
        line_total=None if line_total is None else Decimal(line_total),
        returned=returned,
        purchase_date=purchase_date,
        transaction_key=transaction_key,
        eligibility=eligibility,
    )


@dataclass
class FakeItemSource:
    """Item source that returns fixed items and records each request."""

    items: Sequence[GroceryItem] = ()
    requests: list[tuple[date | None, date | None, Mapping[str, object]]] = field(
        default_factory=list[tuple[date | None, date | None, Mapping[str, object]]]
    )

    def grocery_items(
        self,
        date_from: date | None,
        date_to: date | None,
        transactions: Mapping[str, object],
    ) -> Sequence[GroceryItem]:
        """Record the request and return the fixed items."""
        self.requests.append((date_from, date_to, transactions))
        return self.items


@dataclass
class FakeJudge:
    """Judge that answers from a mapping by description and records calls."""

    answers: dict[str, JudgmentResult] = field(
        default_factory=dict[str, JudgmentResult]
    )
    default: JudgmentResult = JudgmentResult(classification=GroceryClass.DISCRETIONARY)
    calls: list[tuple[object, object | None]] = field(
        default_factory=list[tuple[object, object | None]]
    )

    def judge(
        self, request: JudgmentRequest, eligibility: object | None
    ) -> JudgmentResult:
        """Record the call and return the configured answer."""
        self.calls.append((request, eligibility))
        return self.answers.get(request.description, self.default)


@dataclass
class FakePriceSource:
    """Price source that answers from a mapping by query name."""

    prices: dict[str, BaselinePrice] = field(default_factory=dict[str, BaselinePrice])
    queries: list[BaselineQuery] = field(default_factory=list[BaselineQuery])

    def lookup(self, query: BaselineQuery) -> BaselinePrice | None:
        """Record the query and return the configured price, if any."""
        self.queries.append(query)
        return self.prices.get(query.name)


@dataclass
class FakeRepository:
    """Repository that keeps every row in memory, keyed as the real one."""

    lines: dict[tuple[str, int], GroceryLine] = field(
        default_factory=dict[tuple[str, int], GroceryLine]
    )
    summaries: dict[str, TransactionSummary] = field(
        default_factory=dict[str, TransactionSummary]
    )
    store_calls: list[tuple[TransactionSummary, tuple[GroceryLine, ...]]] = field(
        default_factory=list[tuple[TransactionSummary, tuple[GroceryLine, ...]]]
    )
    prices: dict[tuple[str, str, int, str], PriceCacheEntry] = field(
        default_factory=dict[tuple[str, str, int, str], PriceCacheEntry]
    )
    judgments: dict[tuple[str, str, str], JudgmentResult] = field(
        default_factory=dict[tuple[str, str, str], JudgmentResult]
    )
    correction_rows: list[GroceryCorrection] = field(
        default_factory=list[GroceryCorrection]
    )

    delete_calls: list[tuple[str, ...]] = field(default_factory=list[tuple[str, ...]])

    def store_transaction(
        self, summary: TransactionSummary, lines: Sequence[GroceryLine]
    ) -> None:
        """Record the call and replace the summary and lines of its key."""
        self.store_calls.append((summary, tuple(lines)))
        self.summaries[summary.transaction_key] = summary
        kept = {(line.order_key, line.item_sequence) for line in lines}
        # Remove the stored lines of the transaction key that the new line
        # set no longer holds, as the real repository does.
        for key, stored in list(self.lines.items()):
            if stored.transaction_key == summary.transaction_key and key not in kept:
                del self.lines[key]
        # Upsert each line under its order key and item sequence.
        for line in lines:
            self.lines[(line.order_key, line.item_sequence)] = line

    def delete_transactions(self, transaction_keys: Sequence[str]) -> None:
        """Record the call and remove the summaries and lines of the keys."""
        self.delete_calls.append(tuple(transaction_keys))
        # Remove the summary of each key; a key without one is ignored.
        for transaction_key in transaction_keys:
            self.summaries.pop(transaction_key, None)
        # Keep only the lines of the other transaction keys.
        self.lines = {
            key: line
            for key, line in self.lines.items()
            if line.transaction_key not in transaction_keys
        }

    def item_lines(self) -> Sequence[GroceryLine]:
        """Return the stored lines."""
        return tuple(self.lines.values())

    def transaction_summaries(self) -> Sequence[TransactionSummary]:
        """Return the stored summaries."""
        return tuple(self.summaries.values())

    def cached_prices(self, source: str, series_id: str) -> Sequence[PriceCacheEntry]:
        """Return the cached entries of one series."""
        # Keep the entries whose source and series match the request.
        return tuple(
            entry
            for entry in self.prices.values()
            if entry.source == source and entry.series_id == series_id
        )

    def put_cached_price(self, entry: PriceCacheEntry) -> None:
        """Upsert one cache entry."""
        key = (entry.source, entry.series_id, entry.year, entry.period)
        self.prices[key] = entry

    def get_judgment(
        self, normalized_description: str, merchant: str, list_version: str
    ) -> JudgmentResult | None:
        """Return the cached judgment of the key."""
        return self.judgments.get((normalized_description, merchant, list_version))

    def put_judgment(
        self,
        normalized_description: str,
        merchant: str,
        list_version: str,
        result: JudgmentResult,
    ) -> None:
        """Cache one judgment."""
        self.judgments[(normalized_description, merchant, list_version)] = result

    def add_correction(self, correction: GroceryCorrection) -> None:
        """Record one correction."""
        self.correction_rows.append(correction)

    def corrections(self) -> Sequence[GroceryCorrection]:
        """Return the recorded corrections."""
        return tuple(self.correction_rows)


@dataclass
class FakeListStore:
    """List store that holds the lists in memory and records saves."""

    lists: GroceryLists
    error: str | None = None
    saved: list[GroceryLists] = field(default_factory=list[GroceryLists])

    def load(self) -> LoadedLists:
        """Return the held lists with the configured error."""
        return LoadedLists(lists=self.lists, error=self.error)

    def save(self, lists: GroceryLists) -> None:
        """Record the save and make ``lists`` the held lists."""
        self.saved.append(lists)
        self.lists = lists
