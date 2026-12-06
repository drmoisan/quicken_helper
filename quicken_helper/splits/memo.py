"""The split memo rule (SB16) and the QIF split category field (SB17).

The memo of a split lists the names of its items. When the joined names do not
fit the memo limit, the memo is shortened deterministically: first to a prefix
of whole names followed by ``+N more``, and when no whole name fits, to a
truncated first name with an ellipsis. The module performs no I/O.
"""

from __future__ import annotations

from collections.abc import Sequence

__all__ = [
    "SPLIT_CATEGORY_FIELD_MAX_LENGTH",
    "SPLIT_MEMO_MAX_LENGTH",
    "build_memo",
    "category_field",
    "normalize_item_name",
]

# Unverified: the Quicken split memo limit is to be confirmed by the owner's
# QIF split-import test that gates held child 9; a correction is a one-line
# change here followed by a rebuild (the value is part of the input fingerprint).
SPLIT_MEMO_MAX_LENGTH = 64
"""The maximum memo length of one split (SB16, unverified)."""

SPLIT_CATEGORY_FIELD_MAX_LENGTH = 40
"""The maximum length of the QIF ``S`` category field before it is flagged (SB17)."""

_ELLIPSIS = "..."
_SEPARATOR = "; "


def normalize_item_name(name: str) -> str:
    """Normalize the whitespace of one item name for a memo (SB16 step 1).

    CR, LF, tab, and every other whitespace run become one space, and the
    ends are stripped.

    Args:
        name: The item description as stored.

    Returns:
        The normalized name; empty when the name holds only whitespace.
    """
    return " ".join(name.split())


def _more_suffix(remaining: int) -> str:
    """Return the ``+N more`` suffix for ``remaining`` omitted names.

    Args:
        remaining: The number of names left out of the memo; zero or more.

    Returns:
        ``" +N more"``, or an empty string when no name is left out.
    """
    return f" +{remaining} more" if remaining else ""


def build_memo(names: Sequence[str], limit: int = SPLIT_MEMO_MAX_LENGTH) -> str:
    """Build the memo of one split from its item names (SB16).

    The names are normalized, then the first of these forms whose length is
    at most ``limit`` is used: every name joined with ``"; "``; the longest
    prefix of at least one whole name followed by ``" +N more"``; the first
    name truncated and followed by ``"..."`` and the suffix. A result that
    still exceeds the limit (a limit shorter than the suffix) is cut to the
    limit, so the memo length never exceeds ``limit``.

    Args:
        names: The item names in order-line sequence.
        limit: The maximum memo length; at least one.

    Returns:
        The memo; empty when ``names`` is empty.

    Raises:
        ValueError: When ``limit`` is less than one.
    """
    if limit < 1:
        raise ValueError("The memo limit must be at least one.")
    # Normalize every name first, so lengths are measured on the stored text.
    normalized = [normalize_item_name(name) for name in names]
    if not normalized:
        return ""
    joined = _SEPARATOR.join(normalized)
    if len(joined) <= limit:
        return joined
    count = len(normalized)
    # Try the longest whole-name prefix first, so the memo keeps as many names
    # as fit; k = count is the joined form already rejected above.
    for kept in range(count - 1, 0, -1):
        candidate = _SEPARATOR.join(normalized[:kept]) + _more_suffix(count - kept)
        if len(candidate) <= limit:
            return candidate
    suffix = _more_suffix(count - 1)
    head_length = max(limit - len(suffix) - len(_ELLIPSIS), 0)
    return (normalized[0][:head_length] + _ELLIPSIS + suffix)[:limit]


def category_field(category: str, tag: str) -> str:
    """Return the QIF ``S`` category field of a split (SB17).

    Args:
        category: The category name exactly as the categorization supplies it.
        tag: The split tag; empty when the split has no tag.

    Returns:
        ``category`` when the tag is empty, otherwise ``category + "/" + tag``.
    """
    return f"{category}/{tag}" if tag else category
