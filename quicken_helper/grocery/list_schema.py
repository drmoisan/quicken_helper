"""List-file schema: validation and serialization (schema version 1).

The list file holds the necessary and the discretionary entries with their
aliases and baseline mappings, the modifier and premium-brand tokens, and the
deposit patterns. This module is pure: it turns decoded JSON into
``GroceryLists`` and back. Matching, corrections, and the list version are in
``lists.py``; reading and writing the file is the task of ``lists_store.py``.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Mapping
from typing import cast

from quicken_helper.grocery.model import BaselineMapping, GroceryLists, ListEntry

__all__ = [
    "SCHEMA_VERSION",
    "ListValidationError",
    "lists_to_document",
    "lists_to_text",
    "parse_lists",
    "parse_lists_text",
]

SCHEMA_VERSION = 1

_TOP_LEVEL_KEYS = frozenset(
    {
        "schema_version",
        "necessary",
        "discretionary",
        "modifiers",
        "premium_brands",
        "deposit_patterns",
    }
)
_BASELINE_KEYS = ("equivalent", "bls_item", "unit")


class ListValidationError(ValueError):
    """Raised when a list document does not satisfy schema version 1.

    The message names the failing field by its position, never by an item
    description, so it can be reported and logged.
    """


def parse_lists_text(text: str) -> GroceryLists:
    """Parse and validate the JSON text of a list file.

    Args:
        text: The file content.

    Returns:
        GroceryLists: The validated lists.

    Raises:
        ListValidationError: When the text is not JSON or fails validation.
    """
    try:
        document: object = json.loads(text)
    except json.JSONDecodeError as error:
        raise ListValidationError("list file is not valid JSON") from error
    return parse_lists(document)


def parse_lists(document: object) -> GroceryLists:
    """Validate a decoded list document against schema version 1.

    Args:
        document: The decoded JSON value.

    Returns:
        GroceryLists: The validated lists.

    Raises:
        ListValidationError: For a non-object document, an unknown key, a
            schema version other than 1, a missing list, a malformed entry,
            or a canonical name used twice.
    """
    if not isinstance(document, dict):
        raise ListValidationError("list file must be a JSON object")
    fields = cast("dict[str, object]", document)
    unknown = sorted(set(fields) - _TOP_LEVEL_KEYS)
    if unknown:
        raise ListValidationError(f"unknown key: {unknown[0]}")
    version = fields.get("schema_version")
    if isinstance(version, bool) or version != SCHEMA_VERSION:
        raise ListValidationError("schema_version must be 1")
    necessary = _parse_entries(fields, "necessary", allow_baseline=True)
    discretionary = _parse_entries(fields, "discretionary", allow_baseline=False)
    # A canonical name identifies one entry across both lists.
    seen: set[str] = set()
    for entry in (*necessary, *discretionary):
        key = entry.canonical.strip().lower()
        if key in seen:
            raise ListValidationError("canonical names must be unique")
        seen.add(key)
    return GroceryLists(
        necessary=necessary,
        discretionary=discretionary,
        modifiers=_parse_strings(fields, "modifiers"),
        premium_brands=_parse_strings(fields, "premium_brands"),
        deposit_patterns=_parse_strings(fields, "deposit_patterns"),
    )


def _parse_strings(fields: Mapping[str, object], key: str) -> tuple[str, ...]:
    """Read an optional array of non-empty strings.

    Args:
        fields: The enclosing object.
        key: Name of the array field; an absent field is an empty array.

    Returns:
        tuple[str, ...]: The strings in file order.

    Raises:
        ListValidationError: When the field is not an array of non-empty strings.
    """
    value = fields.get(key, [])
    if not isinstance(value, list):
        raise ListValidationError(f"{key} must be an array of strings")
    items = cast("list[object]", value)
    strings: list[str] = []
    # Accept each element only when it is a non-blank string.
    for item in items:
        if not isinstance(item, str) or not item.strip():
            raise ListValidationError(f"{key} must be an array of strings")
        strings.append(item)
    return tuple(strings)


def _parse_entries(
    fields: Mapping[str, object], key: str, *, allow_baseline: bool
) -> tuple[ListEntry, ...]:
    """Read the required entry array of one list.

    Args:
        fields: The top-level object.
        key: ``necessary`` or ``discretionary``.
        allow_baseline: Whether an entry may carry a ``baseline`` object.

    Returns:
        tuple[ListEntry, ...]: The entries in file order.

    Raises:
        ListValidationError: When the list is missing or an entry is malformed.
    """
    value = fields.get(key)
    if not isinstance(value, list):
        raise ListValidationError(f"{key} must be an array of entries")
    items = cast("list[object]", value)
    entries: list[ListEntry] = []
    # Validate each entry with its position as the reported location.
    for index, item in enumerate(items):
        entries.append(
            _parse_entry(item, f"{key}[{index}]", allow_baseline=allow_baseline)
        )
    return tuple(entries)


def _parse_entry(item: object, where: str, *, allow_baseline: bool) -> ListEntry:
    """Validate one list entry.

    Args:
        item: The decoded entry.
        where: Location text for error messages, for example ``necessary[2]``.
        allow_baseline: Whether the entry may carry a ``baseline`` object.

    Returns:
        ListEntry: The validated entry.

    Raises:
        ListValidationError: When the entry is malformed.
    """
    if not isinstance(item, dict):
        raise ListValidationError(f"{where} must be an object")
    fields = cast("dict[str, object]", item)
    allowed = {"canonical", "aliases"}
    if allow_baseline:
        allowed.add("baseline")
    unknown = sorted(set(fields) - allowed)
    if unknown:
        raise ListValidationError(f"{where} has an unknown key: {unknown[0]}")
    canonical = fields.get("canonical")
    if not isinstance(canonical, str) or not canonical.strip():
        raise ListValidationError(f"{where}.canonical must be a non-empty string")
    try:
        aliases = _parse_strings(fields, "aliases")
    except ListValidationError as error:
        raise ListValidationError(f"{where}.{error}") from error
    return ListEntry(
        canonical=canonical,
        aliases=aliases,
        baseline=_parse_baseline(fields.get("baseline"), where),
    )


def _parse_baseline(value: object, where: str) -> BaselineMapping | None:
    """Validate the optional ``baseline`` object of a necessary entry.

    Args:
        value: The decoded value, or ``None`` when the entry has none.
        where: Location text of the enclosing entry.

    Returns:
        BaselineMapping | None: The mapping, or ``None`` when absent.

    Raises:
        ListValidationError: For a non-object, an unknown key, a field that
            is not a non-empty string, or a BLS item without a unit.
    """
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ListValidationError(f"{where}.baseline must be an object")
    fields = cast("dict[str, object]", value)
    unknown = sorted(set(fields) - set(_BASELINE_KEYS))
    if unknown:
        raise ListValidationError(f"{where}.baseline has an unknown key: {unknown[0]}")
    parsed: dict[str, str] = {}
    # Each present baseline field must be a non-blank string.
    for key in _BASELINE_KEYS:
        field = fields.get(key)
        if field is None:
            continue
        if not isinstance(field, str) or not field.strip():
            raise ListValidationError(
                f"{where}.baseline.{key} must be a non-empty string"
            )
        parsed[key] = field
    # A BLS price is per unit, so a mapped item must state that unit.
    if "bls_item" in parsed and "unit" not in parsed:
        raise ListValidationError(f"{where}.baseline.unit is required with bls_item")
    return BaselineMapping(
        equivalent=parsed.get("equivalent"),
        bls_item=parsed.get("bls_item"),
        unit=parsed.get("unit"),
    )


def lists_to_document(lists: GroceryLists) -> dict[str, object]:
    """Return the JSON document of ``lists`` (the inverse of ``parse_lists``).

    Args:
        lists: The lists to serialize.

    Returns:
        dict[str, object]: A schema version 1 document with all six keys.
    """
    return {
        "schema_version": SCHEMA_VERSION,
        "necessary": [_entry_to_document(entry) for entry in lists.necessary],
        "discretionary": [_entry_to_document(entry) for entry in lists.discretionary],
        "modifiers": list(lists.modifiers),
        "premium_brands": list(lists.premium_brands),
        "deposit_patterns": list(lists.deposit_patterns),
    }


def _entry_to_document(entry: ListEntry) -> dict[str, object]:
    """Return the JSON object of one entry.

    Args:
        entry: The entry to serialize.

    Returns:
        dict[str, object]: ``canonical``, ``aliases``, and ``baseline`` when
        the entry has one; absent baseline fields are omitted.
    """
    document: dict[str, object] = {
        "canonical": entry.canonical,
        "aliases": list(entry.aliases),
    }
    if entry.baseline is not None:
        # Emit only the baseline fields that are set, as the schema has them.
        document["baseline"] = {
            key: value
            for key, value in dataclasses.asdict(entry.baseline).items()
            if value is not None
        }
    return document


def lists_to_text(lists: GroceryLists) -> str:
    """Return the file text of ``lists``: indented JSON with a final newline.

    Args:
        lists: The lists to serialize.

    Returns:
        str: The text to write as the working list file.
    """
    return json.dumps(lists_to_document(lists), indent=2) + "\n"
