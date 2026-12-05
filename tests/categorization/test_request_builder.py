"""Tests for ``quicken_helper.categorization.request_builder`` (D2, D3, D16)."""

from __future__ import annotations

import copy
import json
from collections.abc import Sequence
from datetime import date
from typing import cast

import pytest
from fakes import (
    HOME,
    MERCHANT,
    TOYS,
    candidate,
    definition,
    eligible,
    group,
    profile,
)

from quicken_helper.categories.model import BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY
from quicken_helper.categories.profile import ChildProfile, Gender, LlmChild
from quicken_helper.categorization.boundary import (
    DataBoundaryViolation,
    assert_within_data_boundary,
)
from quicken_helper.categorization.exclusion import EligibleItem
from quicken_helper.categorization.request_builder import (
    DEFAULT_INSTRUCTIONS,
    PAYLOAD_GUIDANCE,
    ClassificationRequest,
    ClassificationRequestBuilder,
    RequestGroup,
    build_category_response_schema,
    children_context_hash,
    serialize_definition,
)
from quicken_helper.categorization.settings import CategorizationSettings

JsonObject = dict[str, object]


def payload_groups(request: ClassificationRequest) -> list[JsonObject]:
    """Return the decoded groups of the user message."""
    messages = cast("list[JsonObject]", request.kwargs["messages"])
    payload = cast("JsonObject", json.loads(cast("str", messages[0]["content"])))
    return cast("list[JsonObject]", payload["groups"])


def output_config(request: ClassificationRequest) -> JsonObject:
    """Return the ``output_config`` of the request."""
    return cast("JsonObject", request.kwargs["output_config"])


def test_children_context_uses_ages_at_the_purchase_date() -> None:
    """Ages are computed at the purchase date and an unborn child is omitted."""
    # Arrange: child-2 is born after the first purchase date.
    family = profile(
        ChildProfile("child-1", Gender.FEMALE, date(2018, 6, 15)),
        ChildProfile("child-2", Gender.MALE, date(2021, 1, 10)),
    )
    groups = [
        group(eligible(0), purchase_date=date(2020, 6, 14)),
        group(eligible(1), purchase_date=date(2025, 3, 4)),
    ]
    builder = ClassificationRequestBuilder(CategorizationSettings())

    # Act
    request = builder.build(definition(), family, groups)

    # Assert
    first, second = payload_groups(request)
    assert first["children"] == [{"label": "child-1", "age": 1, "gender": "female"}]
    assert second["children"] == [
        {"label": "child-1", "age": 6, "gender": "female"},
        {"label": "child-2", "age": 4, "gender": "male"},
    ]
    assert request.child_labels == ("child-1", "child-2")
    serialized = json.dumps(request.kwargs, sort_keys=True)
    # Neither a purchase date nor a birth date occurs in the request.
    for excluded in ("2020-06-14", "2025-03-04", "2018-06-15", "2021-01-10"):
        assert excluded not in serialized


def test_request_shape_follows_settings_and_the_active_definition() -> None:
    """The format, effort, and token limit come from the definition and settings."""
    # Arrange
    settings = CategorizationSettings(
        model="synthetic-model-1", max_tokens=1234, effort="low"
    )
    builder = ClassificationRequestBuilder(settings)

    # Act
    request = builder.build(definition(), profile(), [group()])

    # Assert
    config = output_config(request)
    response_format = cast("JsonObject", config["format"])
    schema = cast("JsonObject", response_format["schema"])
    items = cast("JsonObject", cast("JsonObject", schema["properties"])["items"])
    properties = cast(
        "dict[str, JsonObject]", cast("JsonObject", items["items"])["properties"]
    )
    assert response_format["type"] == "json_schema"
    assert properties["category"]["enum"] == [
        HOME,
        TOYS,
        BIRTHDAY_CATEGORY,
        CHRISTMAS_CATEGORY,
    ]
    assert properties["targeted_child"]["enum"] == ["child-1", "child-2", "none"]
    assert config["effort"] == "low"
    assert request.kwargs["max_tokens"] == 1234
    assert request.kwargs["model"] == "synthetic-model-1"
    assert set(request.kwargs) == {
        "model",
        "max_tokens",
        "system",
        "messages",
        "output_config",
    }
    # The sampling and tool parameters are never sent.
    for absent in ("tool_choice", "tools", "temperature", "top_p", "top_k"):
        assert absent not in request.kwargs


@pytest.mark.parametrize("ttl", ["1h", "5m"])
def test_system_block_one_carries_ephemeral_cache_control_with_settings_ttl(
    ttl: str,
) -> None:
    """System block 1 carries the ephemeral cache control with the settings TTL."""
    # Arrange
    settings = (
        CategorizationSettings(cache_ttl="1h")
        if ttl == "1h"
        else CategorizationSettings()
    )
    builder = ClassificationRequestBuilder(settings)

    # Act
    request = builder.build(definition(), profile(), [group()])

    # Assert
    first, second = cast("list[JsonObject]", request.kwargs["system"])
    assert first["cache_control"] == {"type": "ephemeral", "ttl": ttl}
    assert (
        first["text"] == f"{DEFAULT_INSTRUCTIONS}\n{serialize_definition(definition())}"
    )
    assert second == {"type": "text", "text": PAYLOAD_GUIDANCE}
    assert request.system_texts == (first["text"], PAYLOAD_GUIDANCE)


def test_definition_is_serialized_one_json_line_per_category_in_order() -> None:
    """Each category is one JSON line with name, description, and rule."""
    # Arrange / Act
    lines = serialize_definition(definition()).split("\n")

    # Assert
    assert [json.loads(line)["name"] for line in lines] == [
        HOME,
        TOYS,
        BIRTHDAY_CATEGORY,
        CHRISTMAS_CATEGORY,
    ]
    assert json.loads(lines[0]) == {
        "name": HOME,
        "description": "Household goods",
        "rule": "Use for supplies",
    }


def test_items_are_numbered_across_groups_in_item_order() -> None:
    """Item IDs run ``i1`` to ``iN`` over all groups, with their group metadata."""
    # Arrange
    first_date, second_date = date(2025, 3, 4), date(2020, 6, 14)
    groups = [
        group(eligible(0, "First"), eligible(1, "Second"), purchase_date=first_date),
        group(
            eligible(2, "Third"), merchant="Other Retailer", purchase_date=second_date
        ),
    ]
    builder = ClassificationRequestBuilder(CategorizationSettings())

    # Act
    request = builder.build(definition(), profile(), groups)

    # Assert
    assert request.item_ids == ("i1", "i2", "i3")
    assert [entry.item.description for entry in request.items] == [
        "First",
        "Second",
        "Third",
    ]
    assert [entry.purchase_date for entry in request.items] == [
        first_date,
        first_date,
        second_date,
    ]
    assert request.items[0].context_hash == request.items[1].context_hash
    assert request.items[0].context_hash != request.items[2].context_hash
    payload = payload_groups(request)
    assert payload[1]["merchant"] == "Other Retailer"
    assert payload[1]["items"] == [{"item_id": "i3", "description": "Third"}]
    assert payload[0]["merchant"] == MERCHANT


def custom_schema(
    category_names: Sequence[str], child_labels: Sequence[str]
) -> dict[str, object]:
    """Return a synthetic non-default response schema."""
    return {
        "type": "object",
        "properties": {
            "labels": {"type": "array", "items": {"enum": list(category_names)}},
            "children": {"type": "integer", "const": len(child_labels)},
        },
    }


def test_non_default_instructions_and_schema_stay_within_the_guard() -> None:
    """A reused builder passes the guard, which still rejects a forbidden key."""
    # Arrange
    builder = ClassificationRequestBuilder(
        CategorizationSettings(),
        instructions="Synthetic instructions for another classifier.",
        response_schema=custom_schema,
    )

    # Act
    request = builder.build(definition(), profile(), [group()])

    # Assert: the built request is accepted and carries the custom parts.
    assert_within_data_boundary(request.kwargs, request.system_texts)
    assert request.system_texts[0].startswith("Synthetic instructions")
    response_format = cast("JsonObject", output_config(request)["format"])
    assert response_format["schema"] == custom_schema(
        [HOME, TOYS, BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY], ["child-1", "child-2"]
    )
    # A forbidden key added to the payload is still rejected.
    kwargs = copy.deepcopy(dict(request.kwargs))
    groups = payload_groups(request)
    groups[0]["amount"] = "1.00"
    cast("list[JsonObject]", kwargs["messages"])[0]["content"] = json.dumps(
        {"groups": groups}
    )
    with pytest.raises(DataBoundaryViolation) as raised:
        assert_within_data_boundary(kwargs, request.system_texts)
    assert raised.value.key == "amount"


def test_children_context_hash_is_stable_under_child_order() -> None:
    """The hash depends on the children context, not on its order."""
    # Arrange
    first = LlmChild("child-1", 6, Gender.FEMALE)
    second = LlmChild("child-2", 4, Gender.MALE)

    # Act
    forward = children_context_hash([first, second])
    backward = children_context_hash([second, first])
    older = children_context_hash([LlmChild("child-1", 7, Gender.FEMALE), second])

    # Assert
    assert forward == backward
    assert len(forward) == 64
    assert older != forward
    assert children_context_hash([]) != forward


def test_request_group_rejects_an_item_that_is_not_eligible() -> None:
    """A request group accepts only ``EligibleItem`` values."""
    # Arrange
    not_eligible = cast("EligibleItem", candidate())

    # Act / Assert
    with pytest.raises(TypeError, match="EligibleItem"):
        RequestGroup(MERCHANT, date(2025, 3, 4), (not_eligible,))


def test_default_schema_requires_every_property_and_forbids_others() -> None:
    """Every property is required and no additional property is allowed (D2)."""
    # Arrange / Act
    schema = build_category_response_schema([HOME], [])

    # Assert
    items = cast("JsonObject", cast("JsonObject", schema["properties"])["items"])
    item_schema = cast("JsonObject", items["items"])
    assert schema["additionalProperties"] is False
    assert schema["required"] == ["items"]
    assert item_schema["additionalProperties"] is False
    assert item_schema["required"] == [
        "item_id",
        "category",
        "confidence",
        "targeted_child",
        "event_hosting_candidate",
        "explanation",
    ]
    properties = cast("dict[str, JsonObject]", item_schema["properties"])
    assert properties["targeted_child"]["enum"] == ["none"]
