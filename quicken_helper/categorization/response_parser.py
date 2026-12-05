"""Local validation of a model response (D2).

``parse_response`` returns one ``ParsedItem`` per item of the request. A valid
result has a canonical category name of the active definition; every other
case is flagged and has category ``None``, never a default category:

- stop reason ``refusal``: every item is flagged ``refusal``;
- unparseable JSON or a document of another shape: every item is flagged
  ``invalid_response``;
- an item without a result, with more than one result, or whose result holds
  an unknown category, a confidence outside 0 to 1, a ``targeted_child`` that
  is neither a label of the request nor ``none``, or a member of another
  type: that item is flagged ``invalid_response``.

A result whose ``item_id`` is not in the request is ignored; the item it
should have named is then without a result and is flagged. The category is
matched case-insensitively. The module performs no I/O.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING, cast

from quicken_helper.categorization.llm_client import STOP_REFUSAL
from quicken_helper.categorization.request_builder import NO_CHILD

if TYPE_CHECKING:
    from quicken_helper.categorization.llm_client import LlmResponse

__all__ = ["FlagReason", "ParsedItem", "parse_response"]


class FlagReason(StrEnum):
    """The closed set of review-flag reasons (D11)."""

    LOW_CONFIDENCE = "low_confidence"
    DATE_RULE_REVIEW = "date_rule_review"
    REFUSAL = "refusal"
    INVALID_RESPONSE = "invalid_response"
    OUTPUT_TRUNCATED = "output_truncated"
    REFUND_UNRESOLVED = "refund_unresolved"
    RUN_STOPPED = "run_stopped"


@dataclass(frozen=True)
class ParsedItem:
    """The validated result of one request item.

    Attributes:
        item_id: The request-local item ID.
        category: The canonical category name, or ``None`` when flagged.
        confidence: The confidence from 0 to 1, or ``None`` when flagged.
        targeted_child: The label of the targeted child, or ``None`` for no
            child and for a flagged item.
        event_hosting_candidate: Whether the item is for hosting an event.
        explanation: The short explanation of the model; empty when flagged.
        flag_reason: ``refusal`` or ``invalid_response``, or ``None`` for a
            valid result.
    """

    item_id: str
    category: str | None = None
    confidence: Decimal | None = None
    targeted_child: str | None = None
    event_hosting_candidate: bool = False
    explanation: str = ""
    flag_reason: FlagReason | None = None

    @property
    def valid(self) -> bool:
        """Return whether the result passed validation."""
        return self.flag_reason is None


def _reject_constant(name: str) -> None:
    """Reject the non-finite JSON constants ``NaN`` and ``Infinity``.

    Args:
        name: The constant the decoder met.

    Raises:
        ValueError: Always; a confidence must be a finite number.
    """
    raise ValueError(f"non-finite JSON constant {name}")


def _decode_entries(text: str) -> list[object] | None:
    """Return the ``items`` array of the response document, or ``None``.

    Args:
        text: The response text.

    Returns:
        list[object] | None: The array, or ``None`` when the text is not JSON
        or is not an object with an ``items`` array.
    """
    try:
        document = cast(
            "object",
            json.loads(text, parse_float=Decimal, parse_constant=_reject_constant),
        )
    except ValueError:
        return None
    if not isinstance(document, dict):
        return None
    entries = cast("dict[str, object]", document).get("items")
    if not isinstance(entries, list):
        return None
    return cast("list[object]", entries)


def _confidence(value: object) -> Decimal | None:
    """Return a confidence from 0 to 1 as ``Decimal``, or ``None``.

    Args:
        value: The decoded ``confidence`` member.

    Returns:
        Decimal | None: The exact value, or ``None`` when the member is not a
        number or lies outside 0 to 1.
    """
    # A JSON boolean is an ``int`` in Python and is not a confidence.
    if isinstance(value, bool) or not isinstance(value, int | Decimal):
        return None
    confidence = Decimal(value)
    if not Decimal(0) <= confidence <= Decimal(1):
        return None
    return confidence


def _validated(
    item_id: str,
    entry: dict[str, object],
    canonical: dict[str, str],
    child_labels: frozenset[str],
) -> ParsedItem:
    """Return the validated result of one response entry.

    Args:
        item_id: The request-local item ID of the entry.
        entry: The decoded response entry.
        canonical: The canonical category name per casefolded name.
        child_labels: The child labels of the request.

    Returns:
        ParsedItem: The result, flagged ``invalid_response`` when any member
        fails validation.
    """
    invalid = ParsedItem(item_id, flag_reason=FlagReason.INVALID_RESPONSE)
    raw_category = entry.get("category")
    category = (
        canonical.get(raw_category.casefold())
        if isinstance(raw_category, str)
        else None
    )
    confidence = _confidence(entry.get("confidence"))
    target = entry.get("targeted_child")
    hosting = entry.get("event_hosting_candidate")
    explanation = entry.get("explanation")
    # Each member is checked on its own; one failure flags the whole item.
    if category is None or confidence is None:
        return invalid
    if not isinstance(target, str) or (
        target != NO_CHILD and target not in child_labels
    ):
        return invalid
    if not isinstance(hosting, bool) or not isinstance(explanation, str):
        return invalid
    return ParsedItem(
        item_id,
        category=category,
        confidence=confidence,
        targeted_child=None if target == NO_CHILD else target,
        event_hosting_candidate=hosting,
        explanation=explanation,
    )


def parse_response(
    response: LlmResponse,
    *,
    item_ids: Sequence[str],
    child_labels: Iterable[str],
    category_names: Iterable[str],
) -> dict[str, ParsedItem]:
    """Validate a model response against its request.

    Args:
        response: The answered request.
        item_ids: The item IDs of the request.
        child_labels: The child labels of the request.
        category_names: The active category names.

    Returns:
        dict[str, ParsedItem]: One result per requested item ID, in request
        order; a result is either valid or flagged with category ``None``.
    """
    # A refusal carries no usable result for any item of the request.
    if response.stop_reason == STOP_REFUSAL:
        return {
            item_id: ParsedItem(item_id, flag_reason=FlagReason.REFUSAL)
            for item_id in item_ids
        }
    # Start with every item flagged; a valid entry replaces its flag below.
    results = {
        item_id: ParsedItem(item_id, flag_reason=FlagReason.INVALID_RESPONSE)
        for item_id in item_ids
    }
    entries = _decode_entries(response.text)
    if entries is None:
        return results
    # Map casefolded names to canonical names for the case-insensitive match.
    canonical = {name.casefold(): name for name in category_names}
    labels = frozenset(child_labels)
    seen: set[str] = set()
    # Attribute each entry to its request item; unknown IDs are ignored.
    for raw in entries:
        if not isinstance(raw, dict):
            continue
        entry = cast("dict[str, object]", raw)
        item_id = entry.get("item_id")
        if not isinstance(item_id, str) or item_id not in results:
            continue
        # A second result for the same item makes the item ambiguous.
        if item_id in seen:
            results[item_id] = ParsedItem(
                item_id, flag_reason=FlagReason.INVALID_RESPONSE
            )
            continue
        seen.add(item_id)
        results[item_id] = _validated(item_id, entry, canonical, labels)
    return results
