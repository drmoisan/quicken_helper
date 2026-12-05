"""Frozen record types of the split review store and service.

``SplitReviewRepository`` returns ``SplitBuildRecord`` values with their
``StoredSplit`` lines and ``StoredItemAllocation`` items, and stores a
``BuildWrite``. ``ReviewService`` takes its upstream reads as
``ReviewSources``, shares one read as ``ReviewInputs``, and returns
``ReviewRow`` values with ``ReviewItemView`` items. The types hold no behavior
beyond small derived properties and perform no I/O; they live apart from the
repository and the service so that each module stays small.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence, Set
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from quicken_helper.categorization.records import ItemResult
    from quicken_helper.orders.match_repository import MatchRow
    from quicken_helper.orders.model import Order
    from quicken_helper.splits.flags import SplitMode
    from quicken_helper.splits.model import BuildResult, ItemCategory

__all__ = [
    "BuildWrite",
    "ReviewInputs",
    "ReviewItemView",
    "ReviewRow",
    "ReviewSources",
    "ReviewState",
    "SplitBuildRecord",
    "StoredItemAllocation",
    "StoredSplit",
]

type ReviewState = Literal["pending", "flagged", "approved"]


@dataclass(frozen=True, kw_only=True)
class StoredItemAllocation:
    """One stored item allocation behind a split.

    Attributes:
        item_key: The categorizer ``item_ref`` or ``refund_ref`` string.
        amount: The signed allocated amount with two places.
    """

    item_key: str
    amount: Decimal


@dataclass(frozen=True, kw_only=True)
class StoredSplit:
    """One stored split line (SB18).

    Attributes:
        position: The output position, from 0.
        category: The category name, untruncated.
        tag: The tag; empty when none.
        memo: The memo.
        amount: The signed amount with two places.
        items: The item allocations behind the split, in item-key order.
    """

    position: int
    category: str
    tag: str
    memo: str
    amount: Decimal
    items: tuple[StoredItemAllocation, ...]

    @property
    def item_keys(self) -> tuple[str, ...]:
        """Return the keys of the items behind this split."""
        return tuple(allocation.item_key for allocation in self.items)


@dataclass(frozen=True, kw_only=True)
class SplitBuildRecord:
    """One stored build of a matched transaction with its splits.

    Attributes:
        transaction_key: The stable key of the matched transaction.
        retailer: The retailer of the matched order.
        order_id: The matched order identifier.
        transaction_amount: The signed transaction amount.
        transaction_date: The transaction date from the loaded QIF, or ``None``.
        payee: The payee from the loaded QIF; never logged.
        split_mode: The split mode the build used.
        input_fingerprint: The SB22 fingerprint of the build input.
        review_state: ``pending``, ``flagged``, or ``approved``.
        flag_reasons: The flag reason codes in declaration order.
        built_at: The ISO 8601 UTC time of the last write of the build.
        approved_at: The ISO 8601 UTC approval time, or ``None``.
        splits: The splits in position order; empty for a no-split build.
    """

    transaction_key: str
    retailer: str
    order_id: str
    transaction_amount: Decimal
    transaction_date: date | None
    payee: str
    split_mode: str
    input_fingerprint: str
    review_state: ReviewState
    flag_reasons: tuple[str, ...]
    built_at: str
    approved_at: str | None
    splits: tuple[StoredSplit, ...]

    @property
    def has_splits(self) -> bool:
        """Return whether the build stored any split."""
        return bool(self.splits)


@dataclass(frozen=True, kw_only=True)
class BuildWrite:
    """Everything ``SplitReviewRepository.save_build`` stores for one transaction.

    Attributes:
        transaction_key: The stable key of the matched transaction.
        retailer: The retailer of the matched order.
        order_id: The matched order identifier.
        transaction_amount: The signed transaction amount.
        transaction_date: The transaction date, or ``None``.
        payee: The payee of the loaded QIF transaction.
        split_mode: The split mode of the build.
        input_fingerprint: The SB22 fingerprint of the build input.
        result: The output of ``build_splits``.
    """

    transaction_key: str
    retailer: str
    order_id: str
    transaction_amount: Decimal
    transaction_date: date | None
    payee: str
    split_mode: SplitMode
    input_fingerprint: str
    result: BuildResult


@dataclass(frozen=True, kw_only=True)
class ReviewSources:
    """The upstream reads and the correction call the service depends on.

    Attributes:
        orders: Returns every stored order.
        matches: Returns every stored match.
        results: Returns the categorization results of the active category
            definition version, of every transaction.
        corrections: Returns the manual category of each corrected item.
        category_names: Returns the valid category names (A5).
        record_correction: Records a manual correction as
            ``(item_ref, description, merchant, category)``.
    """

    orders: Callable[[], Sequence[Order]]
    matches: Callable[[], Sequence[MatchRow]]
    results: Callable[[], Sequence[ItemResult]]
    corrections: Callable[[], Mapping[str, str]]
    category_names: Callable[[], Set[str]]
    record_correction: Callable[[str, str, str, str], object]


@dataclass(frozen=True, kw_only=True)
class ReviewInputs:
    """One read of the upstream sources, shared by the builds of one request.

    Attributes:
        orders: The stored orders keyed by (retailer, order id).
        matches: The stored matches keyed by transaction key.
        categories: The categorization of each item reference with the
            corrections overlaid.
    """

    orders: Mapping[tuple[str, str], Order]
    matches: Mapping[str, MatchRow]
    categories: Mapping[str, ItemCategory]

    @property
    def transaction_keys(self) -> tuple[str, ...]:
        """Return the keys of every matched transaction in ordinal order."""
        return tuple(sorted(self.matches))


@dataclass(frozen=True, kw_only=True)
class ReviewItemView:
    """One item of a review row.

    Attributes:
        item_key: The categorizer ``item_ref`` or ``refund_ref`` string.
        description: The item name.
        category: The item's category, or ``None`` when it has none.
        amount: The signed allocation of the item, or ``None`` when the item
            is behind no split.
        flags: The item flag codes.
    """

    item_key: str
    description: str
    category: str | None
    amount: Decimal | None
    flags: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class ReviewRow:
    """One stored build with the items in its scope.

    Attributes:
        record: The stored build with its splits.
        items: The items in order-line sequence; empty when the match or the
            order is no longer stored.
    """

    record: SplitBuildRecord
    items: tuple[ReviewItemView, ...]
