"""Description normalization and deposit detection (FR-12, FR-15).

Normalization maps an item description to the text that list matching and
the judgment cache use: lowercase, no size tokens, no punctuation outside
numbers, single spaces, and no modifier or premium-brand tokens, so that an
organic or premium-brand item reads as its conventional equivalent.
"""

from __future__ import annotations

from collections.abc import Sequence

from quicken_helper.grocery.units import strip_size_tokens

__all__ = ["is_deposit", "normalize_description"]

_DROPPED = "'’"
_NUMBER_PUNCTUATION = "/."


def normalize_description(
    description: str,
    *,
    modifiers: Sequence[str] = (),
    premium_brands: Sequence[str] = (),
) -> str:
    """Return the normalized form of ``description``.

    The steps run in this order: lowercase; remove size tokens (while the
    punctuation of a size such as ``16.9 fl oz`` is still present); remove
    punctuation except ``/`` and ``.`` between digits; collapse whitespace;
    remove modifier and premium-brand tokens.

    Args:
        description: The item text as stored.
        modifiers: Modifier terms to remove, for example ``organic``.
        premium_brands: Premium-brand terms to remove.

    Returns:
        str: The normalized text; empty when nothing remains.
    """
    lowered = strip_size_tokens(description.lower())
    words = _strip_punctuation(lowered).split()
    # Remove each configured term; a term is normalized the same way, so a
    # multi-word brand is removed as a phrase.
    for term in (*modifiers, *premium_brands):
        words = _remove_phrase(words, _strip_punctuation(term.lower()).split())
    return " ".join(words)


def is_deposit(description: str, deposit_patterns: Sequence[str]) -> bool:
    """Return whether ``description`` matches a deposit pattern.

    A pattern matches when its words appear in the description as a run of
    whole words, ignoring case and punctuation.

    Args:
        description: The item text as stored.
        deposit_patterns: Deposit texts of the list file.

    Returns:
        bool: ``True`` for a deposit line.
    """
    words = _strip_punctuation(description.lower()).split()
    # Test each pattern as a whole-word phrase of the description.
    for pattern in deposit_patterns:
        phrase = _strip_punctuation(pattern.lower()).split()
        if phrase and _find_phrase(words, phrase) >= 0:
            return True
    return False


def _strip_punctuation(text: str) -> str:
    """Remove punctuation from ``text`` except inside numbers.

    An apostrophe is dropped so a possessive stays one word; a ``/`` or ``.``
    between two digits is kept; any other character that is not a letter,
    digit, or whitespace becomes a space.

    Args:
        text: Lowercase text.

    Returns:
        str: Text of letters, digits, spaces, and in-number ``/`` and ``.``.
    """
    kept: list[str] = []
    # Decide each character from its own class and, for "/" and ".", from
    # the characters on both sides.
    for index, char in enumerate(text):
        if char.isalnum() or char.isspace():
            kept.append(char)
        elif char in _DROPPED:
            continue
        elif (
            char in _NUMBER_PUNCTUATION
            and 0 < index < len(text) - 1
            and text[index - 1].isdigit()
            and text[index + 1].isdigit()
        ):
            kept.append(char)
        else:
            kept.append(" ")
    return "".join(kept)


def _find_phrase(words: Sequence[str], phrase: Sequence[str]) -> int:
    """Return the index of the first occurrence of ``phrase`` in ``words``.

    Args:
        words: The words to search.
        phrase: A non-empty run of words.

    Returns:
        int: The start index, or ``-1`` when the phrase does not occur.
    """
    size = len(phrase)
    # Compare the phrase with each window of the same length.
    for start in range(len(words) - size + 1):
        if list(words[start : start + size]) == list(phrase):
            return start
    return -1


def _remove_phrase(words: list[str], phrase: Sequence[str]) -> list[str]:
    """Return ``words`` without any occurrence of ``phrase``.

    Args:
        words: The words of a description.
        phrase: The words of one term; an empty phrase removes nothing.

    Returns:
        list[str]: The remaining words in order.
    """
    if not phrase:
        return words
    remaining = words
    # Cut out one occurrence per pass until none is left.
    while (start := _find_phrase(remaining, phrase)) >= 0:
        remaining = remaining[:start] + remaining[start + len(phrase) :]
    return remaining
