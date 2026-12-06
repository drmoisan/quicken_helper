"""Tests of normalization and deposit detection in ``grocery.normalize``."""

from __future__ import annotations

import pytest

from quicken_helper.grocery.normalize import is_deposit, normalize_description

_DEFAULT_DEPOSIT_PATTERNS = ("bottle deposit", "container deposit", "bottle dep", "crv")


def test_normalize_lowercases() -> None:
    """Mixed-case letters become lowercase; nothing else changes."""
    # Act
    result = normalize_description("Whole Wheat BREAD")

    # Assert
    assert result == "whole wheat bread"


def test_normalize_collapses_whitespace() -> None:
    """Whitespace runs become one space and the ends are trimmed."""
    # Act
    result = normalize_description("  pinto   beans\tdried  ")

    # Assert
    assert result == "pinto beans dried"


def test_normalize_removes_punctuation_outside_numbers() -> None:
    """Punctuation is removed except ``/`` and ``.`` between digits."""
    # Arrange
    text = "farmer's baby-cut, carrots. cut 1/2 thick 2.5"

    # Act
    result = normalize_description(text)

    # Assert
    assert result == "farmers baby cut carrots cut 1/2 thick 2.5"
    letters_in = [char for char in text if char.isalpha()]
    letters_out = [char for char in result if char.isalpha()]
    assert letters_out == letters_in
    # Every remaining "/" or "." sits between two digits.
    for index, char in enumerate(result):
        assert char not in ",'-"
        if char in "/.":
            assert result[index - 1].isdigit() and result[index + 1].isdigit()


@pytest.mark.parametrize("text", ["beans.", ".5 beans", "a/b", "beans /2"])
def test_normalize_drops_number_punctuation_without_digits_on_both_sides(
    text: str,
) -> None:
    """A ``/`` or ``.`` that is not between two digits is removed."""
    # Act
    result = normalize_description(text)

    # Assert
    assert "/" not in result
    assert "." not in result


def test_normalize_removes_size_tokens() -> None:
    """A size token is removed from the text."""
    # Act / Assert
    assert normalize_description("eggs 12 ct") == "eggs"
    assert normalize_description("water 6 x 16.9 fl oz bottles") == "water bottles"


def test_normalize_removes_modifier_token() -> None:
    """A modifier token is removed, giving the conventional text."""
    # Act
    result = normalize_description("organic eggs", modifiers=("organic",))

    # Assert
    assert result == "eggs"
    assert normalize_description("organic eggs") == "organic eggs"


def test_normalize_removes_configured_premium_brand_token() -> None:
    """A configured premium-brand token is removed; an unconfigured one stays."""
    # Act
    configured = normalize_description("acmegold bacon", premium_brands=("acmegold",))
    unconfigured = normalize_description("acmegold bacon")

    # Assert
    assert configured == "bacon"
    assert unconfigured == "acmegold bacon"


def test_normalize_removes_multi_word_brand_and_repeats() -> None:
    """A multi-word term is removed as a phrase, at every occurrence."""
    # Act
    result = normalize_description(
        "Acme Gold bacon acme gold thick acme",
        premium_brands=("Acme Gold", " "),
    )

    # Assert
    assert result == "bacon thick acme"


def test_normalize_organic_and_brand_item_maps_to_conventional_text() -> None:
    """An organic, premium-brand, sized description normalizes to the plain item."""
    # Act
    result = normalize_description(
        "AcmeGold Organic Whole-Wheat Bread 20 oz",
        modifiers=("organic",),
        premium_brands=("acmegold",),
    )

    # Assert
    assert result == "whole wheat bread"


@pytest.mark.parametrize("pattern", _DEFAULT_DEPOSIT_PATTERNS)
def test_detects_each_default_deposit_pattern(pattern: str) -> None:
    """Each default deposit pattern is detected inside a longer description."""
    # Act / Assert
    assert is_deposit(f"CA {pattern.upper()} 6 pk", _DEFAULT_DEPOSIT_PATTERNS)


@pytest.mark.parametrize(
    "description", ["candy bar", "bottle of water", "scrv item", "deposit slip"]
)
def test_non_deposit_descriptions_are_not_deposits(description: str) -> None:
    """A description without a whole-word deposit pattern is not a deposit."""
    # Act / Assert
    assert not is_deposit(description, _DEFAULT_DEPOSIT_PATTERNS)


def test_empty_deposit_pattern_matches_nothing() -> None:
    """A blank pattern is ignored."""
    # Act / Assert
    assert not is_deposit("bottle deposit", ("", "  "))
