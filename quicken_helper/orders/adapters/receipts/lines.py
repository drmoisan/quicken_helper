"""Lossless receipt lines and their kinds (rules R1 and R3).

``split_lines`` newline-normalizes receipt text and splits it on ``\\n`` only,
so joining the line texts with ``\\n`` gives the normalized text back.
``classify_lines`` assigns each line one ``LineKind`` and never removes,
merges, reorders, or edits a line.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from decimal import Decimal
from enum import StrEnum

from quicken_helper.orders.adapters.receipts.amounts import find_amount_token

__all__ = [
    "STANDALONE_COUNT_MARKER",
    "LineKind",
    "ReceiptLine",
    "classify_line",
    "classify_lines",
    "is_standalone_count_marker",
    "normalize_newlines",
    "split_lines",
]

# A whole line that is only a count marker: ``<n> @ <price>``, ``<n> x
# <price>``, ``<n> for <price>``, or ``QTY <n>``, with an integer ``n`` of at
# least 1. A quantity with a decimal point (a weighed line) never matches.
STANDALONE_COUNT_MARKER = re.compile(
    r"(?:(?P<n>[1-9]\d*)\s*(?P<op>@|x|for)\s*\$?(?P<price>\d+\.\d{2})"
    r"|QTY\s+(?P<qty>[1-9]\d*))",
    re.IGNORECASE,
)


class LineKind(StrEnum):
    """The kind of a receipt line (the R3 table)."""

    QUANTITY_DETAIL = "quantity_detail"
    OTHER = "other"
    SUBTOTAL = "subtotal"
    DEPOSIT = "deposit"
    TAX = "tax"
    TIP = "tip"
    FEE = "fee"
    TOTAL = "total"
    PAYMENT = "payment"
    DISCOUNT = "discount"
    ITEM = "item"


@dataclass(frozen=True, kw_only=True)
class ReceiptLine:
    """One line of a receipt, numbered from 1, with its text unchanged.

    Attributes:
        number: The 1-based line number.
        text: The line text exactly as it appears in the normalized input.
        kind: The R3 kind, or ``None`` before classification.
        amount: The amount token value, or ``None`` when the line has none or
            is a ``quantity_detail`` line.
    """

    number: int
    text: str
    kind: LineKind | None = None
    amount: Decimal | None = None


# Keyword rules for the kinds decided by the text before the amount token, in
# R3 order; the first rule whose pattern matches decides the kind.
_KEYWORD_RULES: tuple[tuple[LineKind, re.Pattern[str]], ...] = tuple(
    (kind, re.compile(r"\b(?:" + "|".join(words) + r")\b", re.IGNORECASE))
    for kind, words in (
        (LineKind.SUBTOTAL, ("SUBTOTAL", "SUB TOTAL", "SUB-TOTAL")),
        (LineKind.DEPOSIT, ("DEPOSIT", "BOTTLE DEP", "CRV", "REDEMPTION")),
        (LineKind.TAX, ("TAX",)),
        (LineKind.TIP, ("TIP", "GRATUITY")),
        (LineKind.FEE, ("FEE", "SURCHARGE", "DELIVERY", "SHIPPING")),
        (LineKind.TOTAL, ("TOTAL",)),
        (
            LineKind.PAYMENT,
            (
                "CASH",
                "CHANGE",
                "VISA",
                "MASTERCARD",
                "DEBIT",
                "CREDIT",
                "TENDER",
                "PAYMENT",
                "BALANCE",
            ),
        ),
        (LineKind.DISCOUNT, ("DISCOUNT", "COUPON", "SAVINGS")),
    )
)


def normalize_newlines(text: str) -> str:
    """Replace ``\\r\\n`` and a lone ``\\r`` with ``\\n``; change nothing else.

    Args:
        text: The receipt text.

    Returns:
        str: The newline-normalized text.
    """
    return text.replace("\r\n", "\n").replace("\r", "\n")


def split_lines(text: str) -> tuple[ReceiptLine, ...]:
    """Split newline-normalized text on ``\\n`` only into numbered lines.

    Other line-like characters (form feed, vertical tab, U+2028) stay inside
    their line, so the split is lossless.

    Args:
        text: The receipt text; it is newline-normalized first.

    Returns:
        tuple[ReceiptLine, ...]: The unclassified lines, numbered from 1.
    """
    parts = normalize_newlines(text).split("\n")
    # Number every part consecutively from 1 without trimming its text.
    return tuple(
        ReceiptLine(number=index, text=part) for index, part in enumerate(parts, 1)
    )


def is_standalone_count_marker(text: str) -> bool:
    """Return whether the trimmed line is only a count marker (R3 order 1).

    Args:
        text: The line text.

    Returns:
        bool: ``True`` when the whole trimmed line is a count marker.
    """
    return STANDALONE_COUNT_MARKER.fullmatch(text.strip()) is not None


def classify_line(line: ReceiptLine) -> ReceiptLine:
    """Return a copy of ``line`` with its R3 kind and amount set.

    Args:
        line: The line to classify; its number and text are kept.

    Returns:
        ReceiptLine: The same line with ``kind`` and ``amount`` set.
    """
    # Order 1 is checked on the whole line before the amount token applies.
    if is_standalone_count_marker(line.text):
        return replace(line, kind=LineKind.QUANTITY_DETAIL, amount=None)
    token = find_amount_token(line.text)
    # Order 2: a line without an amount token carries no money.
    if token is None:
        return replace(line, kind=LineKind.OTHER, amount=None)
    prefix = line.text[: token.start]
    # Orders 3 to 10: the earliest keyword rule that matches decides the kind.
    for kind, pattern in _KEYWORD_RULES:
        if pattern.search(prefix) is not None:
            return replace(line, kind=kind, amount=token.value)
    # Order 10 also covers a negative amount; order 11 is every other line.
    kind = LineKind.DISCOUNT if token.value < 0 else LineKind.ITEM
    return replace(line, kind=kind, amount=token.value)


def classify_lines(lines: tuple[ReceiptLine, ...]) -> tuple[ReceiptLine, ...]:
    """Classify every line, keeping the count, order, and text unchanged.

    Args:
        lines: The lines of ``split_lines``.

    Returns:
        tuple[ReceiptLine, ...]: The same lines with ``kind`` and ``amount``.
    """
    # Classify each line independently; the result has one entry per input.
    return tuple(classify_line(line) for line in lines)
