"""Shared synthetic list fixtures for the grocery list tests."""

from __future__ import annotations

from importlib import resources

from quicken_helper.grocery.list_schema import parse_lists_text
from quicken_helper.grocery.model import GroceryLists, ListEntry


def default_text() -> str:
    """Read the shipped default list file as a package resource."""
    resource = resources.files("quicken_helper.grocery").joinpath(
        "data", "grocery-lists.default.json"
    )
    return resource.read_text(encoding="utf-8")


def default_lists() -> GroceryLists:
    """Return the parsed default lists."""
    return parse_lists_text(default_text())


def document() -> dict[str, object]:
    """Return a small valid synthetic list document."""
    return {
        "schema_version": 1,
        "necessary": [
            {"canonical": "lettuce", "aliases": ["leaf lettuce"]},
            {
                "canonical": "eggs",
                "aliases": [],
                "baseline": {"bls_item": "708111", "unit": "dozen"},
            },
        ],
        "discretionary": [{"canonical": "candy", "aliases": ["candy bar"]}],
        "modifiers": ["organic"],
        "premium_brands": [],
        "deposit_patterns": ["bottle deposit"],
    }


def entry_named(lists: GroceryLists, canonical: str) -> ListEntry:
    """Return the entry of either list with the given canonical name."""
    # Search both lists for the one entry with the name.
    for entry in (*lists.necessary, *lists.discretionary):
        if entry.canonical == canonical:
            return entry
    raise AssertionError(f"no entry named {canonical}")
