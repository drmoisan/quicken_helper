"""Tests for ``quicken_helper.categorization.normalize``."""

from __future__ import annotations

import pytest
from hypothesis import given, strategies as st

from quicken_helper.categorization.normalize import normalize_key


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ＡＢＣ widget", "abc widget"),
        ("ﬁne print", "fine print"),
        ("Synthetic WIDGET", "synthetic widget"),
        ("Straße", "strasse"),
        ("synthetic   widget\t\n set", "synthetic widget set"),
        ("synthetic widget", "synthetic widget"),
        ("  synthetic widget  ", "synthetic widget"),
        ("   ", ""),
        ("", ""),
    ],
)
def test_normalize_key_applies_nfkc_casefold_collapse_and_strip(
    text: str, expected: str
) -> None:
    """Each synthetic text maps to its NFKC, case-folded, collapsed, stripped key."""
    # Arrange / Act
    key = normalize_key(text)

    # Assert
    assert key == expected


def test_normalize_key_equates_texts_that_differ_in_case_and_spacing() -> None:
    """Two spellings of one description give the same key."""
    # Arrange
    first = "Example  Retailer"
    second = " example retailer "

    # Act / Assert
    assert normalize_key(first) == normalize_key(second)


@given(st.text())
def test_normalize_key_is_idempotent(text: str) -> None:
    """Normalizing a normalized key changes nothing."""
    # Arrange
    once = normalize_key(text)

    # Act
    twice = normalize_key(once)

    # Assert
    assert twice == once
