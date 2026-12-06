"""Receipt parsing: lines, items, sums, merchant, date, and flags (R1 to R7).

``parse_receipt`` splits and classifies the receipt text, reconciles it (R5),
links each deposit to the nearest preceding item (R6), sums the tax, fee,
tip, deposit, and discount lines, and reads the merchant and purchase date
(R7). Every flag is reported together; a flagged receipt carries no accepted
count, so every item has quantity 1 and its printed line total. The result is
a value object; nothing is stored or logged here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from quicken_helper.orders.adapters.receipts.lines import (
    LineKind,
    ReceiptLine,
    classify_lines,
    split_lines,
)
from quicken_helper.orders.adapters.receipts.reconcile import (
    DepositPlacement,
    InterpretedItem,
    ReceiptFlag,
    kind_sum,
    line_description,
    reconcile,
)

__all__ = ["ReceiptDeposit", "ReceiptResult", "parse_receipt"]

_ONE = Decimal("1")
_ZERO = Decimal("0")

# The R7 date patterns: YYYY-MM-DD, MM/DD/YYYY, MM-DD-YYYY, and MM/DD/YY (read
# as 20YY, month first). The digit lookarounds keep a pattern from matching
# inside a longer digit run, so MM/DD/YY never matches inside MM/DD/YYYY.
_DATE_PATTERN = re.compile(
    r"(?<!\d)(?:"
    r"(?P<iso_y>\d{4})-(?P<iso_m>\d{2})-(?P<iso_d>\d{2})"
    r"|(?P<us_m>\d{2})(?P<sep>[/-])(?P<us_d>\d{2})(?P=sep)(?P<us_y>\d{4})"
    r"|(?P<short_m>\d{2})/(?P<short_d>\d{2})/(?P<short_y>\d{2})"
    r")(?!\d)"
)
_LETTER = re.compile(r"[^\W\d_]")


@dataclass(frozen=True, kw_only=True)
class ReceiptDeposit:
    """A deposit line and the item line it belongs to.

    Attributes:
        line_number: The deposit line.
        description: The deposit line text before its amount, trimmed.
        amount: The deposit amount.
        linked_line: The nearest preceding ``item`` line, or ``None``.
    """

    line_number: int
    description: str
    amount: Decimal
    linked_line: int | None


@dataclass(frozen=True, kw_only=True)
class ReceiptResult:
    """The parse of one receipt.

    Attributes:
        lines: Every line with its number, unchanged text, and kind.
        items: The items with quantity, unit price, and printed line total.
        deposits: The deposit lines with their item links.
        tax: Sum of ``tax`` lines.
        fees: Sum of ``fee`` lines.
        tips: Sum of ``tip`` lines.
        deposit_total: Sum of ``deposit`` lines.
        discounts: Sum of the absolute discount amounts.
        stated_subtotal: The stated subtotal (the accepted interpretation's,
            or the earliest ``subtotal`` line when flagged), or ``None``.
        stated_total: The stated total, likewise, or ``None``.
        deposit_placement: ``inside`` or ``outside`` the stated subtotal for
            an accepted receipt, ``None`` when flagged.
        merchant: The R7 merchant, or ``None``.
        purchase_date: The R7 purchase date, or ``None``.
        flags: Every flag that applies; empty when the receipt is accepted.
        normalized_text: The newline-normalized text (lines joined by LF).
    """

    lines: tuple[ReceiptLine, ...]
    items: tuple[InterpretedItem, ...]
    deposits: tuple[ReceiptDeposit, ...]
    tax: Decimal
    fees: Decimal
    tips: Decimal
    deposit_total: Decimal
    discounts: Decimal
    stated_subtotal: Decimal | None
    stated_total: Decimal | None
    deposit_placement: DepositPlacement | None
    merchant: str | None
    purchase_date: date | None
    flags: tuple[ReceiptFlag, ...]
    normalized_text: str


def _first_amount(lines: tuple[ReceiptLine, ...], kind: LineKind) -> Decimal | None:
    """Return the amount of the earliest line of a kind, or ``None``.

    Args:
        lines: The classified lines.
        kind: The kind to look for.

    Returns:
        Decimal | None: The earliest amount, or ``None`` when no line has it.
    """
    # The lines are in receipt order, so the first match is the earliest.
    for line in lines:
        if line.kind is kind:
            return line.amount
    return None


def _flagged_items(lines: tuple[ReceiptLine, ...]) -> tuple[InterpretedItem, ...]:
    """Return every ``item`` line with quantity 1 and its printed line total.

    Args:
        lines: The classified lines.

    Returns:
        tuple[InterpretedItem, ...]: The items of a flagged receipt.
    """
    items: list[InterpretedItem] = []
    # A flagged receipt accepts no count, so each item line is one unit.
    for line in lines:
        if line.kind is LineKind.ITEM and line.amount is not None:
            items.append(
                InterpretedItem(
                    line_number=line.number,
                    description=line_description(line),
                    quantity=_ONE,
                    unit_price=line.amount,
                    line_total=line.amount,
                )
            )
    return tuple(items)


def _deposits(lines: tuple[ReceiptLine, ...]) -> tuple[ReceiptDeposit, ...]:
    """Return each deposit line linked to the nearest preceding item line.

    Args:
        lines: The classified lines.

    Returns:
        tuple[ReceiptDeposit, ...]: The deposits in line order.
    """
    deposits: list[ReceiptDeposit] = []
    last_item: int | None = None
    # Walk in order, remembering the latest item line for each deposit's link.
    for line in lines:
        if line.kind is LineKind.ITEM:
            last_item = line.number
        elif line.kind is LineKind.DEPOSIT and line.amount is not None:
            deposits.append(
                ReceiptDeposit(
                    line_number=line.number,
                    description=line_description(line),
                    amount=line.amount,
                    linked_line=last_item,
                )
            )
    return tuple(deposits)


def _merchant(lines: tuple[ReceiptLine, ...], merchant: str | None) -> str | None:
    """Return the R7 merchant: the param, else the earliest qualifying header.

    A header line precedes every ``item`` line, has kind ``other``, and
    contains a letter.

    Args:
        lines: The classified lines.
        merchant: The ``merchant`` param, or ``None``.

    Returns:
        str | None: The trimmed merchant, or ``None`` when neither source has one.
    """
    # A non-empty param overrides the receipt header.
    if merchant is not None and merchant.strip():
        return merchant.strip()
    # Scan the header region: stop at the first item line.
    for line in lines:
        if line.kind is LineKind.ITEM:
            break
        if line.kind is LineKind.OTHER and _LETTER.search(line.text) is not None:
            return line.text.strip()
    return None


def _date_from_match(match: re.Match[str]) -> date | None:
    """Return the calendar date of a pattern match, or ``None`` when invalid.

    Args:
        match: A match of ``_DATE_PATTERN``.

    Returns:
        date | None: The date, or ``None`` for an impossible calendar date.
    """
    # Route by the alternative that matched; MM/DD/YY reads the year as 20YY.
    if match.group("iso_y") is not None:
        year, month, day = match.group("iso_y", "iso_m", "iso_d")
    elif match.group("us_y") is not None:
        year, month, day = match.group("us_y", "us_m", "us_d")
    else:
        short_year, month, day = match.group("short_y", "short_m", "short_d")
        year = f"20{short_year}"
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


def _purchase_date(
    lines: tuple[ReceiptLine, ...], purchase_date: date | None
) -> date | None:
    """Return the R7 purchase date: the param, else the earliest valid date.

    Args:
        lines: The classified lines.
        purchase_date: The ``purchase_date`` param, or ``None``.

    Returns:
        date | None: The date, or ``None`` when no valid date is found.
    """
    if purchase_date is not None:
        return purchase_date
    # Search line by line, left to right, skipping invalid calendar dates.
    for line in lines:
        for match in _DATE_PATTERN.finditer(line.text):
            found = _date_from_match(match)
            if found is not None:
                return found
    return None


def parse_receipt(
    text: str, merchant: str | None = None, purchase_date: date | None = None
) -> ReceiptResult:
    """Parse receipt text into lines, items, sums, merchant, date, and flags.

    Args:
        text: The receipt text (any newline convention).
        merchant: Optional merchant that overrides the receipt header.
        purchase_date: Optional purchase date that overrides the text.

    Returns:
        ReceiptResult: The parse; ``flags`` is empty only for a reconciled
        receipt with a merchant and a date.
    """
    lines = classify_lines(split_lines(text))
    outcome = reconcile(lines)
    found_merchant = _merchant(lines, merchant)
    found_date = _purchase_date(lines, purchase_date)
    flags = list(outcome.flags)
    # Merchant and date flags are reported together with the R5 flags.
    if found_merchant is None:
        flags.append(ReceiptFlag.MERCHANT_MISSING)
    if found_date is None:
        flags.append(ReceiptFlag.DATE_MISSING)
    accepted = outcome.accepted
    discount_lines = [line for line in lines if line.kind is LineKind.DISCOUNT]
    # An accepted reading fixes the items, discounts, and stated values; any
    # flag falls back to quantity 1 items and the earliest stated lines.
    if accepted is not None and not flags:
        items = accepted.items
        discounts = accepted.discounts
        stated_subtotal: Decimal | None = accepted.stated_subtotal
        stated_total: Decimal | None = accepted.stated_total
        placement: DepositPlacement | None = accepted.deposit_placement
    else:
        items = _flagged_items(lines)
        discounts = sum(
            (abs(line.amount) for line in discount_lines if line.amount is not None),
            _ZERO,
        )
        stated_subtotal = _first_amount(lines, LineKind.SUBTOTAL)
        stated_total = _first_amount(lines, LineKind.TOTAL)
        placement = None
    return ReceiptResult(
        lines=lines,
        items=items,
        deposits=_deposits(lines),
        tax=kind_sum(lines, LineKind.TAX),
        fees=kind_sum(lines, LineKind.FEE),
        tips=kind_sum(lines, LineKind.TIP),
        deposit_total=kind_sum(lines, LineKind.DEPOSIT),
        discounts=discounts,
        stated_subtotal=stated_subtotal,
        stated_total=stated_total,
        deposit_placement=placement,
        merchant=found_merchant,
        purchase_date=found_date,
        flags=tuple(flags),
        normalized_text="\n".join(line.text for line in lines),
    )
