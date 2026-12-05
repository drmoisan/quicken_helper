"""Tests for ``quicken_helper.categorization.response_parser`` (D2)."""

from __future__ import annotations

import json
from decimal import Decimal

import pytest
from fakes import HOME, TOYS, entry, llm_response

from quicken_helper.categorization.response_parser import (
    FlagReason,
    ParsedItem,
    parse_response,
)

NAMES = (HOME, TOYS)
LABELS = ("child-1", "child-2")


def parse(response_entries: list[dict[str, object]]) -> dict[str, ParsedItem]:
    """Parse a response holding ``response_entries`` for the items i1 and i2."""
    return parse_response(
        llm_response(*response_entries),
        item_ids=("i1", "i2"),
        child_labels=LABELS,
        category_names=NAMES,
    )


def invalid(item_id: str) -> ParsedItem:
    """Return the expected result of an item flagged ``invalid_response``."""
    return ParsedItem(item_id, flag_reason=FlagReason.INVALID_RESPONSE)


def test_valid_multi_item_response_is_parsed_in_request_order() -> None:
    """Every member of a valid entry reaches its result unchanged."""
    # Arrange
    entries = [
        entry("i2", category=HOME, confidence=1, explanation="Second"),
        entry(
            "i1",
            confidence=0.25,
            targeted_child="child-2",
            event_hosting_candidate=True,
            explanation="First",
        ),
    ]

    # Act
    results = parse(entries)

    # Assert
    assert list(results) == ["i1", "i2"]
    assert results["i1"] == ParsedItem(
        "i1",
        category=TOYS,
        confidence=Decimal("0.25"),
        targeted_child="child-2",
        event_hosting_candidate=True,
        explanation="First",
    )
    assert results["i2"] == ParsedItem(
        "i2", category=HOME, confidence=Decimal(1), explanation="Second"
    )
    assert results["i1"].valid
    assert results["i2"].valid


def test_category_is_mapped_case_insensitively_to_the_canonical_name() -> None:
    """A category in another letter case maps to the canonical active name."""
    # Arrange
    entries = [entry("i1", category="kids: TOYS"), entry("i2", category=HOME.upper())]

    # Act
    results = parse(entries)

    # Assert
    assert results["i1"].category == TOYS
    assert results["i2"].category == HOME


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"category": "Other"}, id="unknown-category"),
        pytest.param({"category": 5}, id="category-not-text"),
        pytest.param({"confidence": 1.01}, id="confidence-above-one"),
        pytest.param({"confidence": -0.01}, id="confidence-below-zero"),
        pytest.param({"confidence": "0.9"}, id="confidence-text"),
        pytest.param({"confidence": True}, id="confidence-boolean"),
        pytest.param({"targeted_child": 3}, id="child-not-text"),
        pytest.param({"event_hosting_candidate": "no"}, id="hosting-not-boolean"),
        pytest.param({"explanation": None}, id="explanation-not-text"),
    ],
)
def test_invalid_member_flags_only_the_affected_item(
    changes: dict[str, object],
) -> None:
    """An invalid member flags its item with category ``None``; others stay valid."""
    # Arrange
    entries = [{**entry("i1"), **changes}, entry("i2")]

    # Act
    results = parse(entries)

    # Assert
    assert results["i1"] == invalid("i1")
    assert results["i1"].category is None
    assert not results["i1"].valid
    assert results["i2"].category == TOYS


def test_unknown_and_missing_item_ids_flag_the_item_without_a_result() -> None:
    """An entry with an unknown ID is ignored and the unanswered item is flagged."""
    # Arrange: i9 is not in the request, one entry has no ID, one is no object.
    entries: list[object] = [
        entry("i1"),
        entry("i9"),
        {"category": TOYS, "confidence": 0.9},
        7,
    ]

    # Act
    results = parse_response(
        llm_response(text=json.dumps({"items": entries})),
        item_ids=("i1", "i2"),
        child_labels=LABELS,
        category_names=NAMES,
    )

    # Assert
    assert set(results) == {"i1", "i2"}
    assert results["i1"].category == TOYS
    assert results["i2"] == invalid("i2")


def test_duplicate_results_for_one_item_flag_that_item() -> None:
    """Two results for the same item make the item ambiguous."""
    # Arrange
    entries = [entry("i1"), entry("i1", category=HOME), entry("i2")]

    # Act
    results = parse(entries)

    # Assert
    assert results["i1"] == invalid("i1")
    assert results["i2"].valid


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("not json", id="not-json"),
        pytest.param('{"items": [{"item_id": "i1"', id="truncated"),
        pytest.param("[]", id="array-document"),
        pytest.param('{"items": {}}', id="items-not-array"),
        pytest.param('{"results": []}', id="no-items-member"),
        pytest.param(
            '{"items": [{"item_id": "i1", "category": "Kids: Toys", '
            '"confidence": NaN, "targeted_child": "none", '
            '"event_hosting_candidate": false, "explanation": ""}]}',
            id="non-finite-confidence",
        ),
    ],
)
def test_unparseable_document_flags_every_item(text: str) -> None:
    """A response that is not the expected JSON document flags every item."""
    # Arrange / Act
    results = parse_response(
        llm_response(text=text),
        item_ids=("i1", "i2"),
        child_labels=LABELS,
        category_names=NAMES,
    )

    # Assert
    assert results == {"i1": invalid("i1"), "i2": invalid("i2")}


def test_refusal_flags_every_item_as_refusal() -> None:
    """Stop reason ``refusal`` flags every item ``refusal`` with no category."""
    # Arrange: the text would be valid, but a refusal is never used.
    response = llm_response(entry("i1"), entry("i2"), stop_reason="refusal")

    # Act
    results = parse_response(
        response, item_ids=("i1", "i2"), child_labels=LABELS, category_names=NAMES
    )

    # Assert
    refusal = FlagReason.REFUSAL
    assert results == {
        "i1": ParsedItem("i1", flag_reason=refusal),
        "i2": ParsedItem("i2", flag_reason=refusal),
    }
    assert all(result.category is None for result in results.values())


def test_targeted_child_outside_request_labels_flags_invalid_response() -> None:
    """A label that is not in the request flags the item with category ``None``."""
    # Arrange
    entries = [entry("i1", targeted_child="child-9"), entry("i2")]

    # Act
    results = parse(entries)

    # Assert
    assert results["i1"].flag_reason is FlagReason.INVALID_RESPONSE
    assert results["i1"].category is None


def test_targeted_child_none_and_request_label_are_accepted() -> None:
    """``none`` maps to no child and a request label is kept."""
    # Arrange
    entries = [
        entry("i1", targeted_child="none"),
        entry("i2", targeted_child="child-1"),
    ]

    # Act
    results = parse(entries)

    # Assert
    assert results["i1"].valid
    assert results["i1"].targeted_child is None
    assert results["i2"].valid
    assert results["i2"].targeted_child == "child-1"


def test_confidence_boundaries_zero_and_one_are_valid() -> None:
    """The bounds 0 and 1 of the confidence range are accepted."""
    # Arrange
    entries = [entry("i1", confidence=0), entry("i2", confidence=1.0)]

    # Act
    results = parse(entries)

    # Assert
    assert results["i1"].confidence == Decimal(0)
    assert results["i2"].confidence == Decimal(1)
