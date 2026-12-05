"""Builder of classification requests for the model (D2, D3, D7, D16).

``ClassificationRequestBuilder`` turns groups of eligible items into the
keyword arguments of one Messages API request:

- ``system`` holds two text blocks. Block 1 is the instructions plus the
  serialized category definition and carries ``cache_control`` ephemeral with
  the TTL of the settings. Block 2 describes the fixed payload shape.
- ``messages`` holds one user message whose content is JSON text with one
  group per order: the merchant, the children context at the purchase date
  (label, age, gender; a child not yet born is omitted), and the items with a
  request-local ``item_id`` and the description.
- ``output_config`` holds the effort of the settings and the JSON-schema
  response format.

The builder is parameterized by the instructions and the response schema, so
another classifier can reuse it; the payload shape is fixed. The builder
accepts only ``EligibleItem`` values and applies the data-boundary guard to
every request it returns. The module performs no I/O.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from quicken_helper.categories.profile import LlmChild, project_for_llm
from quicken_helper.categorization.boundary import assert_within_data_boundary
from quicken_helper.categorization.exclusion import EligibleItem

if TYPE_CHECKING:
    from datetime import date

    from quicken_helper.categories.model import CategoryDefinition
    from quicken_helper.categories.profile import FamilyProfile
    from quicken_helper.categorization.settings import CategorizationSettings

__all__ = [
    "DEFAULT_INSTRUCTIONS",
    "NO_CHILD",
    "PAYLOAD_GUIDANCE",
    "ClassificationRequest",
    "ClassificationRequestBuilder",
    "RequestGroup",
    "RequestItem",
    "ResponseSchemaFactory",
    "build_category_response_schema",
    "children_context_hash",
    "serialize_definition",
]

NO_CHILD = "none"

DEFAULT_INSTRUCTIONS = (
    "You assign each purchased item to exactly one category of the category "
    "definition below. Always choose the best existing category; never invent "
    "a category and never fall back to a generic category when a specific one "
    "fits. For each item also report: confidence, a number from 0 to 1; "
    "targeted_child, the label of the single child the item is clearly for, "
    'or "none"; event_hosting_candidate, whether the item is for hosting an '
    "event such as a party; and explanation, one short sentence.\n\n"
    "Category definition, one JSON object per line with name, description, "
    "and rule:"
)

PAYLOAD_GUIDANCE = (
    "The user message is a JSON object with the key groups. Each group is one "
    "order: merchant is the retailer name, children lists the household "
    "children by anonymous label with age and gender, and items lists the "
    "purchased items by item_id and description. Return one result per "
    "item_id, using only category names of the definition."
)

ResponseSchemaFactory = Callable[[Sequence[str], Sequence[str]], dict[str, object]]


def _require_eligible(item: object) -> None:
    """Raise unless ``item`` came from the exclusion function.

    Args:
        item: The candidate member of a request group.

    Raises:
        TypeError: When ``item`` is not an ``EligibleItem``.
    """
    if not isinstance(item, EligibleItem):
        raise TypeError("a request group accepts only EligibleItem values")


@dataclass(frozen=True)
class RequestGroup:
    """The eligible items of one order.

    Attributes:
        merchant: The retailer name of the order.
        purchase_date: The order date; ages are computed at this date and the
            date itself is never sent.
        items: The eligible items of the order, in item order.
    """

    merchant: str
    purchase_date: date
    items: tuple[EligibleItem, ...]

    def __post_init__(self) -> None:
        """Reject an item that did not pass the exclusion function.

        Raises:
            TypeError: When an item is not an ``EligibleItem``.
        """
        # Only items that passed exclusion may reach a request.
        for item in self.items:
            _require_eligible(item)


@dataclass(frozen=True)
class RequestItem:
    """One item of a built request.

    Attributes:
        item_id: The request-local token (``i<n>``) that correlates the response.
        item: The eligible item.
        context_hash: The children-context hash of the item's group.
        purchase_date: The purchase date of the item's group.
    """

    item_id: str
    item: EligibleItem
    context_hash: str
    purchase_date: date


@dataclass(frozen=True)
class ClassificationRequest:
    """One built model request.

    Attributes:
        kwargs: The keyword arguments of the Messages API call.
        system_texts: The text of each system block, which the guard compares
            with the blocks of ``kwargs`` before the request is sent.
        items: The items of the request in ``item_id`` order.
        child_labels: The labels of every child in the request, sorted.
    """

    kwargs: Mapping[str, object]
    system_texts: tuple[str, ...]
    items: tuple[RequestItem, ...]
    child_labels: tuple[str, ...]

    @property
    def item_ids(self) -> tuple[str, ...]:
        """Return the request-local item IDs in request order."""
        # Project the correlation tokens for the response parser.
        return tuple(entry.item_id for entry in self.items)


def children_context_hash(children: Sequence[LlmChild]) -> str:
    """Return the hash of an anonymized children context.

    Args:
        children: The children of one group (label, age, gender).

    Returns:
        str: The SHA-256 hex digest of the canonical JSON of the list sorted
        by label, so the hash does not depend on the order of the children.
    """
    # Sort by label so that the same context always serializes identically.
    context = [child.as_json() for child in sorted(children, key=lambda c: c.label)]
    canonical = json.dumps(context, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def serialize_definition(definition: CategoryDefinition) -> str:
    """Return the definition as text, one JSON line per category.

    Args:
        definition: The active category definition.

    Returns:
        str: One line per category in document order, each a JSON object with
        ``name``, ``description``, and ``rule``.
    """
    # One line per category keeps the cached prefix stable and readable.
    lines = [
        json.dumps(
            {
                "name": category.name,
                "description": category.description,
                "rule": category.rule,
            },
            ensure_ascii=False,
        )
        for category in definition.categories
    ]
    return "\n".join(lines)


def build_category_response_schema(
    category_names: Sequence[str], child_labels: Sequence[str]
) -> dict[str, object]:
    """Return the response schema of a categorization request (D2).

    Args:
        category_names: The active category names in document order.
        child_labels: The child labels of the request.

    Returns:
        dict[str, object]: A JSON schema with every property required and no
        additional properties; ``category`` is an enum of the names and
        ``targeted_child`` an enum of the labels plus ``none``.
    """
    item_properties: dict[str, object] = {
        "item_id": {"type": "string"},
        "category": {"type": "string", "enum": list(category_names)},
        "confidence": {"type": "number"},
        "targeted_child": {"type": "string", "enum": [*child_labels, NO_CHILD]},
        "event_hosting_candidate": {"type": "boolean"},
        "explanation": {"type": "string"},
    }
    item_schema: dict[str, object] = {
        "type": "object",
        "properties": item_properties,
        "required": list(item_properties),
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"items": {"type": "array", "items": item_schema}},
        "required": ["items"],
        "additionalProperties": False,
    }


class ClassificationRequestBuilder:
    """Build guarded model requests from groups of eligible items.

    The builder holds the instructions, the response-schema factory, and the
    settings. ``build`` is pure: it numbers the items, projects the children
    of each group at its purchase date, assembles the keyword arguments, and
    runs the data-boundary guard before returning. It never sends a request.

    The payload shape is fixed (D7); only the instructions and the response
    schema vary between classifiers.
    """

    def __init__(
        self,
        settings: CategorizationSettings,
        *,
        instructions: str = DEFAULT_INSTRUCTIONS,
        response_schema: ResponseSchemaFactory = build_category_response_schema,
    ) -> None:
        """Create a builder.

        Args:
            settings: The categorization settings (model, effort, token limit,
                cache TTL).
            instructions: The fixed instructions of system block 1.
            response_schema: Returns the response schema for the category
                names and the child labels of a request.
        """
        self._settings = settings
        self._instructions = instructions
        self._response_schema = response_schema

    def build(
        self,
        definition: CategoryDefinition,
        profile: FamilyProfile,
        groups: Sequence[RequestGroup],
    ) -> ClassificationRequest:
        """Return the guarded request of ``groups``.

        Args:
            definition: The active category definition.
            profile: The family profile; only label, age at the purchase date,
                and gender of each child reach the request.
            groups: One group per order, each with its eligible items.

        Returns:
            ClassificationRequest: The keyword arguments and their metadata.

        Raises:
            DataBoundaryViolation: When the built request leaves the data
                boundary, which indicates a defect in the builder parameters.
        """
        payload_groups: list[dict[str, object]] = []
        items: list[RequestItem] = []
        labels: set[str] = set()
        # Number the items across all groups so each ID is unique in the request.
        for group in groups:
            children = project_for_llm(profile, group.purchase_date)
            context_hash = children_context_hash(children)
            # Collect the labels for the ``targeted_child`` enum of the schema.
            labels.update(child.label for child in children)
            payload_items: list[dict[str, str]] = []
            # Give every item of the group its request-local token.
            for item in group.items:
                item_id = f"i{len(items) + 1}"
                items.append(
                    RequestItem(item_id, item, context_hash, group.purchase_date)
                )
                payload_items.append(
                    {"item_id": item_id, "description": item.description}
                )
            payload_groups.append(
                {
                    "merchant": group.merchant,
                    "children": [child.as_json() for child in children],
                    "items": payload_items,
                }
            )
        child_labels = tuple(sorted(labels))
        system_texts = (
            f"{self._instructions}\n{serialize_definition(definition)}",
            PAYLOAD_GUIDANCE,
        )
        # Keep document order so the enum equals the active names in order.
        category_names = [category.name for category in definition.categories]
        kwargs: dict[str, object] = {
            "model": self._settings.model_id,
            "max_tokens": self._settings.max_tokens,
            "system": [
                {
                    "type": "text",
                    "text": system_texts[0],
                    "cache_control": {
                        "type": "ephemeral",
                        "ttl": self._settings.cache_ttl,
                    },
                },
                {"type": "text", "text": system_texts[1]},
            ],
            "messages": [
                {
                    "role": "user",
                    "content": json.dumps(
                        {"groups": payload_groups}, ensure_ascii=False
                    ),
                }
            ],
            "output_config": {
                "effort": self._settings.effort,
                "format": {
                    "type": "json_schema",
                    "schema": self._response_schema(category_names, child_labels),
                },
            },
        }
        assert_within_data_boundary(kwargs, system_texts)
        return ClassificationRequest(kwargs, system_texts, tuple(items), child_labels)
