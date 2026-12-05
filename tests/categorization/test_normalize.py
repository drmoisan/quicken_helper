"""Tests for ``quicken_helper.categorization.normalize``."""

from __future__ import annotations

from decimal import Decimal

import pytest
from categorization_storage_support import VERSION_ONE, make_repository
from hypothesis import given, strategies as st
from sqlalchemy import MetaData, select

from quicken_helper.categorization.migrations import TABLE_NAMES, build_tables_v1
from quicken_helper.categorization.normalize import normalize_key
from quicken_helper.categorization.repository import CachedDecision


def test_learned_rule_key_and_cache_key_equal_normalize_key() -> None:
    """The stored rule keys and the stored cache keys are the ``normalize_key`` output."""
    # Arrange
    description = "  Synthetic   WIDGET\tSet "
    merchant = "Example   STORE"
    repository, database = make_repository()
    cache = build_tables_v1(MetaData())[TABLE_NAMES[0]]
    decision = CachedDecision(
        category="Children: Toys",
        confidence=Decimal("0.9"),
        targeted_child=None,
        event_hosting_candidate=False,
        explanation="synthetic explanation",
        context_hash="hash-a",
        model_id="synthetic-model",
    )

    # Act
    repository.put_cached(description, merchant, VERSION_ONE, decision)
    repository.record_correction("item-1", description, merchant, "Children: Toys")
    rule = repository.list_rules()[0]
    with database.transaction() as connection:
        row = connection.execute(select(cache)).mappings().one()

    # Assert
    expected = (normalize_key(description), normalize_key(merchant))
    assert expected == ("synthetic widget set", "example store")
    assert (rule.description_key, rule.merchant_key) == expected
    assert (row["description_key"], row["merchant_key"]) == expected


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
