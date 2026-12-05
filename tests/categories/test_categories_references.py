"""Unit tests for quicken_helper.categories.references (D-V3)."""

from __future__ import annotations

import pytest

from quicken_helper.categories.references import (
    FRAGMENT_LIMIT,
    display_prefixes,
    find_unresolved,
    resolution_targets,
)

NAMES = (
    "Medical & Fitness: Fitness",
    "Entertainment: Media Purchases (One-Off)",
    "Shopping: Electronics: Devices & Accessories",
    "Home: Home Services (Recurring)",
    "Food: Restaurants",
    "Other Unclassified",
    "Tax: Other",
)


def test_display_prefixes_are_first_segments_of_multi_segment_names() -> None:
    """Only names with a separator contribute their first segment."""
    # Arrange / Act
    prefixes = display_prefixes(NAMES)

    # Assert
    assert prefixes == frozenset(
        {"Medical & Fitness", "Entertainment", "Shopping", "Home", "Food", "Tax"}
    )


def test_resolution_targets_include_ancestors_and_stripped_names() -> None:
    """Targets hold names, two-segment ancestors, and qualifier-stripped names."""
    # Arrange / Act
    targets = resolution_targets(NAMES)

    # Assert
    assert set(NAMES) <= targets
    assert "Shopping: Electronics" in targets
    assert "Shopping" not in targets
    assert "Home: Home Services" in targets
    assert "Entertainment: Media Purchases" in targets
    assert len(targets) == len(NAMES) + 3


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("See Food: Restaurants.", (), id="exact-name"),
        pytest.param(
            "Use Medical & Fitness: Fitness per policy", (), id="longest-then-prose"
        ),
        pytest.param(
            "(Entertainment: Media Purchases (One-Off))", (), id="nested-parentheses"
        ),
        pytest.param("Covered by Shopping: Electronics.", (), id="ancestor"),
        pytest.param("See Home: Home Services for upkeep", (), id="qualifier-stripped"),
        pytest.param("Other: anything goes here", (), id="other-not-a-reference"),
        pytest.param("xFood: Nothing here", (), id="after-letter-not-a-reference"),
        pytest.param("See Food: Snacks, etc", ("Food: Snacks",), id="unresolved"),
        pytest.param(
            "Food: Restaurantsx today", ("Food: Restaurantsx today",), id="no-boundary"
        ),
        pytest.param(
            "Food: A; then Tax: Other; then Tax: None.",
            ("Food: A", "Tax: None"),
            id="multiple-in-order",
        ),
        pytest.param("Food: Restaurants and Food: Restaurants", (), id="repeated"),
    ],
)
def test_reference_resolution_matrix(text: str, expected: tuple[str, ...]) -> None:
    """Each anchored reference resolves or yields its fragment."""
    # Arrange / Act
    unresolved = find_unresolved(text, NAMES)

    # Assert
    assert unresolved == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("Food: Bad) more", "Food: Bad", id="parenthesis"),
        pytest.param("Food: Bad. more", "Food: Bad", id="period"),
        pytest.param("Food: Bad; more", "Food: Bad", id="semicolon"),
        pytest.param("Food: Bad, more", "Food: Bad", id="comma"),
        pytest.param("Food: Bad, more. end", "Food: Bad", id="earliest-delimiter"),
        pytest.param("Food: " + "a" * 74, "Food: " + "a" * 74, id="80-characters"),
        pytest.param("Food: " + "a" * 75, "Food: " + "a" * 74, id="81-characters"),
    ],
)
def test_unresolved_fragment_truncation(text: str, expected: str) -> None:
    """Fragments stop at the first delimiter and at 80 characters."""
    # Arrange / Act
    unresolved = find_unresolved(text, NAMES)

    # Assert
    assert unresolved == (expected,)
    assert len(unresolved[0]) <= FRAGMENT_LIMIT
