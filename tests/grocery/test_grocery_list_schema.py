"""Tests of list-file validation and serialization in ``grocery.list_schema``."""

from __future__ import annotations

import copy

import pytest

from quicken_helper.grocery.list_schema import (
    ListValidationError,
    lists_to_document,
    lists_to_text,
    parse_lists,
    parse_lists_text,
)
from quicken_helper.grocery.model import BaselineMapping, GroceryLists
from tests.grocery.grocery_lists_support import (
    default_lists as _default_lists,
    document as _document,
    entry_named as _entry,
)


def test_parse_round_trips_through_document_and_text() -> None:
    """Serializing and parsing a list returns an equal list."""
    # Arrange
    lists = _default_lists()

    # Act
    from_document = parse_lists(lists_to_document(lists))
    from_text = parse_lists_text(lists_to_text(lists))

    # Assert
    assert from_document == lists
    assert from_text == lists
    assert lists_to_text(lists).endswith("}\n")


def test_optional_arrays_default_to_empty() -> None:
    """A document without the three token arrays parses with empty arrays."""
    # Arrange
    document: dict[str, object] = {
        "schema_version": 1,
        "necessary": [],
        "discretionary": [],
    }

    # Act
    lists = parse_lists(document)

    # Assert
    assert lists == GroceryLists(necessary=(), discretionary=())


def _with(**replaced: object) -> dict[str, object]:
    """Return the valid document with top-level values replaced."""
    document = _document()
    document.update(replaced)
    return document


def _without(key: str) -> dict[str, object]:
    """Return the valid document without one top-level key."""
    document = _document()
    del document[key]
    return document


def _with_necessary_entry(entry: object) -> dict[str, object]:
    """Return the valid document whose necessary list is the one entry."""
    return _with(necessary=[entry])


_INVALID_DOCUMENTS: list[tuple[object, str]] = [
    (["a list"], "JSON object"),
    (_with(extra=1), "unknown key: extra"),
    (_with(schema_version=2), "schema_version"),
    (_with(schema_version=True), "schema_version"),
    (_without("schema_version"), "schema_version"),
    (_without("necessary"), "necessary must be an array"),
    (_with(discretionary={}), "discretionary must be an array"),
    (_with(modifiers="organic"), "modifiers must be an array"),
    (_with(deposit_patterns=[""]), "deposit_patterns must be an array"),
    (_with(premium_brands=[1]), "premium_brands must be an array"),
    (_with_necessary_entry("eggs"), r"necessary\[0\] must be an object"),
    (_with_necessary_entry({"canonical": "eggs", "note": "x"}), "unknown key: note"),
    (_with_necessary_entry({"aliases": []}), r"necessary\[0\]\.canonical"),
    (_with_necessary_entry({"canonical": " "}), r"necessary\[0\]\.canonical"),
    (
        _with_necessary_entry({"canonical": "eggs", "aliases": "egg"}),
        r"necessary\[0\]\.aliases must be an array",
    ),
    (
        _with_necessary_entry({"canonical": "eggs", "baseline": "708111"}),
        "baseline must be an object",
    ),
    (
        _with_necessary_entry({"canonical": "eggs", "baseline": {"price": "1"}}),
        "baseline has an unknown key: price",
    ),
    (
        _with_necessary_entry({"canonical": "eggs", "baseline": {"unit": ""}}),
        r"baseline\.unit must be a non-empty string",
    ),
    (
        _with_necessary_entry({"canonical": "eggs", "baseline": {"bls_item": "1"}}),
        "unit is required with bls_item",
    ),
    (
        _with(discretionary=[{"canonical": "candy", "baseline": {"unit": "lb"}}]),
        "unknown key: baseline",
    ),
    (_with(discretionary=[{"canonical": "Lettuce "}]), "unique"),
]


@pytest.mark.parametrize(("document", "message"), _INVALID_DOCUMENTS)
def test_invalid_schema_is_rejected(document: object, message: str) -> None:
    """Each schema defect raises a validation error that names the field."""
    # Act / Assert
    with pytest.raises(ListValidationError, match=message):
        parse_lists(document)


def test_invalid_json_text_is_rejected() -> None:
    """Text that is not JSON raises a validation error."""
    # Act / Assert
    with pytest.raises(ListValidationError, match="not valid JSON"):
        parse_lists_text("{not json")


def test_valid_document_parses() -> None:
    """The valid synthetic document parses into its entries."""
    # Act
    lists = parse_lists(copy.deepcopy(_document()))

    # Assert
    assert [entry.canonical for entry in lists.necessary] == ["lettuce", "eggs"]
    assert _entry(lists, "lettuce").aliases == ("leaf lettuce",)
    assert _entry(lists, "eggs").baseline == BaselineMapping(
        bls_item="708111", unit="dozen"
    )
