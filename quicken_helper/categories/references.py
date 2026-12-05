"""Anchored reference extraction and resolution for rule and description text (D-V3).

A reference starts where a display prefix followed by ``": "`` occurs at the start
of the text or after a character that is not a letter or digit. It resolves when
the text at that start begins with a resolution target that is followed by the end
of the text or by a character that is not a letter or digit. Targets are the
category names, their hierarchy ancestors of at least two segments, and the names
with one trailing parenthesized qualifier removed. Short forms without a group
prefix are not references and are not validated.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Final

from quicken_helper.categories.model import NAME_SEPARATOR

FRAGMENT_LIMIT: Final[int] = 80
_FRAGMENT_DELIMITERS: Final[tuple[str, ...]] = (")", ".", ";", ",")
_QUALIFIER_PATTERN: Final[re.Pattern[str]] = re.compile(r"^(.*\S)\s*\([^()]*\)$")


def display_prefixes(names: Iterable[str]) -> frozenset[str]:
    """Return the first segments of every name that contains a separator.

    Args:
        names: The category names of a definition.

    Returns:
        The set of first segments; names without a separator contribute nothing.
    """
    # Keep the first segment of each multi-segment name; single-segment names are
    # not display prefixes, so text after them is never a reference.
    return frozenset(
        name.split(NAME_SEPARATOR, 1)[0] for name in names if NAME_SEPARATOR in name
    )


def resolution_targets(names: Iterable[str]) -> frozenset[str]:
    """Return every text that a reference may resolve to.

    Args:
        names: The category names of a definition.

    Returns:
        The names, their ancestors of at least two segments, and the names with
        one trailing parenthesized qualifier removed.
    """
    targets: set[str] = set()
    # Add each name, its multi-segment ancestors, and its qualifier-stripped form.
    for name in names:
        targets.add(name)
        segments = name.split(NAME_SEPARATOR)
        # Ancestors end just before a separator and keep at least two segments.
        for count in range(2, len(segments)):
            targets.add(NAME_SEPARATOR.join(segments[:count]))
        match = _QUALIFIER_PATTERN.match(name)
        # Only a name that ends in one parenthesized qualifier has a stripped form.
        if match is not None:
            targets.add(match.group(1))
    return frozenset(targets)


def _is_boundary(text: str, index: int) -> bool:
    """Return whether ``index`` is the end of ``text`` or a non-alphanumeric character.

    Args:
        text: The text being scanned.
        index: The position just after a candidate match.

    Returns:
        True when the match ends at a word boundary.
    """
    return index >= len(text) or not text[index].isalnum()


def _reference_starts(text: str, prefixes: frozenset[str]) -> list[int]:
    """Return the sorted positions where a reference starts in ``text``.

    Args:
        text: The rule or description text.
        prefixes: The display prefixes of the definition.

    Returns:
        The start positions in ascending order, without duplicates.
    """
    starts: set[int] = set()
    # Find every occurrence of each "<prefix>: " marker that is anchored at the text
    # start or after a non-alphanumeric character.
    for prefix in prefixes:
        marker = prefix + NAME_SEPARATOR
        index = text.find(marker)
        # Walk the occurrences of this marker from left to right.
        while index != -1:
            # A marker glued to a preceding letter or digit is part of another word.
            if index == 0 or not text[index - 1].isalnum():
                starts.add(index)
            index = text.find(marker, index + 1)
    return sorted(starts)


def _fragment(text: str) -> str:
    """Return a reference fragment cut at the first delimiter and at 80 characters.

    Args:
        text: The text from the reference start to the end of the attribute.

    Returns:
        The text before the first ``)``, ``.``, ``;``, or ``,``, at most 80 characters.
    """
    end = len(text)
    # Stop at the earliest delimiter present in the text.
    for delimiter in _FRAGMENT_DELIMITERS:
        position = text.find(delimiter)
        if position != -1:
            end = min(end, position)
    return text[: min(end, FRAGMENT_LIMIT)]


def find_unresolved(text: str, names: Iterable[str]) -> tuple[str, ...]:
    """Return the fragments of every reference in ``text`` that resolves to no target.

    Args:
        text: A rule or description attribute value.
        names: The category names of the definition.

    Returns:
        One fragment per unresolved reference, in text order; empty when every
        reference resolves.
    """
    name_list = tuple(names)
    prefixes = display_prefixes(name_list)
    targets = resolution_targets(name_list)
    unresolved: list[str] = []
    # Check each anchored start against every target; any target that matches and
    # ends at a word boundary resolves it (the longest such target included).
    for start in _reference_starts(text, prefixes):
        resolved = any(
            text.startswith(target, start) and _is_boundary(text, start + len(target))
            for target in targets
        )
        if not resolved:
            unresolved.append(_fragment(text[start:]))
    return tuple(unresolved)
