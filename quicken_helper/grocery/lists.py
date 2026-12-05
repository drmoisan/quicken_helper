"""List matching, corrections, and the list version.

This module is pure: it matches normalized descriptions against the entries
of ``GroceryLists``, applies user corrections, and derives the list version.
The schema (validation and serialization) is in ``list_schema.py`` and is
re-exported here, so callers import the list functions from one module.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass

from quicken_helper.grocery.list_schema import (
    SCHEMA_VERSION,
    ListValidationError,
    lists_to_document,
    lists_to_text,
    parse_lists,
    parse_lists_text,
)
from quicken_helper.grocery.model import GroceryClass, GroceryLists, ListEntry
from quicken_helper.grocery.normalize import normalize_description

__all__ = [
    "SCHEMA_VERSION",
    "CorrectionError",
    "ListMatch",
    "ListValidationError",
    "apply_correction",
    "baseline_name",
    "list_version",
    "lists_to_document",
    "lists_to_text",
    "map_generic_name",
    "match_description",
    "parse_lists",
    "parse_lists_text",
]


class CorrectionError(ValueError):
    """Raised when a user correction cannot be applied to the lists."""


@dataclass(frozen=True, kw_only=True)
class ListMatch:
    """A list entry matched by a description.

    Attributes:
        entry: The matched entry.
        classification: The list the entry belongs to.
    """

    entry: ListEntry
    classification: GroceryClass


def list_version(lists: GroceryLists) -> str:
    """Return the version of ``lists``: the SHA-256 of its canonical JSON.

    Args:
        lists: The lists to hash.

    Returns:
        str: Lowercase hexadecimal digest; equal lists give equal versions.
    """
    canonical = json.dumps(
        lists_to_document(lists),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _normalize(lists: GroceryLists, text: str) -> str:
    """Normalize ``text`` with the modifier and brand tokens of ``lists``.

    Args:
        lists: The lists whose tokens apply.
        text: A description, a canonical name, or an alias.

    Returns:
        str: The normalized text.
    """
    return normalize_description(
        text, modifiers=lists.modifiers, premium_brands=lists.premium_brands
    )


def match_description(lists: GroceryLists, normalized: str) -> ListMatch | None:
    """Return the list entry that ``normalized`` matches, longest alias first.

    A canonical name or alias matches when its normalized words appear in the
    description as a run of whole words. The longest matching text wins; on
    equal length the necessary list and then file order decide, so the result
    is deterministic.

    Args:
        lists: The active lists.
        normalized: A description normalized with the tokens of ``lists``.

    Returns:
        ListMatch | None: The matched entry and its list, or ``None``.
    """
    padded = f" {normalized} "
    best: ListMatch | None = None
    best_length = 0
    groups = (
        (GroceryClass.NECESSARY, lists.necessary),
        (GroceryClass.DISCRETIONARY, lists.discretionary),
    )
    # Scan every name of every entry and keep the longest whole-word match.
    for classification, entries in groups:
        for entry in entries:
            for name in (entry.canonical, *entry.aliases):
                text = _normalize(lists, name)
                if len(text) > best_length and f" {text} " in padded:
                    best = ListMatch(entry=entry, classification=classification)
                    best_length = len(text)
    return best


def map_generic_name(lists: GroceryLists, generic_name: str) -> ListMatch | None:
    """Map the generic item name of a judgment to a list entry.

    The name is normalized and matched exactly as a description is, so the
    mapping is deterministic and a name that matches two aliases maps to the
    longer one.

    Args:
        lists: The active lists.
        generic_name: The generic name returned by a judgment.

    Returns:
        ListMatch | None: The matched entry and its list, or ``None``.
    """
    return match_description(lists, _normalize(lists, generic_name))


def baseline_name(entry: ListEntry) -> str:
    """Return the name a baseline price is looked up by.

    Args:
        entry: A list entry.

    Returns:
        str: The baseline equivalent when the entry sets one, otherwise the
        canonical name.
    """
    if entry.baseline is not None and entry.baseline.equivalent is not None:
        return entry.baseline.equivalent
    return entry.canonical


def apply_correction(
    lists: GroceryLists,
    normalized_description: str,
    classification: GroceryClass,
    canonical: str | None,
) -> GroceryLists:
    """Return ``lists`` with one user correction applied (FR-16).

    With a canonical name that exists in the chosen list, the description
    becomes an alias of that entry. With no canonical name, a new entry whose
    canonical name is the description is added to the chosen list; a canonical
    name that exists in neither list creates that entry with the description
    as its alias. The same alias is removed from every other entry so that
    the corrected entry is the one a later match returns.

    Args:
        lists: The active lists.
        normalized_description: The normalized description being corrected.
        classification: The list the user chose.
        canonical: The canonical entry the user named, or ``None``.

    Returns:
        GroceryLists: The corrected lists; equal to ``lists`` when the
        correction is already in effect.

    Raises:
        CorrectionError: When the description is empty, or when the named or
            implied canonical entry belongs to the other list.
    """
    if not normalized_description:
        raise CorrectionError("description is empty after normalization")
    target_name = (canonical or normalized_description).strip()
    target_key = target_name.lower()
    chosen, other = (
        (lists.necessary, lists.discretionary)
        if classification is GroceryClass.NECESSARY
        else (lists.discretionary, lists.necessary)
    )
    if _find_entry(other, target_key) is not None:
        raise CorrectionError("the canonical entry belongs to the other list")
    # The corrected text must match only the target entry afterwards.
    chosen = _without_alias(lists, chosen, normalized_description, keep=target_key)
    other = _without_alias(lists, other, normalized_description, keep=target_key)
    existing = _find_entry(chosen, target_key)
    alias_needed = _normalize(lists, target_name) != normalized_description
    # Routing: add an alias to the existing target entry, or append a new
    # entry named after the target; an entry that already matches is kept.
    if existing is None:
        aliases = (normalized_description,) if alias_needed else ()
        chosen = (*chosen, ListEntry(canonical=target_name, aliases=aliases))
    elif alias_needed and normalized_description not in existing.aliases:
        updated = dataclasses.replace(
            existing, aliases=(*existing.aliases, normalized_description)
        )
        # Swap the updated entry into its original position.
        chosen = tuple(updated if entry is existing else entry for entry in chosen)
    necessary, discretionary = (
        (chosen, other) if classification is GroceryClass.NECESSARY else (other, chosen)
    )
    return dataclasses.replace(lists, necessary=necessary, discretionary=discretionary)


def _find_entry(entries: Sequence[ListEntry], canonical_key: str) -> ListEntry | None:
    """Return the entry whose canonical name equals ``canonical_key``.

    Args:
        entries: The entries of one list.
        canonical_key: A canonical name, stripped and lowercase.

    Returns:
        ListEntry | None: The entry, or ``None`` when no entry has that name.
    """
    # Compare canonical names without regard to case or outer whitespace.
    for entry in entries:
        if entry.canonical.strip().lower() == canonical_key:
            return entry
    return None


def _without_alias(
    lists: GroceryLists,
    entries: tuple[ListEntry, ...],
    normalized_description: str,
    *,
    keep: str,
) -> tuple[ListEntry, ...]:
    """Remove an alias equal to the description from every non-target entry.

    Args:
        lists: The lists whose tokens normalize the aliases.
        entries: The entries of one list.
        normalized_description: The corrected description.
        keep: Canonical key of the target entry, which is left unchanged.

    Returns:
        tuple[ListEntry, ...]: The entries, unchanged where no alias matched.
    """
    cleaned: list[ListEntry] = []
    # Rebuild only the entries that hold the corrected text as an alias.
    for entry in entries:
        # Keep the aliases that normalize to a different text.
        aliases = tuple(
            alias
            for alias in entry.aliases
            if _normalize(lists, alias) != normalized_description
        )
        if entry.canonical.strip().lower() == keep or aliases == entry.aliases:
            cleaned.append(entry)
        else:
            cleaned.append(dataclasses.replace(entry, aliases=aliases))
    return tuple(cleaned)
