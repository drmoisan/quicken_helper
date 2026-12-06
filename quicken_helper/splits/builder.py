"""The pure split builder: one matched transaction to ordered splits.

``build_splits`` composes the allocation core in a fixed order: sub-cent and
missing-category checks, reconciliation (SB11, SB13, SB14), component
allocation (SB4 to SB10), tag resolution (SB19), the tip (SB9), the unlinked
charge allocation (SB13), the transaction sign (SB3), grouping per split mode
with zero splits dropped (SB15), memos (SB16), and the category field check
(SB17). Every no-split reason yields an empty split list. The function reads
no file, database, clock, or network, and its output does not depend on the
input order of items.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from quicken_helper.splits.allocation import (
    allocate_cents,
    from_cents,
    is_exact_cents,
    to_cents,
)
from quicken_helper.splits.components import allocate_components
from quicken_helper.splits.flags import FlagReason, SplitMode
from quicken_helper.splits.memo import (
    SPLIT_CATEGORY_FIELD_MAX_LENGTH,
    build_memo,
    category_field,
)
from quicken_helper.splits.model import (
    BuildInput,
    BuildResult,
    BuiltSplit,
    ItemAllocation,
    SplitOrderItem,
    ordered_flags,
)
from quicken_helper.splits.reconcile import reconcile

__all__ = ["build_splits"]

GroupKey = tuple[str, str]


@dataclass(frozen=True)
class _Unit:
    """One item in scope with its resolved category and tag.

    Attributes:
        item: The order item.
        category: The category of the item's categorization result.
        tag: The resolved tag (SB19); empty when none.
    """

    item: SplitOrderItem
    category: str
    tag: str

    @property
    def group(self) -> GroupKey:
        """Return the ordinal (category, tag) group key of the item."""
        return (self.category, self.tag)

    @property
    def order_key(self) -> tuple[int, str]:
        """Return the (sequence, item key) tie-order key of the item."""
        return (self.item.sequence, self.item.item_key)


def _input_amounts(build_input: BuildInput) -> Iterable[Decimal | None]:
    """Yield every money amount of a build input, including omitted ones.

    Args:
        build_input: The build input.

    Returns:
        An iterable of ``Decimal`` amounts and ``None`` for omitted values.
    """
    order = build_input.order
    yield build_input.transaction.amount
    yield from (order.subtotal, order.tax, order.shipping, order.total)
    # Item, fee-line, and charge amounts are all inputs of the allocation.
    for entry in order.items:
        yield entry.line_total
        yield entry.item_tax
    yield from (line.amount for line in order.fee_lines)
    yield from (entry.amount for entry in order.charges)


def _has_sub_cent(build_input: BuildInput) -> bool:
    """Return whether any present input amount has a sub-cent digit (SB2).

    Args:
        build_input: The build input.

    Returns:
        ``True`` when an amount would have to be rounded.
    """
    return any(
        amount is not None and not is_exact_cents(amount)
        for amount in _input_amounts(build_input)
    )


def _scope_items(build_input: BuildInput) -> list[SplitOrderItem]:
    """Return the items a build checks for categories, in sequence.

    Args:
        build_input: The build input.

    Returns:
        The returned items of a refund, otherwise every order item.
    """
    order = build_input.order
    keys = build_input.refund_item_keys
    items = order.sorted_items()
    return (
        items if keys is None else [entry for entry in items if entry.item_key in keys]
    )


def _item_flags(
    build_input: BuildInput, items: Sequence[SplitOrderItem]
) -> dict[str, frozenset[FlagReason]]:
    """Copy the categorization flags of the items in scope.

    Args:
        build_input: The build input.
        items: The items in scope.

    Returns:
        The non-empty item flags keyed by item key.
    """
    flags: dict[str, frozenset[FlagReason]] = {}
    # Copy only flagged results, so unflagged items add nothing.
    for entry in items:
        result = build_input.categories.get(entry.item_key)
        if result is not None and result.flags:
            flags[entry.item_key] = result.flags
    return flags


def _no_splits(
    items: Sequence[SplitOrderItem],
    reasons: Iterable[FlagReason],
    item_flags: Mapping[str, frozenset[FlagReason]],
) -> BuildResult:
    """Return a result without splits carrying the given reasons.

    Args:
        items: The items in scope.
        reasons: The transaction flag reasons, including a no-split reason.
        item_flags: The copied item flags.

    Returns:
        A result with no splits and no item amounts.
    """
    copied = (flag for flags in item_flags.values() for flag in flags)
    return BuildResult(
        splits=(),
        flags=ordered_flags([*reasons, *copied]),
        item_keys=tuple(entry.item_key for entry in items),
        item_flags=dict(item_flags),
    )


def _resolve_units(
    build_input: BuildInput, items: Sequence[SplitOrderItem]
) -> list[_Unit] | None:
    """Resolve the category and tag of every item in scope (SB19).

    Args:
        build_input: The build input.
        items: The items in scope, in sequence.

    Returns:
        One unit per item, or ``None`` when an item has no category.
    """
    units: list[_Unit] = []
    # The tag precedence is the manual override, then the result tag, then
    # none, so a review edit survives every rebuild.
    for entry in items:
        result = build_input.categories.get(entry.item_key)
        if result is None or result.category is None:
            return None
        override = build_input.tag_overrides.get(entry.item_key)
        tag = override if override is not None else (result.tag or "")
        units.append(_Unit(entry, result.category, tag))
    return units


def _group_totals(
    units: Sequence[_Unit], cents: Mapping[str, int]
) -> dict[GroupKey, int]:
    """Return the integer-cent total of each (category, tag) group.

    Args:
        units: The units in scope.
        cents: The per-item amounts.

    Returns:
        The total of each group key.
    """
    totals: dict[GroupKey, int] = {}
    # Sum the item amounts of each group.
    for unit in units:
        totals[unit.group] = totals.get(unit.group, 0) + cents[unit.item.item_key]
    return totals


def _apply_tip(units: Sequence[_Unit], cents: dict[str, int], tip: int) -> None:
    """Add the whole tip to the largest item of the largest group (SB9).

    The group with the largest pre-tip amount wins, ties broken by the
    ordinal-smallest (category, tag) key; inside it the item with the largest
    pre-tip amount wins, ties broken by the lowest sequence.

    Args:
        units: The units in scope.
        cents: The per-item amounts; updated in place.
        tip: The tip in integer cents.

    Returns:
        None. ``cents`` is mutated.
    """
    if not tip:
        return
    totals = _group_totals(units, cents)
    group = min(totals, key=lambda key: (-totals[key], key))
    members = [unit for unit in units if unit.group == group]
    target = min(members, key=lambda unit: (-cents[unit.item.item_key], unit.order_key))
    cents[target.item.item_key] += tip


def _spread_over_units(
    units: Sequence[_Unit], cents: Mapping[str, int], amount: int
) -> dict[str, int]:
    """Allocate an amount over items by their current amounts (SB1).

    Args:
        units: The receiving units, at least one.
        cents: The current per-item amounts; negative amounts weigh zero.
        amount: The integer-cent amount to allocate.

    Returns:
        The new per-item amounts of the units.
    """
    shares = allocate_cents(
        amount,
        [max(cents[unit.item.item_key], 0) for unit in units],
        [unit.order_key for unit in units],
    )
    # Pair each unit's item with its share.
    return {
        unit.item.item_key: share for unit, share in zip(units, shares, strict=True)
    }


def _allocate_charge(
    units: Sequence[_Unit], cents: Mapping[str, int], charge: int, mode: SplitMode
) -> dict[str, int]:
    """Allocate an unlinked charge across the output units (SB13).

    In ``per_item`` mode the units are the items; in ``per_category_tag`` mode
    the charge is allocated across the groups by their order-level totals and
    each group amount across its items by their order-level amounts.

    Args:
        units: The units in scope.
        cents: The order-level per-item amounts.
        charge: The charge magnitude in cents.
        mode: The split mode.

    Returns:
        The per-item amounts that sum to the charge.
    """
    if mode is SplitMode.PER_ITEM:
        return _spread_over_units(units, cents, charge)
    totals = _group_totals(units, cents)
    groups = sorted(totals)
    shares = allocate_cents(charge, [max(totals[key], 0) for key in groups], groups)
    allocation: dict[str, int] = {}
    # Divide each group's share of the charge across the group's items.
    for group, share in zip(groups, shares, strict=True):
        members = [unit for unit in units if unit.group == group]
        allocation.update(_spread_over_units(members, cents, share))
    return allocation


def _build_split(
    position: int, units: Sequence[_Unit], cents: Mapping[str, int]
) -> BuiltSplit:
    """Return one split over the given units.

    Args:
        position: The output position.
        units: The units behind the split, in sequence; they share a group.
        cents: The signed per-item amounts.

    Returns:
        The split with its memo and item allocations.
    """
    category, tag = units[0].group
    # One allocation per item, in sequence, so the split lists its items.
    allocations = tuple(
        ItemAllocation(
            item_key=unit.item.item_key, amount=from_cents(cents[unit.item.item_key])
        )
        for unit in units
    )
    return BuiltSplit(
        position=position,
        category=category,
        tag=tag,
        memo=build_memo([unit.item.description for unit in units]),
        amount=from_cents(sum(cents[unit.item.item_key] for unit in units)),
        items=allocations,
    )


def _split_unit_lists(units: Sequence[_Unit], mode: SplitMode) -> list[list[_Unit]]:
    """Return the units behind each split, in output order (SB15).

    Args:
        units: The units in scope, in sequence.
        mode: The split mode.

    Returns:
        One unit list per item in ``per_item`` mode; one list per
        (category, tag) group ordered by the ordinal key otherwise.
    """
    if mode is SplitMode.PER_ITEM:
        return [[unit] for unit in units]
    groups = sorted({unit.group for unit in units})
    # Collect the members of each group in sequence order.
    return [[unit for unit in units if unit.group == group] for group in groups]


def build_splits(build_input: BuildInput) -> BuildResult:
    """Build the splits of one matched transaction.

    Args:
        build_input: The transaction, order, categorizations, tag overrides,
            split mode, and charge or refund target.

    Returns:
        The splits, flags, item amounts, and copied item flags. A no-split
        reason yields an empty split list; the splits of a transaction with
        splits sum exactly to the signed transaction amount.
    """
    scope = _scope_items(build_input)
    item_flags = _item_flags(build_input, scope)
    # The cheap input checks run first, so no allocation sees a rounded
    # amount or an uncategorized item.
    if _has_sub_cent(build_input):
        return _no_splits(scope, [FlagReason.SUB_CENT_AMOUNT], item_flags)
    if _resolve_units(build_input, scope) is None:
        return _no_splits(scope, [FlagReason.MISSING_CATEGORY], item_flags)
    outcome = reconcile(build_input)
    if outcome.blocked:
        return _no_splits(scope, outcome.flags, item_flags)
    flags = set(outcome.flags)
    tip = 0
    # A refund arrives with its item amounts; a purchase allocates the
    # components of its order or linked sub-order.
    if outcome.refund_item_cents is not None:
        cents = dict(outcome.refund_item_cents)
    else:
        assert outcome.order is not None
        components = allocate_components(outcome.order)
        if FlagReason.TAX_INCONSISTENT in components.flags:
            return _no_splits(scope, components.flags, item_flags)
        flags.update(components.flags)
        cents = dict(components.item_cents)
        tip = components.tip_cents
        # A linked charge narrows the scope to the items of its sub-order.
        scope = outcome.order.sorted_items()
        item_flags = _item_flags(build_input, scope)
    units = _resolve_units(build_input, scope)
    assert units is not None
    _apply_tip(units, cents, tip)
    if outcome.charge_cents is not None:
        cents = _allocate_charge(units, cents, outcome.charge_cents, build_input.mode)
    return _finish(build_input, units, cents, flags, item_flags)


def _finish(
    build_input: BuildInput,
    units: Sequence[_Unit],
    magnitudes: Mapping[str, int],
    flags: set[FlagReason],
    item_flags: Mapping[str, frozenset[FlagReason]],
) -> BuildResult:
    """Apply the sign, form the splits, and collect the flags (SB3, SB15 to SB17).

    Args:
        build_input: The build input.
        units: The units in scope, in sequence.
        magnitudes: The per-item magnitudes that sum to the transaction
            magnitude.
        flags: The flags raised so far.
        item_flags: The copied item flags.

    Returns:
        The final result; ``zero_amount`` without splits when every split
        would be zero.
    """
    amount = to_cents(build_input.transaction.amount)
    # Internal sanity: every scope allocates exactly the transaction magnitude.
    assert sum(magnitudes.values()) == abs(amount)
    sign = -1 if amount < 0 else 1
    cents = {key: sign * value for key, value in magnitudes.items()}
    # SB15 drops a split whose amount is zero; its items stay in the item list.
    unit_lists = [
        members
        for members in _split_unit_lists(units, build_input.mode)
        if sum(cents[unit.item.item_key] for unit in members)
    ]
    scope = [unit.item for unit in units]
    if not unit_lists:
        return _no_splits(scope, [*flags, FlagReason.ZERO_AMOUNT], item_flags)
    # Positions are assigned in output order after the zero splits are dropped.
    splits = tuple(
        _build_split(position, members, cents)
        for position, members in enumerate(unit_lists)
    )
    # SB17 flags an over-long category field and never truncates it.
    if any(
        len(category_field(split.category, split.tag)) > SPLIT_CATEGORY_FIELD_MAX_LENGTH
        for split in splits
    ):
        flags.add(FlagReason.CATEGORY_FIELD_TOO_LONG)
    copied = (flag for entry in item_flags.values() for flag in entry)
    return BuildResult(
        splits=splits,
        flags=ordered_flags([*flags, *copied]),
        item_keys=tuple(unit.item.item_key for unit in units),
        item_amounts={key: from_cents(value) for key, value in cents.items()},
        item_flags=dict(item_flags),
    )
