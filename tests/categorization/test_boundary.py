"""Tests for ``quicken_helper.categorization.boundary`` (D7)."""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import cast

import pytest
from boundary_paths import ALLOWLIST, leaf_paths, payload_of
from fakes import MERCHANT, RecordingSender, definition, group, profile, txn
from hypothesis import given, strategies as st

from quicken_helper.categories.profile import ChildProfile, Gender
from quicken_helper.categorization.boundary import (
    DataBoundaryViolation,
    assert_within_data_boundary,
    guarded_send,
)
from quicken_helper.categorization.exclusion import (
    CandidateItem,
    EligibleItem,
    classify_item,
)
from quicken_helper.categorization.request_builder import (
    ClassificationRequest,
    ClassificationRequestBuilder,
    RequestGroup,
)
from quicken_helper.categorization.settings import CategorizationSettings
from quicken_helper.data_model.q_wrapper import QAccount, QTransaction

SENTINELS = (
    "987.65",
    "ORDER-SENTINEL-1",
    "PAYEE-SENTINEL",
    "ACCOUNT-SENTINEL",
    "2001-02-03",
    "NAME-SENTINEL",
    "2025-03-04",
)
FORBIDDEN_KEYS = ("amount", "date", "order_id", "name", "account")
LEVELS = ("top", "payload", "group", "child", "item")

JsonObject = dict[str, object]


@dataclass
class Draft:
    """The copied request arguments and the decoded payload under mutation."""

    kwargs: JsonObject
    payload: JsonObject


Mutation = Callable[[Draft], None]


def built_request() -> ClassificationRequest:
    """Return a valid request of one synthetic order with two children."""
    builder = ClassificationRequestBuilder(CategorizationSettings())
    return builder.build(definition(), profile(), [group()])


def mutated(request: ClassificationRequest, mutation: Mutation) -> JsonObject:
    """Return a deep copy of the request arguments after ``mutation``.

    ``mutation`` receives the copied keyword arguments and the decoded
    payload; the payload is serialized back into the user message afterwards.
    """
    kwargs = copy.deepcopy(dict(request.kwargs))
    payload = payload_of(kwargs)
    mutation(Draft(kwargs, payload))
    messages = cast("list[dict[str, object]]", kwargs["messages"])
    if messages:
        messages[0]["content"] = json.dumps(payload)
    return kwargs


def first(payload: JsonObject, *keys: str) -> JsonObject:
    """Return the first group, or the first member of one of its arrays."""
    target = cast("list[JsonObject]", payload["groups"])[0]
    # Descend through the named arrays, taking the first element of each.
    for key in keys:
        target = cast("list[JsonObject]", target[key])[0]
    return target


def add_key(level: str, key: str) -> Mutation:
    """Return a mutation that adds ``key`` at ``level``."""

    def mutation(draft: Draft) -> None:
        """Add the forbidden key to the object of the level."""
        targets: dict[str, JsonObject] = {
            "top": draft.kwargs,
            "payload": draft.payload,
            "group": first(draft.payload),
            "child": first(draft.payload, "children"),
            "item": first(draft.payload, "items"),
        }
        targets[level][key] = "SYNTHETIC-VALUE"

    return mutation


def set_child(key: str, value: object) -> Mutation:
    """Return a mutation that sets ``key`` of the first child."""

    def mutation(draft: Draft) -> None:
        """Replace the child value."""
        first(draft.payload, "children")[key] = value

    return mutation


def set_item_id(draft: Draft) -> None:
    """Give the first item an ID outside the ``i<n>`` form."""
    first(draft.payload, "items")["item_id"] = "x1"


def extra_output_config_key(draft: Draft) -> None:
    """Add a key to ``output_config``."""
    cast("JsonObject", draft.kwargs["output_config"])["metadata"] = "SYNTHETIC-VALUE"


def changed_system_text(draft: Draft) -> None:
    """Change the text of system block 1."""
    cast("list[JsonObject]", draft.kwargs["system"])[0]["text"] = "other instructions"


def third_system_block(draft: Draft) -> None:
    """Append a third system block."""
    cast("list[object]", draft.kwargs["system"]).append({"type": "text", "text": "x"})


def two_messages(draft: Draft) -> None:
    """Append a second message."""
    messages = cast("list[object]", draft.kwargs["messages"])
    messages.append(copy.deepcopy(messages[0]))


def assistant_role(draft: Draft) -> None:
    """Change the role of the single message to ``assistant``."""
    cast("list[JsonObject]", draft.kwargs["messages"])[0]["role"] = "assistant"


def drop_merchant(draft: Draft) -> None:
    """Remove the merchant of the first group."""
    del first(draft.payload)["merchant"]


def test_request_holds_only_allowlisted_key_paths_and_no_sentinel() -> None:
    """A request built from an order with sentinel values holds none of them."""
    # Arrange: every excluded field of the order and the profile is a sentinel.
    # The profile model has no name field, so NAME-SENTINEL has no source.
    transaction = QTransaction(
        account=QAccount(name="ACCOUNT-SENTINEL", type="Bank"),
        amount=Decimal("-987.65"),
        payee="PAYEE-SENTINEL",
        category="Home",
    )
    candidate = CandidateItem(
        "example-retailer:ORDER-SENTINEL-1:item:0", "Building blocks set", MERCHANT
    )
    item = classify_item(candidate, transaction, frozenset())
    assert isinstance(item, EligibleItem)
    children = profile(ChildProfile("child-1", Gender.FEMALE, date(2001, 2, 3)))
    builder = ClassificationRequestBuilder(CategorizationSettings())
    request = builder.build(
        definition(), children, [RequestGroup(MERCHANT, date(2025, 3, 4), (item,))]
    )
    sender = RecordingSender()

    # Act
    guarded_send(request.kwargs, request.system_texts, sender)

    # Assert
    serialized = json.dumps(sender.calls[0], sort_keys=True)
    assert set(sender.calls[0]) == {
        "model",
        "max_tokens",
        "system",
        "messages",
        "output_config",
    }
    assert leaf_paths(payload_of(sender.calls[0])) == ALLOWLIST
    # No sentinel text occurs anywhere in the serialized request.
    for sentinel in SENTINELS:
        assert sentinel not in serialized, sentinel


@pytest.mark.parametrize("level", LEVELS)
@pytest.mark.parametrize("key", FORBIDDEN_KEYS)
def test_forbidden_key_raises_naming_the_key_and_sends_nothing(
    key: str, level: str
) -> None:
    """A forbidden key at any level raises and the sender records no call."""
    # Arrange
    request = built_request()
    kwargs = mutated(request, add_key(level, key))
    sender = RecordingSender()

    # Act
    with pytest.raises(DataBoundaryViolation) as raised:
        guarded_send(kwargs, request.system_texts, sender)

    # Assert
    assert raised.value.key == key
    assert key in str(raised.value)
    assert "SYNTHETIC-VALUE" not in str(raised.value)
    assert sender.calls == []


@pytest.mark.parametrize(
    "mutation",
    [
        pytest.param(set_child("label", "kid-1"), id="label-form"),
        pytest.param(set_child("age", 7.5), id="age-fraction"),
        pytest.param(set_child("age", "7"), id="age-string"),
        pytest.param(set_child("age", True), id="age-boolean"),
        pytest.param(set_child("gender", "other"), id="gender-outside-set"),
        pytest.param(set_item_id, id="item-id-form"),
        pytest.param(extra_output_config_key, id="output-config-extra-key"),
        pytest.param(changed_system_text, id="system-text-differs"),
        pytest.param(third_system_block, id="system-third-block"),
        pytest.param(two_messages, id="two-messages"),
        pytest.param(assistant_role, id="assistant-role"),
    ],
)
def test_value_form_violation_raises_and_sends_nothing(mutation: Mutation) -> None:
    """A value form or structure outside D7 raises and nothing is sent."""
    # Arrange
    request = built_request()
    kwargs = mutated(request, mutation)
    sender = RecordingSender()

    # Act / Assert
    with pytest.raises(DataBoundaryViolation):
        guarded_send(kwargs, request.system_texts, sender)
    assert sender.calls == []


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("max_tokens",), "16000"),
        (("max_tokens",), True),
        (("model",), 5),
        (("output_config",), "high"),
        (("system",), "text"),
        (("system", 0, "type"), "image"),
        (("system", 0, "cache_control", "type"), "persistent"),
        (("system", 0, "cache_control", "ttl"), "2h"),
        (("system", 1, "cache_control"), {"type": "ephemeral", "ttl": "5m"}),
        (("messages", 0, "content"), 5),
        (("messages", 0, "content"), "not json"),
        (("messages", 0, "content"), "[]"),
        (("messages", 0, "content"), '{"groups": {}}'),
        (("messages", 0, "content"), '{"groups": [5]}'),
    ],
)
def test_malformed_request_structure_raises(
    path: tuple[str | int, ...], value: object
) -> None:
    """A structural value outside the permitted form raises."""
    # Arrange: replace the value at ``path`` of a valid request.
    request = built_request()
    kwargs = copy.deepcopy(dict(request.kwargs))
    target: object = kwargs
    # Walk to the parent of the value to replace.
    for step in path[:-1]:
        target = cast("dict[str | int, object]", target)[step]
    cast("dict[str | int, object]", target)[path[-1]] = value

    # Act / Assert
    with pytest.raises(DataBoundaryViolation):
        assert_within_data_boundary(kwargs, request.system_texts)


def test_missing_required_key_raises_naming_the_key() -> None:
    """A request without a required key raises naming that key."""
    # Arrange
    request = built_request()
    kwargs = mutated(request, drop_merchant)

    # Act
    with pytest.raises(DataBoundaryViolation) as raised:
        assert_within_data_boundary(kwargs, request.system_texts)

    # Assert
    assert raised.value.key == "merchant"
    assert raised.value.path == "messages[0].content.groups[].merchant"


def test_guarded_send_returns_the_sender_result_for_a_valid_request() -> None:
    """A request within the boundary is sent once and its result returned."""
    # Arrange
    request = built_request()
    sender = RecordingSender()

    # Act
    result = guarded_send(request.kwargs, request.system_texts, sender)

    # Assert
    assert result == "sent"
    assert sender.calls == [dict(request.kwargs)]


CHILDREN = st.lists(
    st.tuples(
        st.sampled_from(list(Gender)),
        st.dates(min_value=date(2000, 1, 1), max_value=date(2030, 12, 31)),
    ),
    max_size=5,
)
DESCRIPTIONS = st.lists(st.text(max_size=40), min_size=1, max_size=4)


@given(
    children=CHILDREN,
    orders=st.lists(
        st.tuples(
            st.text(max_size=30),
            st.dates(min_value=date(2020, 1, 1), max_value=date(2030, 12, 31)),
            DESCRIPTIONS,
        ),
        min_size=1,
        max_size=3,
    ),
)
def test_generated_orders_and_profiles_stay_within_the_allowlist(
    children: list[tuple[Gender, date]],
    orders: list[tuple[str, date, list[str]]],
) -> None:
    """Generated orders and profiles yield only allowlisted paths and forms."""
    # Arrange: one labelled child per generated pair and one group per order.
    family = profile(
        *(
            ChildProfile(f"child-{index + 1}", gender, birth_date)
            for index, (gender, birth_date) in enumerate(children)
        )
    )
    groups: list[RequestGroup] = []
    position = 0
    # Classify every generated description as an item of its order.
    for merchant, purchase_date, descriptions in orders:
        items: list[EligibleItem] = []
        for description in descriptions:
            candidate = CandidateItem(f"ref:{position}", description, merchant)
            item = classify_item(candidate, txn(), frozenset())
            assert isinstance(item, EligibleItem)
            items.append(item)
            position += 1
        groups.append(RequestGroup(merchant, purchase_date, tuple(items)))
    builder = ClassificationRequestBuilder(CategorizationSettings())

    # Act
    request = builder.build(definition(), family, groups)

    # Assert
    payload = payload_of(dict(request.kwargs))
    assert leaf_paths(payload) <= ALLOWLIST
    genders = {member.value for member in Gender}
    # Every child of every group has the permitted value forms.
    for payload_group in cast("list[JsonObject]", payload["groups"]):
        for child in cast("list[JsonObject]", payload_group["children"]):
            assert re.fullmatch(r"child-[0-9]+", cast("str", child["label"]))
            assert type(child["age"]) is int
            assert child["gender"] in genders
