"""Value types of the grocery analysis.

Every type is a frozen dataclass with keyword-only construction. Every amount
and price is a ``decimal.Decimal`` that is checked at construction, so a value
that exists holds no ``float`` and no negative amount. The module imports no
other grocery module and no upstream package.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

__all__ = [
    "FLAG_LOW_CONFIDENCE",
    "FLAG_ORPHAN_DEPOSIT",
    "REASON_SIZE_UNPARSED",
    "REASON_UNIT_MISMATCH",
    "REASON_WEIGHT_UNIT_UNKNOWN",
    "REVIEW_FLAG",
    "STATUS_MISMATCH",
    "STATUS_OK",
    "BaselineMapping",
    "BaselinePrice",
    "BaselineQuery",
    "BaselineSource",
    "ClassSource",
    "GroceryClass",
    "GroceryCorrection",
    "GroceryItem",
    "GroceryLine",
    "GroceryLists",
    "JudgmentRequest",
    "JudgmentResult",
    "LineBuckets",
    "ListEntry",
    "LoadedLists",
    "OverrideStatus",
    "PriceCacheEntry",
    "TransactionBuckets",
    "TransactionSummary",
    "require_amount",
]

REVIEW_FLAG = "review"
FLAG_LOW_CONFIDENCE = "low_confidence"
FLAG_ORPHAN_DEPOSIT = "orphan_deposit"
REASON_SIZE_UNPARSED = "size_unparsed"
REASON_UNIT_MISMATCH = "unit_mismatch"
REASON_WEIGHT_UNIT_UNKNOWN = "weight_unit_unknown"
STATUS_OK = "ok"
STATUS_MISMATCH = "mismatch"

_ZERO = Decimal("0")


def require_amount(value: object, name: str, *, optional: bool = False) -> None:
    """Check that ``value`` is a non-negative ``Decimal``.

    Args:
        value: The candidate amount or price.
        name: Field name used in the error message.
        optional: When ``True``, ``None`` is accepted.

    Returns:
        None

    Raises:
        TypeError: When ``value`` is not a ``Decimal`` (or an accepted ``None``).
        ValueError: When ``value`` is negative or not finite.
    """
    if value is None and optional:
        return
    if not isinstance(value, Decimal):
        raise TypeError(f"{name} must be a Decimal")
    if not value.is_finite() or value < _ZERO:
        raise ValueError(f"{name} must be a finite, non-negative Decimal")


class GroceryClass(Enum):
    """Classification of a grocery item."""

    NECESSARY = "necessary"
    DISCRETIONARY = "discretionary"


class ClassSource(Enum):
    """Source tag of a classification: the list file or a judgment."""

    LIST = "List"
    JUDGMENT = "Judgment"


class BaselineSource(Enum):
    """Origin of the baseline price of a necessary line."""

    OVERRIDE = "override"
    BLS = "bls"
    ESTIMATED = "estimated"


@dataclass(frozen=True, kw_only=True)
class GroceryItem:
    """One grocery-categorized order item supplied by the item source.

    Attributes:
        order_key: Retailer, a colon, and the order identifier.
        item_sequence: Zero-based position of the item in its order.
        description: Item text as stored.
        merchant: Merchant or retailer name.
        quantity: Quantity, possibly fractional for weighed goods.
        unit_price: Unit price, or ``None`` when the source omits it.
        line_total: Pre-tax line amount, or ``None`` when omitted.
        returned: ``True`` when the item was returned.
        purchase_date: Date of the order.
        transaction_key: Key of the matched transaction.
        eligibility: Opaque handle that the item source supplies for the judge;
            the pure core never inspects it.
    """

    order_key: str
    item_sequence: int
    description: str
    merchant: str
    quantity: Decimal
    unit_price: Decimal | None
    line_total: Decimal | None
    returned: bool
    purchase_date: date
    transaction_key: str
    eligibility: object | None = None

    def __post_init__(self) -> None:
        """Enforce the amount rules of the item.

        Raises:
            TypeError: When an amount is not a ``Decimal`` (or an accepted ``None``).
            ValueError: When an amount is negative.
        """
        require_amount(self.quantity, "quantity")
        require_amount(self.unit_price, "unit_price", optional=True)
        require_amount(self.line_total, "line_total", optional=True)


@dataclass(frozen=True, kw_only=True)
class LineBuckets:
    """The partition of one line total into the three buckets.

    The type checks each amount but not the partition, because the transaction
    check must be able to read an inconsistent stored row and report it.

    Attributes:
        actual: The line total.
        necessary: Part at or below the baseline.
        premium: Part paid above the baseline.
        discretionary: Discretionary part.
    """

    actual: Decimal
    necessary: Decimal
    premium: Decimal
    discretionary: Decimal

    def __post_init__(self) -> None:
        """Enforce the amount rules of the four fields.

        Raises:
            TypeError: When an amount is not a ``Decimal``.
            ValueError: When an amount is negative.
        """
        require_amount(self.actual, "actual")
        require_amount(self.necessary, "necessary")
        require_amount(self.premium, "premium")
        require_amount(self.discretionary, "discretionary")


@dataclass(frozen=True, kw_only=True)
class TransactionBuckets:
    """Bucket sums of one transaction with the result of the partition check.

    Attributes:
        subtotal: Sum of the line totals.
        necessary: Sum of the necessary amounts.
        premium: Sum of the premium amounts.
        discretionary: Sum of the discretionary amounts.
        status: ``ok`` when the buckets sum to the subtotal, else ``mismatch``.
    """

    subtotal: Decimal
    necessary: Decimal
    premium: Decimal
    discretionary: Decimal
    status: str

    def __post_init__(self) -> None:
        """Enforce the amount rules and the closed status set.

        Raises:
            TypeError: When an amount is not a ``Decimal``.
            ValueError: When an amount is negative or the status is unknown.
        """
        require_amount(self.subtotal, "subtotal")
        require_amount(self.necessary, "necessary")
        require_amount(self.premium, "premium")
        require_amount(self.discretionary, "discretionary")
        if self.status not in (STATUS_OK, STATUS_MISMATCH):
            raise ValueError("status must be 'ok' or 'mismatch'")


@dataclass(frozen=True, kw_only=True)
class BaselinePrice:
    """A resolved baseline price per unit.

    Attributes:
        source: Where the price came from.
        unit_price: Price per ``unit``; ``None`` only for ``estimated``.
        unit: Unit of the price; ``None`` only for ``estimated``.
        period: Published period (``YYYY-MM``) of a ``bls`` price, else ``None``.
    """

    source: BaselineSource
    unit_price: Decimal | None = None
    unit: str | None = None
    period: str | None = None

    def __post_init__(self) -> None:
        """Enforce the price rule: only an ``estimated`` price may be absent.

        Raises:
            TypeError: When the price is not a ``Decimal``.
            ValueError: When the price is negative.
        """
        optional = self.source is BaselineSource.ESTIMATED
        require_amount(self.unit_price, "unit_price", optional=optional)


@dataclass(frozen=True, kw_only=True)
class BaselineQuery:
    """What a price source needs to look up one baseline price.

    Attributes:
        name: Baseline equivalent of the list entry, or its canonical name.
        bls_item: BLS Average Price item code of the entry, or ``None``.
        unit: Baseline unit of the entry, or ``None``.
        purchase_date: Purchase date; selects the published period.
    """

    name: str
    bls_item: str | None
    unit: str | None
    purchase_date: date


@dataclass(frozen=True, kw_only=True)
class JudgmentRequest:
    """The only data a judgment may carry: description and merchant."""

    description: str
    merchant: str


@dataclass(frozen=True, kw_only=True)
class JudgmentResult:
    """Outcome of one judgment.

    Attributes:
        classification: Necessary or discretionary.
        generic_name: Generic item name to map to a list entry, or ``None``.
        low_confidence: ``True`` when the line needs review.
    """

    classification: GroceryClass
    generic_name: str | None = None
    low_confidence: bool = False


@dataclass(frozen=True, kw_only=True)
class GroceryLine:
    """One analyzed grocery item as it is stored.

    Attributes:
        order_key: Retailer, a colon, and the order identifier.
        item_sequence: Zero-based position of the item in its order.
        transaction_key: Key of the matched transaction.
        description: Item text as stored by the order source.
        normalized_description: Normalized text used for matching.
        canonical: Canonical name of the matched list entry, or ``None``.
        classification: Necessary or discretionary.
        class_source: Source tag of the classification.
        is_deposit: ``True`` for a deposit line.
        baseline_source: Baseline origin; ``None`` for a discretionary line.
        baseline_unit_price: Baseline price per unit, or ``None``.
        baseline_unit: Unit of the baseline price, or ``None``.
        baseline_period: Published period of a ``bls`` price, or ``None``.
        quantity: Item quantity.
        pack_size: Pack size in baseline units, or ``None``.
        pack_unit: Unit parsed from the description, or ``None``.
        buckets: The partition of the line total.
        flags: Review flag and reason codes, in the order they were raised.
        list_version: Version of the list file the line was analyzed with.
    """

    order_key: str
    item_sequence: int
    transaction_key: str
    description: str
    normalized_description: str
    canonical: str | None
    classification: GroceryClass
    class_source: ClassSource
    is_deposit: bool
    baseline_source: BaselineSource | None
    baseline_unit_price: Decimal | None
    baseline_unit: str | None
    baseline_period: str | None
    quantity: Decimal
    pack_size: Decimal | None
    pack_unit: str | None
    buckets: LineBuckets
    flags: tuple[str, ...]
    list_version: str

    def __post_init__(self) -> None:
        """Enforce the amount rules of the price, quantity, and pack size.

        Raises:
            TypeError: When an amount is not a ``Decimal`` (or an accepted ``None``).
            ValueError: When an amount is negative.
        """
        require_amount(self.baseline_unit_price, "baseline_unit_price", optional=True)
        require_amount(self.quantity, "quantity")
        require_amount(self.pack_size, "pack_size", optional=True)


@dataclass(frozen=True, kw_only=True)
class TransactionSummary:
    """The stored summary of one analyzed transaction.

    Attributes:
        transaction_key: Key of the matched transaction.
        order_key: Order key of the first analyzed item of the transaction.
        purchase_date: Purchase date of that item.
        merchant: Merchant of that item.
        buckets: Bucket sums and the partition status.
    """

    transaction_key: str
    order_key: str
    purchase_date: date
    merchant: str
    buckets: TransactionBuckets


@dataclass(frozen=True, kw_only=True)
class PriceCacheEntry:
    """One cached published price.

    Attributes:
        source: Price source name (``bls``).
        series_id: Series identifier.
        area_code: Area code of the series.
        year: Published year.
        period: Published period code such as ``M01``.
        value: Published price.
        unit: Unit of the price.
        fetched_at: When the value was fetched.
    """

    source: str
    series_id: str
    area_code: str
    year: int
    period: str
    value: Decimal
    unit: str
    fetched_at: datetime

    def __post_init__(self) -> None:
        """Enforce the amount rule of the value.

        Raises:
            TypeError: When ``value`` is not a ``Decimal``.
            ValueError: When ``value`` is negative.
        """
        require_amount(self.value, "value")


@dataclass(frozen=True, kw_only=True)
class GroceryCorrection:
    """One recorded user correction.

    Attributes:
        normalized_description: Normalized text that was corrected.
        classification: The class the user chose.
        canonical: Canonical entry the user named, or ``None``.
    """

    normalized_description: str
    classification: GroceryClass
    canonical: str | None


@dataclass(frozen=True, kw_only=True)
class BaselineMapping:
    """Baseline lookup data of a necessary list entry.

    Attributes:
        equivalent: Name of the baseline equivalent, or ``None`` when the entry
            is looked up by its canonical name.
        bls_item: BLS Average Price item code, or ``None``.
        unit: Baseline unit of the price, or ``None``.
    """

    equivalent: str | None = None
    bls_item: str | None = None
    unit: str | None = None


@dataclass(frozen=True, kw_only=True)
class ListEntry:
    """One canonical entry of the necessary or the discretionary list.

    Attributes:
        canonical: Canonical item name.
        aliases: Further texts that match the entry.
        baseline: Baseline lookup data, or ``None``.
    """

    canonical: str
    aliases: tuple[str, ...] = ()
    baseline: BaselineMapping | None = None


@dataclass(frozen=True, kw_only=True)
class GroceryLists:
    """The validated content of a list file (schema version 1).

    Attributes:
        necessary: Necessary entries in file order.
        discretionary: Discretionary entries in file order.
        modifiers: Modifier tokens removed by normalization.
        premium_brands: Premium-brand tokens removed by normalization.
        deposit_patterns: Texts that mark a deposit line.
    """

    necessary: tuple[ListEntry, ...]
    discretionary: tuple[ListEntry, ...]
    modifiers: tuple[str, ...] = ()
    premium_brands: tuple[str, ...] = ()
    deposit_patterns: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class LoadedLists:
    """Result of loading the working list file.

    Attributes:
        lists: The active lists: the loaded file, or the previous valid copy
            when the file failed validation.
        error: The validation error of a rejected file, or ``None``.
    """

    lists: GroceryLists
    error: str | None = None


@dataclass(frozen=True, kw_only=True)
class OverrideStatus:
    """State of the baseline override table.

    Attributes:
        path: Configured location of the table.
        present: ``True`` when the table exists.
        valid: ``False`` when the table exists and failed validation.
        entry_count: Number of usable entries.
        errors: Validation errors; empty for a valid or missing table.
    """

    path: str
    present: bool
    valid: bool
    entry_count: int
    errors: tuple[str, ...]
