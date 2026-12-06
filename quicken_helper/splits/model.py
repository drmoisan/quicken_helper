"""Frozen value types of the split builder input and output.

These types belong to the split builder and are independent of the order
model of ``quicken_helper.orders`` and of the categorizer records; the adapter
in ``quicken_helper.splits.upstream`` converts those into these types. Every
type validates its invariants at construction, so the pure builder can rely on
them. Money is ``Decimal``; the builder converts it to integer cents.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum

from quicken_helper.splits.flags import NO_SPLIT_REASONS, FlagReason, SplitMode

__all__ = [
    "ITEM_FLAG_REASONS",
    "BuildInput",
    "BuildResult",
    "BuiltSplit",
    "FeeKind",
    "ItemAllocation",
    "ItemCategory",
    "SplitCharge",
    "SplitFeeLine",
    "SplitOrder",
    "SplitOrderItem",
    "SplitTransaction",
    "ordered_flags",
]

ITEM_FLAG_REASONS: frozenset[FlagReason] = frozenset(
    {FlagReason.ITEM_LOW_CONFIDENCE, FlagReason.ITEM_REVIEW}
)
"""The flag reasons an item categorization result may carry."""


class FeeKind(StrEnum):
    """The kind of one order-level fee line (SB6 to SB10).

    ``unknown`` marks a line whose kind the order source does not supply; the
    builder treats it as a fee and flags ``fee_kinds_unknown`` (SB10).
    """

    FEE = "fee"
    TIP = "tip"
    DEPOSIT = "deposit"
    DISCOUNT = "discount"
    UNKNOWN = "unknown"


def _require_finite(value: Decimal | None, name: str) -> None:
    """Reject a NaN or infinite money value.

    Args:
        value: The money value, or ``None`` for an omitted value.
        name: The field name used in the error message.

    Returns:
        None.

    Raises:
        ValueError: When the value is present and not finite.
    """
    if value is not None and not value.is_finite():
        raise ValueError(f"{name} must be a finite amount.")


def _require_non_negative(value: Decimal | None, name: str) -> None:
    """Reject a NaN, infinite, or negative money value.

    Args:
        value: The money value, or ``None`` for an omitted value.
        name: The field name used in the error message.

    Returns:
        None.

    Raises:
        ValueError: When the value is present and not finite or negative.
    """
    _require_finite(value, name)
    if value is not None and value < 0:
        raise ValueError(f"{name} must not be negative.")


def ordered_flags(flags: Iterable[FlagReason]) -> tuple[FlagReason, ...]:
    """Return flag reasons without duplicates in ``FlagReason`` declaration order.

    Args:
        flags: Flag reasons in any order, possibly repeated.

    Returns:
        The distinct reasons, no-split reasons first, in declaration order.
    """
    present = set(flags)
    # Walk the enumeration so the order is fixed by the declaration.
    return tuple(reason for reason in FlagReason if reason in present)


@dataclass(frozen=True, kw_only=True)
class SplitTransaction:
    """The matched Quicken transaction a build splits.

    Attributes:
        key: The stable ``transaction_key`` of the match record.
        amount: The signed transaction amount; purchases are negative and
            refunds positive (SB3).
        date: The transaction date, or ``None`` when the source has none.
        payee: The payee of the loaded QIF transaction; never logged.
    """

    key: str
    amount: Decimal
    date: date | None = None
    payee: str = ""

    def __post_init__(self) -> None:
        """Validate the key and the amount.

        Raises:
            ValueError: When the key is empty or the amount is not finite.
        """
        if not self.key:
            raise ValueError("A transaction key must not be empty.")
        _require_finite(self.amount, "amount")


@dataclass(frozen=True, kw_only=True)
class SplitOrderItem:
    """One merchandise item line of an order (SB4).

    Attributes:
        item_key: The categorizer ``item_ref`` or ``refund_ref`` string.
        sequence: The order-line position, used for ordering and ties.
        description: The item name shown in memos; never logged.
        line_total: The item line total, or ``None`` when the source omits
            it (the order then cannot reconcile, SB11).
        item_tax: The tax listed for this item, or ``None`` when not listed.
        taxable: The explicit taxable flag, or ``None`` when the source has
            none (SB5 fallback chain).
    """

    item_key: str
    sequence: int
    description: str
    line_total: Decimal | None
    item_tax: Decimal | None = None
    taxable: bool | None = None

    def __post_init__(self) -> None:
        """Validate the key, the sequence, and the money fields.

        Raises:
            ValueError: When the key is empty, the sequence is negative, or a
                money field is not finite or negative.
        """
        if not self.item_key:
            raise ValueError("An item key must not be empty.")
        if self.sequence < 0:
            raise ValueError("An item sequence must not be negative.")
        _require_non_negative(self.line_total, "line_total")
        _require_non_negative(self.item_tax, "item_tax")


@dataclass(frozen=True, kw_only=True)
class SplitFeeLine:
    """One order-level fee, tip, deposit, discount, or unknown line.

    Attributes:
        kind: The line kind.
        amount: The signed amount; discounts are negative.
        item_key: The linked item of a deposit line, or ``None`` (SB8).
    """

    kind: FeeKind
    amount: Decimal
    item_key: str | None = None

    def __post_init__(self) -> None:
        """Validate the amount and the item link.

        Raises:
            ValueError: When the amount is not finite or a line other than a
                deposit carries an item link.
        """
        _require_finite(self.amount, "amount")
        if self.item_key is not None and self.kind is not FeeKind.DEPOSIT:
            raise ValueError("Only a deposit line may link to an item.")


@dataclass(frozen=True, kw_only=True)
class SplitCharge:
    """One payment charge of an order (SB13).

    Attributes:
        amount: The non-negative charge amount.
        item_keys: The keys of the items this charge pays for, or ``None``
            when the order source does not link charges to items.
    """

    amount: Decimal
    item_keys: tuple[str, ...] | None = None

    def __post_init__(self) -> None:
        """Validate the amount and the item links.

        Raises:
            ValueError: When the amount is not finite or negative, or the item
                link list is empty or repeats a key.
        """
        _require_non_negative(self.amount, "amount")
        if self.item_keys is not None and (
            not self.item_keys or len(set(self.item_keys)) != len(self.item_keys)
        ):
            raise ValueError("Charge item keys must be non-empty and unique.")


@dataclass(frozen=True, kw_only=True)
class SplitOrder:
    """A retailer order as the split builder sees it.

    Omitted scalars are ``None`` and follow the SB11 omitted-operand rule.

    Attributes:
        retailer: The retailer identifier.
        order_id: The retailer order identifier.
        items: The merchandise items; at least one.
        subtotal: The order subtotal, or ``None``.
        tax: The order tax, or ``None``.
        shipping: The order shipping, or ``None``.
        total: The order total, or ``None``.
        fee_lines: The order-level fee, tip, deposit, and discount lines.
        charges: The payment charges; empty when the source records none.
    """

    retailer: str
    order_id: str
    items: tuple[SplitOrderItem, ...]
    subtotal: Decimal | None = None
    tax: Decimal | None = None
    shipping: Decimal | None = None
    total: Decimal | None = None
    fee_lines: tuple[SplitFeeLine, ...] = ()
    charges: tuple[SplitCharge, ...] = ()

    def __post_init__(self) -> None:
        """Validate identity, item uniqueness, scalars, and item links.

        Raises:
            ValueError: When an identifier is empty, there is no item, an item
                key or sequence repeats, a scalar is not finite, or a deposit or
                charge links to an unknown item.
        """
        if not self.retailer or not self.order_id:
            raise ValueError("An order needs a retailer and an order id.")
        if not self.items:
            raise ValueError("An order needs at least one item.")
        keys = {item.item_key for item in self.items}
        sequences = {item.sequence for item in self.items}
        if len(keys) != len(self.items) or len(sequences) != len(self.items):
            raise ValueError("Item keys and sequences must be unique.")
        # Every scalar may be omitted, but a present scalar must be finite.
        for name, value in (
            ("subtotal", self.subtotal),
            ("tax", self.tax),
            ("shipping", self.shipping),
            ("total", self.total),
        ):
            _require_finite(value, name)
        # Item links of deposits and charges must name items of this order.
        linked = {line.item_key for line in self.fee_lines if line.item_key}
        for charge in self.charges:
            linked.update(charge.item_keys or ())
        if not linked <= keys:
            raise ValueError("A deposit or charge links to an unknown item.")

    def item(self, item_key: str) -> SplitOrderItem:
        """Return the item with the given key.

        Args:
            item_key: The key of an item of this order.

        Returns:
            The item.

        Raises:
            KeyError: When the order has no item with that key.
        """
        # Linear search keeps the type immutable; orders hold few items.
        for candidate in self.items:
            if candidate.item_key == item_key:
                return candidate
        raise KeyError(item_key)

    def sorted_items(self) -> list[SplitOrderItem]:
        """Return the items in order-line sequence.

        Returns:
            The items sorted by (sequence, item key), independent of the
            input order.
        """
        return sorted(self.items, key=lambda item: (item.sequence, item.item_key))


@dataclass(frozen=True, kw_only=True)
class ItemCategory:
    """The categorization of one item as the split builder consumes it.

    Attributes:
        category: The category name exactly as supplied, or ``None`` when the
            item has no result (``missing_category``).
        tag: The tag carried by the result, or ``None`` (SB19).
        flags: The item flags ``item_low_confidence`` and ``item_review``.
    """

    category: str | None
    tag: str | None = None
    flags: frozenset[FlagReason] = frozenset()

    def __post_init__(self) -> None:
        """Validate the category and the flags.

        Raises:
            ValueError: When the category is empty or a flag is not an item flag.
        """
        if self.category == "":
            raise ValueError("A category must be None or a non-empty name.")
        if not self.flags <= ITEM_FLAG_REASONS:
            raise ValueError("Item flags must be item_low_confidence or item_review.")


@dataclass(frozen=True, kw_only=True)
class BuildInput:
    """Everything the pure builder needs for one matched transaction.

    Attributes:
        transaction: The matched transaction.
        order: The matched order.
        categories: The categorization of each item, keyed by item key.
        mode: The split mode.
        tag_overrides: Manual tag overrides keyed by item key (SB19).
        charge_position: The matched charge of a multi-charge order, or
            ``None`` for an order with at most one charge.
        refund_item_keys: The returned items of a refund transaction, or
            ``None`` for a purchase (SB14).
    """

    transaction: SplitTransaction
    order: SplitOrder
    categories: Mapping[str, ItemCategory]
    mode: SplitMode = SplitMode.PER_CATEGORY_TAG
    tag_overrides: Mapping[str, str] = field(default_factory=dict[str, str])
    charge_position: int | None = None
    refund_item_keys: tuple[str, ...] | None = None

    def __post_init__(self) -> None:
        """Validate the charge position and the refund item keys.

        Raises:
            ValueError: When the charge position is out of range or missing
                for a multi-charge purchase, the refund keys are empty, repeat,
                or name unknown items, or both a charge and refund are given.
        """
        charges = self.order.charges
        # A refund and a charge are exclusive targets of one match.
        if self.refund_item_keys is not None:
            if self.charge_position is not None:
                raise ValueError("A refund build takes no charge position.")
            keys = self.refund_item_keys
            known = {item.item_key for item in self.order.items}
            if not keys or len(set(keys)) != len(keys) or not set(keys) <= known:
                raise ValueError("Refund item keys must be unique items of the order.")
            return
        if self.charge_position is not None and not (
            0 <= self.charge_position < len(charges)
        ):
            raise ValueError("The charge position is out of range.")
        if len(charges) > 1 and self.charge_position is None:
            raise ValueError("A multi-charge order needs a charge position.")


@dataclass(frozen=True, kw_only=True)
class ItemAllocation:
    """The signed amount allocated to one item.

    Attributes:
        item_key: The item key.
        amount: The signed allocated amount with two places.
    """

    item_key: str
    amount: Decimal


@dataclass(frozen=True, kw_only=True)
class BuiltSplit:
    """One built Quicken split (SB18).

    Attributes:
        position: The output position, from 0.
        category: The category name, untruncated.
        tag: The tag; empty when none.
        memo: The memo per SB16.
        amount: The signed split amount with two places; never zero.
        items: The allocations of the items behind this split, in sequence.
    """

    position: int
    category: str
    tag: str
    memo: str
    amount: Decimal
    items: tuple[ItemAllocation, ...]

    @property
    def item_keys(self) -> tuple[str, ...]:
        """Return the keys of the items behind this split, in sequence."""
        return tuple(allocation.item_key for allocation in self.items)


@dataclass(frozen=True, kw_only=True)
class BuildResult:
    """The output of one build.

    Attributes:
        splits: The built splits; empty when a no-split reason is present.
        flags: The transaction flag reasons in declaration order.
        item_keys: The items in scope, in order-line sequence.
        item_amounts: The signed allocation of each item in scope; empty when
            no splits were built.
        item_flags: The item flags copied from the categorization results.
    """

    splits: tuple[BuiltSplit, ...]
    flags: tuple[FlagReason, ...]
    item_keys: tuple[str, ...]
    item_amounts: Mapping[str, Decimal] = field(default_factory=dict[str, Decimal])
    item_flags: Mapping[str, frozenset[FlagReason]] = field(
        default_factory=dict[str, frozenset[FlagReason]]
    )

    def __post_init__(self) -> None:
        """Validate that a no-split reason never coexists with splits (SB12).

        Raises:
            ValueError: When the flags are not in declaration order or a
                no-split reason is present together with splits.
        """
        if self.flags != ordered_flags(self.flags):
            raise ValueError("Flags must be distinct and in declaration order.")
        if self.splits and NO_SPLIT_REASONS.intersection(self.flags):
            raise ValueError("A transaction with a no-split reason has no splits.")

    @property
    def has_splits(self) -> bool:
        """Return whether the build produced splits."""
        return bool(self.splits)
