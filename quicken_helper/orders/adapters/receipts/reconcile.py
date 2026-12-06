"""Receipt interpretations and reconciliation (rule R5).

A classified receipt can be read in several ways: a standalone count marker
attaches to the item line above or below it, a discount-keyword line with a
non-negative amount is a discount or an item, deposit lines are all inside or
all outside the stated subtotal, and each of several ``subtotal`` or ``total``
lines is a candidate for the stated value. ``enumerate_interpretations``
lists every combination in a deterministic order; ``reconcile`` evaluates
them with the exact subtotal and total checks and applies the R5 outcome
table. Every amount is an exact ``Decimal``.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from quicken_helper.orders.adapters.receipts.amounts import find_amount_token
from quicken_helper.orders.adapters.receipts.lines import LineKind, ReceiptLine
from quicken_helper.orders.adapters.receipts.quantities import (
    CountMarker,
    identity_holds,
    parse_inline_marker,
    parse_standalone_marker,
    unit_price_for,
)

__all__ = [
    "INTERPRETATION_CAP",
    "DepositPlacement",
    "Interpretation",
    "InterpretedItem",
    "ReceiptFlag",
    "ReconcileResult",
    "enumerate_interpretations",
    "interpretation_count",
    "kind_sum",
    "line_description",
    "passes_checks",
    "reconcile",
]

INTERPRETATION_CAP = 256

type DepositPlacement = Literal["inside", "outside"]

_ZERO = Decimal("0")
_ONE = Decimal("1")


class ReceiptFlag(StrEnum):
    """A receipt flag; any flag means the receipt is not imported."""

    SUBTOTAL_MISSING = "subtotal_missing"
    TOTAL_MISSING = "total_missing"
    UNRECONCILED = "unreconciled"
    AMBIGUOUS = "ambiguous"
    TOO_MANY_INTERPRETATIONS = "too_many_interpretations"
    MERCHANT_MISSING = "merchant_missing"
    DATE_MISSING = "date_missing"


@dataclass(frozen=True, kw_only=True)
class InterpretedItem:
    """One item of an interpretation.

    Attributes:
        line_number: The receipt line of the item.
        description: The line text before the amount token, trimmed.
        quantity: The accepted count, or ``1``.
        unit_price: ``line_total / quantity``.
        line_total: The printed line total.
    """

    line_number: int
    description: str
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal


@dataclass(frozen=True, kw_only=True)
class Interpretation:
    """One reading of a receipt.

    Attributes:
        items: The items in line order.
        discount_lines: Line numbers read as discounts.
        discounts: The sum of the absolute discount amounts.
        deposit_placement: Whether deposits are inside or outside the stated
            subtotal (``outside`` when the receipt has no deposit line).
        subtotal_line: The line holding the stated subtotal.
        total_line: The line holding the stated total.
        stated_subtotal: The amount of ``subtotal_line``.
        stated_total: The amount of ``total_line``.
    """

    items: tuple[InterpretedItem, ...]
    discount_lines: tuple[int, ...]
    discounts: Decimal
    deposit_placement: DepositPlacement
    subtotal_line: int
    total_line: int
    stated_subtotal: Decimal
    stated_total: Decimal

    def signature(self) -> tuple[object, ...]:
        """Return the values that decide whether two interpretations agree.

        Returns:
            tuple[object, ...]: Items with quantities and amounts, discounts,
            deposit placement, and the stated subtotal and total values.
        """
        return (
            self.items,
            self.discount_lines,
            self.discounts,
            self.deposit_placement,
            self.stated_subtotal,
            self.stated_total,
        )


@dataclass(frozen=True, kw_only=True)
class ReconcileResult:
    """The R5 outcome of one receipt.

    Attributes:
        flags: The flags in a fixed order; empty when accepted.
        accepted: The earliest passing interpretation when accepted, or
            ``None`` when any flag is set.
    """

    flags: tuple[ReceiptFlag, ...]
    accepted: Interpretation | None


# One choice of an interpretation: ("marker", line, target item line or None),
# ("discount", line, "discount" or "item"), ("deposits", placement),
# ("subtotal", line), or ("total", line).
type _Choice = tuple[str, int, object]


def line_description(line: ReceiptLine) -> str:
    """Return the trimmed text of a line before its amount token.

    Args:
        line: A classified line.

    Returns:
        str: The description text; the whole trimmed text when the line has
        no amount token.
    """
    token = find_amount_token(line.text)
    end = len(line.text) if token is None else token.start
    return line.text[:end].strip()


def _amount(line: ReceiptLine) -> Decimal:
    """Return the amount of a classified money line.

    Args:
        line: A line whose kind carries an amount token.

    Returns:
        Decimal: The line amount.

    Raises:
        ValueError: When the line has no amount.
    """
    if line.amount is None:
        raise ValueError(f"line {line.number} has no amount")
    return line.amount


def _kind_lines(lines: tuple[ReceiptLine, ...], kind: LineKind) -> list[ReceiptLine]:
    """Return the lines of one kind in line order.

    Args:
        lines: The classified lines.
        kind: The kind to select.

    Returns:
        list[ReceiptLine]: The matching lines.
    """
    # Keep the receipt order so the first candidate is the earliest line.
    return [line for line in lines if line.kind is kind]


def kind_sum(lines: tuple[ReceiptLine, ...], kind: LineKind) -> Decimal:
    """Return the sum of the amounts of every line of one kind.

    Args:
        lines: The classified lines.
        kind: The kind to sum.

    Returns:
        Decimal: The exact sum, ``0`` when no line has the kind.
    """
    return sum((_amount(line) for line in _kind_lines(lines, kind)), _ZERO)


def _marker_targets(
    lines: tuple[ReceiptLine, ...], index: int, marker: CountMarker
) -> list[int | None]:
    """Return the item lines a standalone marker can attach to.

    The candidates are the adjacent ``item`` lines above and below (in that
    order) without an inline count marker whose line identity holds for the
    marker; with no such line the marker stays unattached.

    Args:
        lines: The classified lines.
        index: The position of the marker line in ``lines``.
        marker: The parsed standalone marker.

    Returns:
        list[int | None]: Target line numbers, or ``[None]``.
    """
    targets: list[int | None] = []
    # Check the line directly above, then the line directly below.
    for neighbour in (index - 1, index + 1):
        if not 0 <= neighbour < len(lines):
            continue
        candidate = lines[neighbour]
        if (
            candidate.kind is LineKind.ITEM
            and parse_inline_marker(line_description(candidate)) is None
            and identity_holds(marker, _amount(candidate))
        ):
            targets.append(candidate.number)
    return targets or [None]


def _choice_points(lines: tuple[ReceiptLine, ...]) -> list[list[_Choice]]:
    """Return the alternatives of every choice point in line order.

    Args:
        lines: The classified lines.

    Returns:
        list[list[_Choice]]: One list of alternatives per choice point, first
        alternative first.
    """
    points: list[tuple[int, list[_Choice]]] = []
    deposits = _kind_lines(lines, LineKind.DEPOSIT)
    subtotals = _kind_lines(lines, LineKind.SUBTOTAL)
    totals = _kind_lines(lines, LineKind.TOTAL)
    # Global choices sit at the line of their first candidate.
    if deposits:
        points.append(
            (
                deposits[0].number,
                [("deposits", 0, "inside"), ("deposits", 0, "outside")],
            )
        )
    if subtotals:
        points.append(
            (
                subtotals[0].number,
                [("subtotal", line.number, None) for line in subtotals],
            )
        )
    if totals:
        points.append(
            (totals[0].number, [("total", line.number, None) for line in totals])
        )
    # Per-line choices: standalone markers and non-negative discount keywords.
    for index, line in enumerate(lines):
        if line.kind is LineKind.QUANTITY_DETAIL:
            marker = parse_standalone_marker(line.text)
            if marker is not None:
                targets = _marker_targets(lines, index, marker)
                points.append(
                    (
                        line.number,
                        [("marker", line.number, target) for target in targets],
                    )
                )
        elif line.kind is LineKind.DISCOUNT and _amount(line) >= 0:
            points.append(
                (
                    line.number,
                    [
                        ("discount", line.number, "discount"),
                        ("discount", line.number, "item"),
                    ],
                )
            )
    points.sort(key=lambda point: point[0])
    # Drop the sort keys; the alternatives keep their listed order.
    return [alternatives for _, alternatives in points]


def interpretation_count(lines: tuple[ReceiptLine, ...]) -> int:
    """Return the number of combinations ``enumerate_interpretations`` yields.

    Args:
        lines: The classified lines.

    Returns:
        int: The product of the alternative counts of every choice point.
    """
    count = 1
    # Multiply the alternative counts of the choice points.
    for alternatives in _choice_points(lines):
        count *= len(alternatives)
    return count


def _build_item(line: ReceiptLine, marker: CountMarker | None) -> InterpretedItem:
    """Build an item with the marker's count when its identity holds.

    Args:
        line: An item line.
        marker: The inline or attached marker, or ``None``.

    Returns:
        InterpretedItem: The item with quantity ``n`` or ``1``.
    """
    total = _amount(line)
    description = line_description(line)
    # A marker counts only when its identity holds; otherwise quantity is 1.
    if marker is not None and identity_holds(marker, total):
        return InterpretedItem(
            line_number=line.number,
            description=description,
            quantity=Decimal(marker.n),
            unit_price=unit_price_for(marker, total),
            line_total=total,
        )
    return InterpretedItem(
        line_number=line.number,
        description=description,
        quantity=_ONE,
        unit_price=total,
        line_total=total,
    )


def _build_interpretation(
    lines: tuple[ReceiptLine, ...], choices: tuple[_Choice, ...]
) -> Interpretation | None:
    """Build the interpretation of one combination of choices.

    Args:
        lines: The classified lines.
        choices: One alternative per choice point.

    Returns:
        Interpretation | None: The interpretation, or ``None`` when two
        standalone markers attach to the same item (no valid reading).
    """
    by_number = {line.number: line for line in lines}
    attached: dict[int, CountMarker] = {}
    item_discounts: set[int] = set()
    placement: DepositPlacement = "outside"
    subtotal_line = total_line = 0
    # Apply each chosen alternative to the reading being built.
    for kind, line_number, value in choices:
        if kind == "marker" and isinstance(value, int):
            if value in attached:
                return None
            marker = parse_standalone_marker(by_number[line_number].text)
            if marker is not None:
                attached[value] = marker
        elif kind == "discount" and value == "item":
            item_discounts.add(line_number)
        elif kind == "deposits":
            placement = "inside" if value == "inside" else "outside"
        elif kind == "subtotal":
            subtotal_line = line_number
        elif kind == "total":
            total_line = line_number
    items: list[InterpretedItem] = []
    discount_lines: list[int] = []
    discounts = _ZERO
    # Collect items and discounts in line order under the chosen reading.
    for line in lines:
        if line.kind is LineKind.ITEM:
            inline = parse_inline_marker(line_description(line))
            items.append(_build_item(line, inline or attached.get(line.number)))
        elif line.kind is LineKind.DISCOUNT and line.number in item_discounts:
            items.append(_build_item(line, None))
        elif line.kind is LineKind.DISCOUNT:
            discount_lines.append(line.number)
            discounts += abs(_amount(line))
    return Interpretation(
        items=tuple(items),
        discount_lines=tuple(discount_lines),
        discounts=discounts,
        deposit_placement=placement,
        subtotal_line=subtotal_line,
        total_line=total_line,
        stated_subtotal=_amount(by_number[subtotal_line]),
        stated_total=_amount(by_number[total_line]),
    )


def enumerate_interpretations(
    lines: tuple[ReceiptLine, ...],
) -> list[Interpretation] | None:
    """List every interpretation in deterministic order.

    The order is line order of the choice points, first alternative first.
    The receipt must have at least one ``subtotal`` and one ``total`` line.

    Args:
        lines: The classified lines.

    Returns:
        list[Interpretation] | None: The interpretations, or ``None`` when
        the combination count exceeds ``INTERPRETATION_CAP`` (none is built).
    """
    if interpretation_count(lines) > INTERPRETATION_CAP:
        return None
    interpretations: list[Interpretation] = []
    # Walk the product of the alternatives; the last choice point varies fastest.
    for choices in itertools.product(*_choice_points(lines)):
        interpretation = _build_interpretation(lines, choices)
        if interpretation is not None:
            interpretations.append(interpretation)
    return interpretations


def passes_checks(
    interpretation: Interpretation, lines: tuple[ReceiptLine, ...]
) -> bool:
    """Apply the R5 subtotal and total checks in exact ``Decimal`` equality.

    Args:
        interpretation: The reading to check.
        lines: The classified lines (for tax, fee, tip, and deposit sums).

    Returns:
        bool: ``True`` when both checks hold.
    """
    deposits = kind_sum(lines, LineKind.DEPOSIT)
    inside = interpretation.deposit_placement == "inside"
    items = sum((item.line_total for item in interpretation.items), _ZERO)
    subtotal = items - interpretation.discounts + (deposits if inside else _ZERO)
    total = (
        interpretation.stated_subtotal
        + kind_sum(lines, LineKind.TAX)
        + kind_sum(lines, LineKind.FEE)
        + kind_sum(lines, LineKind.TIP)
        + (_ZERO if inside else deposits)
    )
    return (
        subtotal == interpretation.stated_subtotal
        and total == interpretation.stated_total
    )


def reconcile(lines: tuple[ReceiptLine, ...]) -> ReconcileResult:
    """Apply the R5 outcome table to a classified receipt.

    Args:
        lines: The classified lines.

    Returns:
        ReconcileResult: The flags and, when there is none, the earliest
        passing interpretation.
    """
    flags: list[ReceiptFlag] = []
    # Missing stated values make the checks impossible to evaluate.
    if not _kind_lines(lines, LineKind.SUBTOTAL):
        flags.append(ReceiptFlag.SUBTOTAL_MISSING)
    if not _kind_lines(lines, LineKind.TOTAL):
        flags.append(ReceiptFlag.TOTAL_MISSING)
    if flags:
        return ReconcileResult(flags=tuple(flags), accepted=None)
    interpretations = enumerate_interpretations(lines)
    if interpretations is None:
        return ReconcileResult(
            flags=(ReceiptFlag.TOO_MANY_INTERPRETATIONS,), accepted=None
        )
    # Keep the passing interpretations in enumeration order.
    passing = [item for item in interpretations if passes_checks(item, lines)]
    if not passing:
        return ReconcileResult(flags=(ReceiptFlag.UNRECONCILED,), accepted=None)
    # Passing readings that agree on every item and amount are one reading.
    if any(item.signature() != passing[0].signature() for item in passing[1:]):
        return ReconcileResult(flags=(ReceiptFlag.AMBIGUOUS,), accepted=None)
    return ReconcileResult(flags=(), accepted=passing[0])
