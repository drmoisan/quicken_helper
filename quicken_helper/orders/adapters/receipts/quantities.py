"""Receipt count markers and the line identity (rule R4 and decision D11).

A count marker states that an item line covers ``n`` units:
``<n> @ <price>``, ``<n> x <price>``, ``<n> for <price>`` (a group price), and
``QTY <n>``, with an integer ``n`` of at least 1. A marker is inline (inside an
item line, before its amount token) or standalone (a whole line, which R5
attaches to an adjacent item). Pack markers (``<n> PK``, ``<n> CT``,
``PACK OF <n>``) and weighed quantities with a decimal point are never counts.

A count is usable only when its line identity holds in exact ``Decimal``
arithmetic; the reconciliation decides whether the receipt accepts it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from quicken_helper.orders.adapters.receipts.lines import STANDALONE_COUNT_MARKER

__all__ = [
    "CountMarker",
    "identity_holds",
    "parse_inline_marker",
    "parse_standalone_marker",
    "unit_price_for",
]

type MarkerOp = Literal["@", "x", "for", "qty"]

_CENT = Decimal("0.01")

# An inline count marker inside the text before an item's amount token. The
# lookarounds keep a weighed quantity such as ``1.25 @`` (decimal point before
# or after the digits) and a digit run inside a longer number from matching.
_INLINE_COUNT_MARKER = re.compile(
    r"(?<![\d.])(?P<n>[1-9]\d*)\s*(?P<op>@|x|for)\s*\$?(?P<price>\d+\.\d{2})(?![\d.])"
    r"|\bQTY\s+(?P<qty>[1-9]\d*)\b(?!\.)",
    re.IGNORECASE,
)


@dataclass(frozen=True, kw_only=True)
class CountMarker:
    """A parsed count marker.

    Attributes:
        n: The unit count, at least 1.
        op: ``@``, ``x``, ``for`` (group price), or ``qty``.
        price: The stated unit price (``@``, ``x``) or group price (``for``);
            ``None`` for ``qty``.
    """

    n: int
    op: MarkerOp
    price: Decimal | None


def _marker_from_match(match: re.Match[str]) -> CountMarker:
    """Build a ``CountMarker`` from a match of either marker pattern.

    Args:
        match: A match with the groups ``n``, ``op``, ``price``, and ``qty``.

    Returns:
        CountMarker: The marker the match describes.
    """
    qty = match.group("qty")
    # The QTY form carries only a count; the other forms carry a price.
    if qty is not None:
        return CountMarker(n=int(qty), op="qty", price=None)
    op_text = match.group("op").lower()
    op: MarkerOp = "for" if op_text == "for" else "x" if op_text == "x" else "@"
    return CountMarker(
        n=int(match.group("n")), op=op, price=Decimal(match.group("price"))
    )


def parse_standalone_marker(text: str) -> CountMarker | None:
    """Return the marker when the trimmed line is only a count marker.

    Args:
        text: A whole receipt line.

    Returns:
        CountMarker | None: The marker, or ``None`` for any other line.
    """
    match = STANDALONE_COUNT_MARKER.fullmatch(text.strip())
    return None if match is None else _marker_from_match(match)


def parse_inline_marker(prefix: str) -> CountMarker | None:
    """Return the first count marker inside an item line's text.

    Args:
        prefix: The text of an item line before its amount token.

    Returns:
        CountMarker | None: The first marker, or ``None`` when the text holds
        only pack markers, weighed quantities, or no marker.
    """
    match = _INLINE_COUNT_MARKER.search(prefix)
    return None if match is None else _marker_from_match(match)


def _exact_share(line_total: Decimal, n: int) -> Decimal | None:
    """Return ``line_total / n`` when it is exact to two decimal places.

    Args:
        line_total: The printed line total.
        n: The unit count.

    Returns:
        Decimal | None: The two-place unit price, or ``None`` when the
        division leaves a remainder below one cent.
    """
    share = (line_total / n).quantize(_CENT)
    return share if share * n == line_total else None


def identity_holds(marker: CountMarker, line_total: Decimal) -> bool:
    """Return whether the marker's line identity holds for a line total.

    ``@`` and ``x``: ``n * price == line_total``. ``for``: the group price
    equals the line total and the line total divided by ``n`` is exact to two
    places. ``qty``: the line total divided by ``n`` is exact to two places.

    Args:
        marker: The count marker.
        line_total: The printed line total of the item.

    Returns:
        bool: ``True`` when the identity holds exactly.
    """
    # Route by marker form; each form has its own exact identity.
    if marker.op == "qty":
        return _exact_share(line_total, marker.n) is not None
    if marker.op == "for":
        return (
            marker.price == line_total
            and _exact_share(line_total, marker.n) is not None
        )
    return marker.price is not None and marker.price * marker.n == line_total


def unit_price_for(marker: CountMarker, line_total: Decimal) -> Decimal:
    """Return the unit price of an accepted count: ``line_total / n``.

    Args:
        marker: A marker whose identity holds for ``line_total``.
        line_total: The printed line total.

    Returns:
        Decimal: The exact two-place unit price.

    Raises:
        ValueError: When the identity does not hold.
    """
    share = _exact_share(line_total, marker.n)
    if share is None or not identity_holds(marker, line_total):
        raise ValueError("count marker identity does not hold for the line total")
    return share
