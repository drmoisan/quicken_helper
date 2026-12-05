"""Decision-cache tests for ``quicken_helper.categorization.pipeline`` (D9)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from categorization_storage_support import VERSION_ONE, VERSION_TWO, make_repository
from fakes import HOME, PURCHASE_DATE, TOYS, FakeCategorizerLlm, answer_all, candidate
from pipeline_support import (
    cached_decision,
    context_hash,
    make_context,
    pipeline_item,
    resolve,
)

from quicken_helper.categories.model import BIRTHDAY_CATEGORY
from quicken_helper.categorization.pipeline import DecisionSource
from quicken_helper.categorization.response_parser import FlagReason

BIRTHDAY_WINDOW = date(2025, 6, 10)
OTHER_YEAR = date(2026, 3, 4)


def test_cache_hit_with_matching_hash_makes_no_call() -> None:
    """An entry of the active version with an equal hash is reused, source ``cache``."""
    # Arrange
    repository, _ = make_repository()
    repository.put_cached(
        "Synthetic widget",
        "Example Retailer",
        VERSION_ONE,
        cached_decision(TOYS, context_hash(PURCHASE_DATE), confidence="0.5"),
    )
    llm = FakeCategorizerLlm()

    # Act
    (result,) = resolve([pipeline_item(candidate())], llm, make_context(), repository)

    # Assert
    assert llm.calls == []
    assert result.category == TOYS
    assert result.source == DecisionSource.CACHE
    assert result.confidence == Decimal("0.5")
    assert result.flag_reason == FlagReason.LOW_CONFIDENCE
    assert result.explanation == "Cached explanation"


def test_cached_attributes_feed_the_date_rules() -> None:
    """Cached attributes with a matching hash produce a date-rule category."""
    # Arrange
    repository, _ = make_repository()
    repository.put_cached(
        "Synthetic widget",
        "Example Retailer",
        VERSION_ONE,
        cached_decision(TOYS, context_hash(BIRTHDAY_WINDOW), targeted_child="child-1"),
    )
    llm = FakeCategorizerLlm()
    items = [pipeline_item(candidate(), purchase_date=BIRTHDAY_WINDOW)]

    # Act
    (result,) = resolve(items, llm, make_context(), repository)

    # Assert
    assert llm.calls == []
    assert result.category == BIRTHDAY_CATEGORY
    assert result.source == DecisionSource.DATE_RULE


def test_definition_version_change_requests_the_item_again() -> None:
    """An entry of an older definition version is a miss under the new version."""
    # Arrange
    repository, _ = make_repository()
    llm = FakeCategorizerLlm(answer_all(category=TOYS), answer_all(category=HOME))
    items = [pipeline_item(candidate())]

    # Act
    (first,) = resolve(items, llm, make_context(version=VERSION_ONE), repository)
    (second,) = resolve(items, llm, make_context(version=VERSION_TWO), repository)
    (third,) = resolve(items, llm, make_context(version=VERSION_TWO), repository)

    # Assert
    assert len(llm.calls) == 2
    assert (first.category, first.source) == (TOYS, DecisionSource.LLM)
    assert (second.category, second.source) == (HOME, DecisionSource.LLM)
    assert (third.category, third.source) == (HOME, DecisionSource.CACHE)


def test_hash_mismatch_requests_the_item_again_and_replaces_the_entry() -> None:
    """A changed children context is a miss; the new result replaces the entry."""
    # Arrange
    repository, _ = make_repository()
    repository.put_cached(
        "Synthetic widget",
        "Example Retailer",
        VERSION_ONE,
        cached_decision(TOYS, context_hash(PURCHASE_DATE)),
    )
    llm = FakeCategorizerLlm(answer_all(category=HOME))
    items = [pipeline_item(candidate(), purchase_date=OTHER_YEAR)]

    # Act
    (result,) = resolve(items, llm, make_context(), repository)
    entry = repository.get_cached("Synthetic widget", "Example Retailer", VERSION_ONE)

    # Assert
    assert context_hash(OTHER_YEAR) != context_hash(PURCHASE_DATE)
    assert len(llm.calls) == 1
    assert (result.category, result.source) == (HOME, DecisionSource.LLM)
    assert entry is not None
    assert entry.category == HOME
    assert entry.context_hash == context_hash(OTHER_YEAR)
