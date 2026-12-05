"""Key normalization shared by the decision cache and the learned rules (D9).

``normalize_key`` is the only function that derives a cache key or a
learned-rule key from an item description or a merchant name, so both stores
agree on which texts are equal.
"""

from __future__ import annotations

import unicodedata

__all__ = ["normalize_key"]


def normalize_key(text: str) -> str:
    """Return the normalized form of ``text`` used as a lookup key.

    The steps are Unicode NFKC normalization, case folding, collapse of every
    whitespace run to one space, and removal of leading and trailing
    whitespace. Case folding can produce text that is no longer NFKC, so the
    steps repeat until the text no longer changes; the result is a fixed
    point, which makes the function idempotent.

    Args:
        text: An item description or a merchant name.

    Returns:
        str: The normalized key; empty when ``text`` holds only whitespace.
    """
    current = text
    # Repeat the pass until it changes nothing; each pass only shortens or
    # canonicalizes the text, so a few passes reach the fixed point.
    while True:
        folded = unicodedata.normalize("NFKC", current).casefold()
        collapsed = " ".join(folded.split())
        if collapsed == current:
            return collapsed
        current = collapsed
