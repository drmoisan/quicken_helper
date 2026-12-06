"""The receipt amount token (rule R2).

An amount token is a decimal amount at the end of a receipt line, after
optional trailing whitespace, preceded by whitespace or the start of the line.
A leading or a trailing ``-`` makes the amount negative; both together is not
a token. Thousands separators are removed before conversion, and the value is
a ``Decimal`` built from the matched digits, never from a binary float.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal

__all__ = ["AmountToken", "find_amount_token"]

# Optional leading sign, optional dollar sign, an integer part with either
# comma-grouped thousands or plain digits, exactly two decimals, an optional
# trailing sign, then only whitespace to the end of the line. The lookbehind
# requires whitespace or the line start before the token.
_AMOUNT_PATTERN = re.compile(
    r"(?:(?<=\s)|^)"
    r"(?P<lead>-)?\$?"
    r"(?P<whole>\d{1,3}(?:,\d{3})+|\d+)\.(?P<cents>\d{2})"
    r"(?P<trail>-)?\s*\Z"
)


@dataclass(frozen=True, kw_only=True)
class AmountToken:
    """The amount token found at the end of one receipt line.

    Attributes:
        value: The signed amount as an exact ``Decimal``.
        start: The index in the line where the token begins, so that the text
            before the token (``line[:start]``) can be classified.
    """

    value: Decimal
    start: int


def find_amount_token(text: str) -> AmountToken | None:
    """Return the amount token at the end of ``text``, or ``None``.

    Args:
        text: One receipt line, without a line terminator.

    Returns:
        AmountToken | None: The token, or ``None`` when the line does not end
        in a valid amount or carries both a leading and a trailing sign.
    """
    match = _AMOUNT_PATTERN.search(text)
    if match is None:
        return None
    leading = match.group("lead") is not None
    trailing = match.group("trail") is not None
    # A sign on both sides is ambiguous, so the rule rejects the token.
    if leading and trailing:
        return None
    digits = match.group("whole").replace(",", "")
    value = Decimal(f"{digits}.{match.group('cents')}")
    return AmountToken(
        value=-value if leading or trailing else value, start=match.start()
    )
