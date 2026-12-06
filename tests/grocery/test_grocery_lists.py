"""Tests of list matching, corrections, and the version in ``grocery.lists``."""

from __future__ import annotations

import json

import pytest

from quicken_helper.grocery.lists import (
    CorrectionError,
    apply_correction,
    baseline_name,
    list_version,
    map_generic_name,
    match_description,
    parse_lists,
    parse_lists_text,
)
from quicken_helper.grocery.model import (
    BaselineMapping,
    GroceryClass,
    GroceryLists,
    ListEntry,
)
from quicken_helper.grocery.normalize import normalize_description
from tests.grocery.grocery_lists_support import (
    default_lists as _default_lists,
    document as _document,
    entry_named as _entry,
)

_NECESSARY_NAMES = [
    "bacon",
    "eggs",
    "lettuce",
    "bell peppers",
    "romaine hearts",
    "baby-cut carrots",
    "cucumber",
    "black bean soup",
    "pinto beans",
    "grape tomatoes",
    "whole wheat bread",
    "chicken nuggets",
    "hot dog buns",
    "hamburger buns",
    "beef burger patties",
]
_DISCRETIONARY_NAMES = [
    "soda and soft drinks",
    "candy",
    "chips",
    "desserts",
    "sweetened breakfast cereals",
    "non-essential frozen snacks",
    "boxed muffin mix",
    "sweetened rice cereal",
]


def test_default_list_file_content() -> None:
    """The shipped list holds exactly the PD-LIST entries and PD-BLS-MAP."""
    # Act
    lists = _default_lists()

    # Assert
    assert [entry.canonical for entry in lists.necessary] == _NECESSARY_NAMES
    assert [entry.canonical for entry in lists.discretionary] == _DISCRETIONARY_NAMES
    assert lists.modifiers == ("organic",)
    assert lists.premium_brands == ()
    assert lists.deposit_patterns == (
        "bottle deposit",
        "container deposit",
        "bottle dep",
        "crv",
    )
    # Only the four verified items carry a baseline mapping.
    mapped = {
        entry.canonical: entry.baseline
        for entry in lists.necessary
        if entry.baseline is not None
    }
    assert mapped == {
        "eggs": BaselineMapping(bls_item="708111", unit="dozen"),
        "chicken nuggets": BaselineMapping(
            equivalent="chicken breast, boneless", bls_item="FF1101", unit="lb"
        ),
        "beef burger patties": BaselineMapping(
            equivalent="ground beef 80/20", bls_item="703112", unit="lb"
        ),
        "grape tomatoes": BaselineMapping(
            equivalent="tomatoes, field grown", bls_item="712311", unit="lb"
        ),
    }


def test_chicken_nuggets_resolve_to_chicken_breast_equivalent() -> None:
    """Chicken nuggets look up their baseline as chicken breast, boneless."""
    # Arrange
    lists = _default_lists()

    # Act
    match = match_description(lists, "chicken nuggets")

    # Assert
    assert match is not None
    assert match.classification is GroceryClass.NECESSARY
    assert baseline_name(match.entry) == "chicken breast, boneless"
    assert baseline_name(_entry(lists, "lettuce")) == "lettuce"
    assert baseline_name(_entry(lists, "eggs")) == "eggs"


def test_longest_alias_wins() -> None:
    """Of two matching aliases on different entries, the longer one wins."""
    # Arrange
    lists = GroceryLists(
        necessary=(ListEntry(canonical="whole grain loaf", aliases=("bread",)),),
        discretionary=(
            ListEntry(canonical="specialty loaf", aliases=("whole wheat bread",)),
        ),
    )

    # Act
    match = match_description(lists, "whole wheat bread loaf")
    short = match_description(lists, "bread loaf")

    # Assert
    assert match is not None
    assert match.entry.canonical == "specialty loaf"
    assert match.classification is GroceryClass.DISCRETIONARY
    assert short is not None
    assert short.entry.canonical == "whole grain loaf"


def test_match_requires_whole_words_and_normalizes_names() -> None:
    """An alias matches only as whole words; names are normalized first."""
    # Arrange
    lists = _default_lists()

    # Act / Assert
    assert match_description(lists, "eggplant") is None
    assert match_description(lists, "pinto bean dip") is None
    carrots = match_description(lists, "baby cut carrots bag")
    assert carrots is not None
    assert carrots.entry.canonical == "baby-cut carrots"


def test_organic_description_matches_conventional_entry() -> None:
    """An organic description normalizes to and matches the plain entry."""
    # Arrange
    lists = _default_lists()
    normalized = normalize_description(
        "Organic Romaine Hearts 3 ct", modifiers=lists.modifiers
    )

    # Act
    match = match_description(lists, normalized)

    # Assert
    assert match is not None
    assert match.entry.canonical == "romaine hearts"
    assert match.classification is GroceryClass.NECESSARY


def test_generic_name_mapping_is_deterministic() -> None:
    """A generic name maps to the same entry each time, longest alias first."""
    # Arrange
    lists = GroceryLists(
        necessary=(ListEntry(canonical="loaf", aliases=("bread",)),),
        discretionary=(ListEntry(canonical="treat", aliases=("sweet bread",)),),
        modifiers=("organic",),
    )

    # Act
    first = map_generic_name(lists, "Organic Sweet Bread")
    second = map_generic_name(lists, "Organic Sweet Bread")
    unknown = map_generic_name(lists, "motor oil")

    # Assert
    assert first is not None
    assert first == second
    assert first.entry.canonical == "treat"
    assert unknown is None


def test_correction_with_canonical_adds_alias_to_named_entry() -> None:
    """A correction naming an existing entry adds the text as its alias."""
    # Arrange
    lists = parse_lists(_document())

    # Act
    corrected = apply_correction(
        lists, "green leaf head", GroceryClass.NECESSARY, "lettuce"
    )

    # Assert
    assert _entry(corrected, "lettuce").aliases == ("leaf lettuce", "green leaf head")
    assert len(corrected.necessary) == len(lists.necessary)
    assert len(corrected.discretionary) == len(lists.discretionary)
    match = match_description(corrected, "green leaf head")
    assert match is not None
    assert match.entry.canonical == "lettuce"


def test_correction_without_canonical_creates_entry_in_chosen_list() -> None:
    """A correction with no canonical name adds one entry to the chosen list."""
    # Arrange
    lists = parse_lists(_document())

    # Act
    corrected = apply_correction(
        lists, "sparkling fruit punch", GroceryClass.DISCRETIONARY, None
    )

    # Assert
    assert corrected.necessary == lists.necessary
    assert corrected.discretionary[: len(lists.discretionary)] == lists.discretionary
    assert corrected.discretionary[-1] == ListEntry(canonical="sparkling fruit punch")
    assert len(corrected.discretionary) == len(lists.discretionary) + 1


def test_correction_changes_list_version() -> None:
    """A correction changes the version; equal lists share a version."""
    # Arrange
    lists = parse_lists(_document())

    # Act
    corrected = apply_correction(lists, "green leaf head", GroceryClass.NECESSARY, None)

    # Assert
    assert list_version(lists) == list_version(parse_lists(_document()))
    assert list_version(corrected) != list_version(lists)
    assert len(list_version(lists)) == 64
    assert list_version(lists) == list_version(
        parse_lists_text(json.dumps(_document()))
    )


def test_repeated_correction_changes_nothing() -> None:
    """Applying the same correction twice leaves the lists equal."""
    # Arrange
    lists = parse_lists(_document())
    once = apply_correction(lists, "green leaf head", GroceryClass.NECESSARY, "lettuce")
    unnamed = apply_correction(lists, "fruit punch", GroceryClass.DISCRETIONARY, None)

    # Act
    twice = apply_correction(once, "green leaf head", GroceryClass.NECESSARY, "lettuce")
    unnamed_twice = apply_correction(
        unnamed, "fruit punch", GroceryClass.DISCRETIONARY, None
    )
    own_name = apply_correction(lists, "lettuce", GroceryClass.NECESSARY, "Lettuce")

    # Assert
    assert twice == once
    assert unnamed_twice == unnamed
    assert own_name == lists


def test_correction_with_new_canonical_creates_named_entry_with_alias() -> None:
    """A canonical name in neither list creates that entry with the alias."""
    # Arrange
    lists = parse_lists(_document())

    # Act
    corrected = apply_correction(
        lists, "barista oat drink", GroceryClass.NECESSARY, "oat milk"
    )

    # Assert
    assert corrected.necessary[-1] == ListEntry(
        canonical="oat milk", aliases=("barista oat drink",)
    )


def test_correction_moves_alias_from_other_entry() -> None:
    """Correcting an existing alias removes it from the entry that held it."""
    # Arrange
    lists = parse_lists(_document())

    # Act
    corrected = apply_correction(lists, "candy bar", GroceryClass.NECESSARY, "lettuce")

    # Assert
    assert _entry(corrected, "candy").aliases == ()
    assert "candy bar" in _entry(corrected, "lettuce").aliases
    match = match_description(corrected, "candy bar")
    assert match is not None
    assert match.classification is GroceryClass.NECESSARY


@pytest.mark.parametrize(
    ("description", "classification", "canonical", "message"),
    [
        ("", GroceryClass.NECESSARY, None, "empty"),
        ("green leaf", GroceryClass.DISCRETIONARY, "lettuce", "other list"),
        ("candy", GroceryClass.NECESSARY, None, "other list"),
    ],
)
def test_correction_errors(
    description: str,
    classification: GroceryClass,
    canonical: str | None,
    message: str,
) -> None:
    """A correction that cannot be applied raises ``CorrectionError``."""
    # Arrange
    lists = parse_lists(_document())

    # Act / Assert
    with pytest.raises(CorrectionError, match=message):
        apply_correction(lists, description, classification, canonical)
