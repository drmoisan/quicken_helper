"""Bucket arithmetic, the transaction check, and deposit inheritance.

Each line total is partitioned into necessary, premium, and discretionary
(FR-23). The only rounding is one ``ROUND_HALF_EVEN`` quantize to cents at
``baseline_line``; premium is ``actual - necessary``, which keeps the exact
sum per line. All arithmetic runs in the module's own 34-digit context, so
the ambient ``decimal`` context of the caller does not change a result.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Context, Decimal

from quicken_helper.grocery.model import (
    STATUS_MISMATCH,
    STATUS_OK,
    ClassSource,
    GroceryClass,
    LineBuckets,
    TransactionBuckets,
)

__all__ = [
    "ResolvedClass",
    "SequenceItem",
    "baseline_line",
    "check_transaction",
    "deposit_line",
    "discretionary_line",
    "estimated_line",
    "inherit_deposit_classes",
    "necessary_line",
]

# Precision of intermediate arithmetic; at least the 28 digits FR-23 requires.
_CONTEXT = Context(prec=34, rounding=ROUND_HALF_EVEN)
_CENT = Decimal("0.01")
_ZERO = Decimal("0")


def baseline_line(
    quantity: Decimal, pack_size: Decimal, baseline_unit_price: Decimal
) -> Decimal:
    """Return the baseline value of a line, quantized once to cents.

    Args:
        quantity: Item quantity.
        pack_size: Amount of one quantity unit in baseline units.
        baseline_unit_price: Baseline price per baseline unit.

    Returns:
        Decimal: ``quantity x pack_size x baseline_unit_price`` rounded
        half-even to two places; this is the only rounding step of a line.
    """
    exact = _CONTEXT.multiply(
        _CONTEXT.multiply(quantity, pack_size), baseline_unit_price
    )
    return _CONTEXT.quantize(exact, _CENT)


def necessary_line(
    actual: Decimal,
    *,
    quantity: Decimal,
    pack_size: Decimal,
    baseline_unit_price: Decimal,
) -> LineBuckets:
    """Partition a necessary line with a known baseline price.

    Args:
        actual: The line total.
        quantity: Item quantity.
        pack_size: Amount of one quantity unit in baseline units.
        baseline_unit_price: Baseline price per baseline unit.

    Returns:
        LineBuckets: ``necessary = min(actual, baseline_line)``,
        ``premium = actual - necessary``, and zero discretionary.
    """
    baseline = baseline_line(quantity, pack_size, baseline_unit_price)
    necessary = min(actual, baseline)
    return LineBuckets(
        actual=actual,
        necessary=necessary,
        premium=_CONTEXT.subtract(actual, necessary),
        discretionary=_ZERO,
    )


def estimated_line(actual: Decimal) -> LineBuckets:
    """Partition a necessary line valued at price paid.

    Args:
        actual: The line total.

    Returns:
        LineBuckets: The whole amount necessary; zero premium and discretionary.
    """
    return LineBuckets(
        actual=actual, necessary=actual, premium=_ZERO, discretionary=_ZERO
    )


def discretionary_line(actual: Decimal) -> LineBuckets:
    """Partition a discretionary line.

    Args:
        actual: The line total.

    Returns:
        LineBuckets: The whole amount discretionary; zero necessary and premium.
    """
    return LineBuckets(
        actual=actual, necessary=_ZERO, premium=_ZERO, discretionary=actual
    )


def deposit_line(actual: Decimal, classification: GroceryClass) -> LineBuckets:
    """Partition a deposit line by its inherited class (FR-15).

    Args:
        actual: The line total.
        classification: The class the deposit inherited.

    Returns:
        LineBuckets: Necessary at price paid with zero premium, or
        discretionary.
    """
    if classification is GroceryClass.NECESSARY:
        return estimated_line(actual)
    return discretionary_line(actual)


def check_transaction(lines: Sequence[LineBuckets]) -> TransactionBuckets:
    """Sum the lines of one transaction and check the partition (FR-24).

    The subtotal is summed from the line totals and the buckets are summed
    separately, so an inconsistent stored row is detected.

    Args:
        lines: The line buckets of one transaction.

    Returns:
        TransactionBuckets: The four sums, with status ``ok`` when necessary
        plus premium plus discretionary equals the subtotal, else ``mismatch``.
    """
    subtotal = necessary = premium = discretionary = _ZERO
    # Accumulate each column independently of the others.
    for line in lines:
        subtotal = _CONTEXT.add(subtotal, line.actual)
        necessary = _CONTEXT.add(necessary, line.necessary)
        premium = _CONTEXT.add(premium, line.premium)
        discretionary = _CONTEXT.add(discretionary, line.discretionary)
    bucket_sum = _CONTEXT.add(_CONTEXT.add(necessary, premium), discretionary)
    return TransactionBuckets(
        subtotal=subtotal,
        necessary=necessary,
        premium=premium,
        discretionary=discretionary,
        status=STATUS_OK if bucket_sum == subtotal else STATUS_MISMATCH,
    )


@dataclass(frozen=True, kw_only=True)
class SequenceItem:
    """One item of an order as input to deposit inheritance.

    Attributes:
        is_deposit: ``True`` for a deposit line.
        classification: Class of a non-deposit item; ignored for a deposit.
        class_source: Source tag of a non-deposit item; ignored for a deposit.
    """

    is_deposit: bool
    classification: GroceryClass | None = None
    class_source: ClassSource | None = None


@dataclass(frozen=True, kw_only=True)
class ResolvedClass:
    """The class of one item after deposit inheritance.

    Attributes:
        classification: Own class, or the inherited class of a deposit.
        class_source: Own source tag, or the inherited tag of a deposit.
        is_deposit: ``True`` for a deposit line.
        orphan: ``True`` for a deposit with no preceding grocery item.
    """

    classification: GroceryClass
    class_source: ClassSource
    is_deposit: bool
    orphan: bool


def inherit_deposit_classes(items: Sequence[SequenceItem]) -> tuple[ResolvedClass, ...]:
    """Resolve the class of every item of one order (FR-15, PD-OD-8).

    A deposit takes the class and source tag of the nearest preceding
    non-deposit item. A deposit with no preceding non-deposit item is an
    orphan: it is necessary (valued at price paid by the caller), tagged
    ``List`` because the deposit patterns come from the list file, and marked
    so that the caller flags it.

    Args:
        items: The items of one order in item sequence.

    Returns:
        tuple[ResolvedClass, ...]: One result per item, in the same order.

    Raises:
        ValueError: When a non-deposit item has no class or no source tag.
    """
    resolved: list[ResolvedClass] = []
    previous: ResolvedClass | None = None
    # Walk the order once, remembering the latest non-deposit item.
    for item in items:
        # Routing: a non-deposit keeps its own class and becomes the item
        # later deposits inherit from; a deposit copies the remembered item,
        # or is an orphan when none exists yet.
        if not item.is_deposit:
            if item.classification is None or item.class_source is None:
                raise ValueError("a non-deposit item needs a class and a source tag")
            previous = ResolvedClass(
                classification=item.classification,
                class_source=item.class_source,
                is_deposit=False,
                orphan=False,
            )
            resolved.append(previous)
        elif previous is None:
            resolved.append(
                ResolvedClass(
                    classification=GroceryClass.NECESSARY,
                    class_source=ClassSource.LIST,
                    is_deposit=True,
                    orphan=True,
                )
            )
        else:
            resolved.append(
                ResolvedClass(
                    classification=previous.classification,
                    class_source=previous.class_source,
                    is_deposit=True,
                    orphan=False,
                )
            )
    return tuple(resolved)
