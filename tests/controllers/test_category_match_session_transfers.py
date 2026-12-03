"""Transfer-name tests for ``CategoryMatchSession`` auto-match and manual match.

QIF transfer names such as ``[Savings]`` must not be offered to the fuzzy
matcher, but stay listed and manually matchable. All data is in memory.
"""

from __future__ import annotations

import pytest

from quicken_helper.controllers.category_match_session import CategoryMatchSession


def test_auto_match_does_not_pair_transfer_name() -> None:
    """``Savings`` is not auto-paired with the transfer name ``[Savings]``."""
    # Arrange
    session = CategoryMatchSession(["[Savings]"], ["Savings"])

    # Act
    session.auto_match()

    # Assert
    assert session.mapping == {}


def test_auto_match_skips_transfer_at_zero_threshold() -> None:
    """Even a zero threshold does not pair a transfer name."""
    # Arrange
    session = CategoryMatchSession(["[Savings]"], ["Savings"])

    # Act
    session.auto_match(threshold=0.0)

    # Assert
    assert session.mapping == {}


def test_auto_match_pairs_non_transfer_names() -> None:
    """Ordinary names still pair while the transfer name is left out."""
    # Arrange
    session = CategoryMatchSession(["Food", "[Savings]"], ["Food", "Savings"])

    # Act
    session.auto_match()

    # Assert
    assert session.mapping == {"Food": "Food"}


@pytest.mark.parametrize("name", ["Food:[x]", "[]"])
def test_auto_match_keeps_non_transfer_bracket_forms(name: str) -> None:
    """Bracket forms that are not transfers remain auto-match candidates."""
    # Arrange
    session = CategoryMatchSession([name], [name])

    # Act
    session.auto_match()

    # Assert
    assert session.mapping == {name: name}


def test_manual_match_to_transfer_name_succeeds() -> None:
    """A user may still map an Excel category to a transfer name explicitly."""
    # Arrange
    session = CategoryMatchSession(["[Savings]"], ["Savings"])

    # Act
    result = session.manual_match("Savings", "[Savings]")

    # Assert
    assert result == (True, "Matched.")
    assert session.mapping == {"Savings": "[Savings]"}


def test_transfer_name_stays_listed() -> None:
    """After auto-match the transfer name is still listed and unmatched."""
    # Arrange
    session = CategoryMatchSession(["Food", "[Savings]"], ["Food", "Savings"])

    # Act
    session.auto_match()

    # Assert
    assert "[Savings]" in session.qif_cats
    assert "[Savings]" in session.unmatched()[0]
