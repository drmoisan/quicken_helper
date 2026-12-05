"""Shared harness for the grocery analysis and report tests.

Every description, merchant, key, and amount is invented.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from quicken_helper.grocery.analysis import GroceryAnalysisService
from quicken_helper.grocery.baseline import BaselineResolver
from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineSource,
    ClassSource,
    GroceryClass,
    GroceryItem,
    GroceryLine,
    GroceryLists,
    JudgmentResult,
    LineBuckets,
    OverrideStatus,
    TransactionBuckets,
    TransactionSummary,
)
from tests.grocery.grocery_fakes import (
    PURCHASE_DATE,
    FakeItemSource,
    FakeJudge,
    FakeListStore,
    FakePriceSource,
    FakeRepository,
)
from tests.grocery.grocery_lists_support import default_lists

UNLISTED = "synthetic widget snack"
OVERRIDES = OverrideStatus(
    path="synthetic/overrides.json", present=False, valid=True, entry_count=0, errors=()
)
EGGS_PRICE = BaselinePrice(
    source=BaselineSource.BLS,
    unit_price=Decimal("3.00"),
    unit="dozen",
    period="2026-01",
)


@dataclass
class Harness:
    """A service over fakes, with the fakes exposed for assertions."""

    service: GroceryAnalysisService
    source: FakeItemSource
    judge: FakeJudge
    repository: FakeRepository
    store: FakeListStore
    prices: FakePriceSource

    def line(self, sequence: int = 0) -> GroceryLine:
        """Return the stored line of the default order at ``sequence``."""
        return self.repository.lines[("example-retailer:SYN-ORDER-0001", sequence)]


def harness(
    items: Sequence[GroceryItem] = (),
    *,
    lists: GroceryLists | None = None,
    answers: dict[str, JudgmentResult] | None = None,
    prices: dict[str, BaselinePrice] | None = None,
    enabled: bool = True,
    error: str | None = None,
) -> Harness:
    """Build a service over fakes that hold the given items and answers."""
    source = FakeItemSource(items=items)
    judge = FakeJudge(answers=dict(answers or {}))
    repository = FakeRepository()
    store = FakeListStore(lists=lists or default_lists(), error=error)
    price_source = FakePriceSource(prices=dict(prices or {}))
    service = GroceryAnalysisService(
        item_source=source,
        judge=judge,
        repository=repository,
        list_store=store,
        resolver=BaselineResolver([price_source]),
        enabled=lambda: enabled,
        overrides_status=lambda: OVERRIDES,
    )
    return Harness(
        service=service,
        source=source,
        judge=judge,
        repository=repository,
        store=store,
        prices=price_source,
    )


def stored_line(
    transaction_key: str,
    *,
    sequence: int = 0,
    description: str = "synthetic item",
    necessary: str = "0",
    premium: str = "0",
    discretionary: str = "0",
    order_key: str = "example-retailer:SYN-ORDER-0001",
) -> GroceryLine:
    """Build a stored line whose line total is the sum of its buckets."""
    amounts = (Decimal(necessary), Decimal(premium), Decimal(discretionary))
    is_necessary = amounts[2] == 0
    return GroceryLine(
        order_key=order_key,
        item_sequence=sequence,
        transaction_key=transaction_key,
        description=description,
        normalized_description=description,
        canonical=None,
        classification=(
            GroceryClass.NECESSARY if is_necessary else GroceryClass.DISCRETIONARY
        ),
        class_source=ClassSource.LIST,
        is_deposit=False,
        baseline_source=BaselineSource.ESTIMATED if is_necessary else None,
        baseline_unit_price=None,
        baseline_unit=None,
        baseline_period=None,
        quantity=Decimal("1"),
        pack_size=None,
        pack_unit=None,
        buckets=LineBuckets(
            actual=amounts[0] + amounts[1] + amounts[2],
            necessary=amounts[0],
            premium=amounts[1],
            discretionary=amounts[2],
        ),
        flags=(),
        list_version="synthetic-version",
    )


def stored_summary(
    transaction_key: str,
    *,
    purchase_date: date = PURCHASE_DATE,
    necessary: str = "0",
    premium: str = "0",
    discretionary: str = "0",
    status: str = "ok",
    merchant: str = "Example Market",
) -> TransactionSummary:
    """Build a stored summary whose subtotal is the sum of its buckets."""
    amounts = (Decimal(necessary), Decimal(premium), Decimal(discretionary))
    return TransactionSummary(
        transaction_key=transaction_key,
        order_key="example-retailer:SYN-ORDER-0001",
        purchase_date=purchase_date,
        merchant=merchant,
        buckets=TransactionBuckets(
            subtotal=amounts[0] + amounts[1] + amounts[2],
            necessary=amounts[0],
            premium=amounts[1],
            discretionary=amounts[2],
            status=status,
        ),
    )
