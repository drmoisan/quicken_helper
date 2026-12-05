"""In-memory fakes for the split review service tests.

``FakeReviewSources`` stands in for the stored orders, matches, results,
corrections, category list, and the record-correction call; ``SteppingClock``
returns a fixed time advanced by one minute per call. Every value is synthetic.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence, Set
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from quicken_helper.splits.service import ReviewSources

if TYPE_CHECKING:
    from quicken_helper.categorization.records import ItemResult
    from quicken_helper.orders.match_repository import MatchRow
    from quicken_helper.orders.model import Order

CATEGORY_NAMES = frozenset({"Groceries", "Household", "Garden"})


class SteppingClock:
    """A clock that advances one minute per call from a fixed start."""

    def __init__(self) -> None:
        """Start at a fixed time."""
        self.calls = 0

    def __call__(self) -> datetime:
        """Return the next time."""
        self.calls += 1
        return datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=self.calls)


class FakeReviewSources:
    """In-memory upstream sources; corrections are recorded like the categorizer."""

    def __init__(
        self,
        *,
        orders: Sequence[Order],
        matches: Sequence[MatchRow],
        results: Sequence[ItemResult],
    ) -> None:
        """Store the synthetic upstream state."""
        self.order_list = list(orders)
        self.match_list = list(matches)
        self.result_list = list(results)
        self.correction_map: dict[str, str] = {}
        self.recorded: list[tuple[str, str, str, str]] = []

    def orders(self) -> Sequence[Order]:
        """Return the stored orders."""
        return self.order_list

    def matches(self) -> Sequence[MatchRow]:
        """Return the stored matches."""
        return self.match_list

    def results(self) -> Sequence[ItemResult]:
        """Return the stored results."""
        return self.result_list

    def corrections(self) -> Mapping[str, str]:
        """Return the recorded corrections."""
        return dict(self.correction_map)

    def category_names(self) -> Set[str]:
        """Return the valid category names."""
        return CATEGORY_NAMES

    def record_correction(
        self, item_key: str, description: str, merchant: str, category: str
    ) -> object:
        """Record the call and store the correction."""
        self.recorded.append((item_key, description, merchant, category))
        self.correction_map[item_key] = category
        return None

    def as_sources(self) -> ReviewSources:
        """Return the fake as ``ReviewSources``."""
        return ReviewSources(
            orders=self.orders,
            matches=self.matches,
            results=self.results,
            corrections=self.corrections,
            category_names=self.category_names,
            record_correction=self.record_correction,
        )
