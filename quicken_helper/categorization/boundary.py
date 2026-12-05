"""The data-boundary guard of every model request (D7).

A request may hold only item descriptions, merchant names, the category
definition, and per child an anonymous label, an integer age, and a gender
from a closed set, plus the request-local token ``item_id``.

``assert_within_data_boundary`` checks the keyword arguments of one request:

- the top-level key set equals ``model``, ``max_tokens``, ``system``,
  ``messages``, ``output_config``;
- ``output_config`` holds only ``effort`` and ``format``;
- the system blocks are text blocks whose texts equal the expected texts of
  the request builder, and only the first block may carry ``cache_control``;
- ``messages`` is one message with role ``user`` whose content parses as JSON
  with only the key paths ``groups[].merchant``,
  ``groups[].children[].label|age|gender``, and
  ``groups[].items[].item_id|description``, each value in its permitted form.

Anything else raises ``DataBoundaryViolation`` naming the offending key.
``guarded_send`` runs the guard and only then calls the sender, so a violating
request is never sent. The module performs no I/O.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from typing import cast

from quicken_helper.categories.profile import Gender

__all__ = [
    "TOP_LEVEL_KEYS",
    "DataBoundaryViolation",
    "assert_within_data_boundary",
    "guarded_send",
]

TOP_LEVEL_KEYS = frozenset(
    {"model", "max_tokens", "system", "messages", "output_config"}
)

_OUTPUT_CONFIG_KEYS = frozenset({"effort", "format"})
_TEXT_BLOCK_KEYS = frozenset({"type", "text"})
_CACHED_BLOCK_KEYS = _TEXT_BLOCK_KEYS | {"cache_control"}
_CACHE_CONTROL_KEYS = frozenset({"type", "ttl"})
_CACHE_TTLS = frozenset({"5m", "1h"})
_MESSAGE_KEYS = frozenset({"role", "content"})
_PAYLOAD_KEYS = frozenset({"groups"})
_GROUP_KEYS = frozenset({"merchant", "children", "items"})
_CHILD_KEYS = frozenset({"label", "age", "gender"})
_ITEM_KEYS = frozenset({"item_id", "description"})
_LABEL_PATTERN = re.compile(r"^child-[0-9]+$")
_ITEM_ID_PATTERN = re.compile(r"^i[0-9]+$")
_GENDERS = frozenset(member.value for member in Gender)


class DataBoundaryViolation(Exception):
    """A request holds a key or a value form outside the data boundary.

    The message names the key and the rule, never the value, so that a log
    record of the violation holds no request content.

    Attributes:
        key: The offending key (the last segment of ``path``).
        path: The key path of the offending key within the request.
    """

    def __init__(self, path: str, reason: str) -> None:
        """Create the violation for one key path.

        Args:
            path: The key path of the offending key, for example
                ``messages[0].content.groups[].items[].amount``.
            reason: The rule that the key or its value form breaks.
        """
        super().__init__(f"data boundary violation at {path}: {reason}")
        self.path = path
        self.key = path.rsplit(".", 1)[-1].split("[", 1)[0]


def _as_object(value: object, path: str) -> dict[str, object]:
    """Return ``value`` as a JSON object or raise for ``path``.

    Args:
        value: The candidate object.
        path: The key path of the value.

    Returns:
        dict[str, object]: The value, typed as an object.

    Raises:
        DataBoundaryViolation: When the value is not an object.
    """
    if not isinstance(value, dict):
        raise DataBoundaryViolation(path, "must be an object")
    return cast("dict[str, object]", value)


def _as_list(value: object, path: str) -> list[object]:
    """Return ``value`` as a JSON array or raise for ``path``.

    Args:
        value: The candidate array.
        path: The key path of the value.

    Returns:
        list[object]: The value, typed as a list.

    Raises:
        DataBoundaryViolation: When the value is not a list.
    """
    if not isinstance(value, list):
        raise DataBoundaryViolation(path, "must be an array")
    return cast("list[object]", value)


def _check_keys(
    mapping: Mapping[str, object], allowed: frozenset[str], path: str
) -> None:
    """Require the key set of ``mapping`` to equal ``allowed``.

    Args:
        mapping: The object to check.
        allowed: The permitted keys, each of which is also required.
        path: The key path of the object ("" for the request itself).

    Raises:
        DataBoundaryViolation: Naming the first key outside ``allowed`` in
            sorted order, or otherwise the first missing key.
    """
    prefix = f"{path}." if path else ""
    # An unknown key is reported before a missing one: it is the possible leak.
    for key in sorted(mapping):
        if key not in allowed:
            raise DataBoundaryViolation(f"{prefix}{key}", "key is not permitted")
    # Every permitted key is required, so a partial request is rejected too.
    for key in sorted(allowed):
        if key not in mapping:
            raise DataBoundaryViolation(f"{prefix}{key}", "key is required")


def _check_string(
    value: object, path: str, pattern: re.Pattern[str] | None = None
) -> None:
    """Require ``value`` to be a string, matching ``pattern`` when given.

    Args:
        value: The candidate string.
        path: The key path of the value.
        pattern: The form the string must match, or ``None`` for any string.

    Raises:
        DataBoundaryViolation: When the value has another form.
    """
    if not isinstance(value, str):
        raise DataBoundaryViolation(path, "must be a string")
    if pattern is not None and pattern.match(value) is None:
        raise DataBoundaryViolation(path, f"must match {pattern.pattern}")


def _check_system(system: object, expected_system: Sequence[str]) -> None:
    """Check the system blocks against the builder's expected texts.

    Args:
        system: The ``system`` value of the request.
        expected_system: The text of each system block, in order.

    Raises:
        DataBoundaryViolation: When the block count, a block key, a block
            text, or a ``cache_control`` value differs from the permitted form.
    """
    blocks = _as_list(system, "system")
    if len(blocks) != len(expected_system):
        raise DataBoundaryViolation(
            "system", f"must hold exactly {len(expected_system)} blocks"
        )
    # Compare each block with the expected text of its position.
    for index, (raw, expected) in enumerate(zip(blocks, expected_system, strict=True)):
        path = f"system[{index}]"
        block = _as_object(raw, path)
        # ``cache_control`` is optional and permitted on the first block only.
        cached = index == 0 and "cache_control" in block
        _check_keys(block, _CACHED_BLOCK_KEYS if cached else _TEXT_BLOCK_KEYS, path)
        if block["type"] != "text":
            raise DataBoundaryViolation(f"{path}.type", "must be text")
        if block["text"] != expected:
            raise DataBoundaryViolation(
                f"{path}.text", "must equal the instructions of the request builder"
            )
        if "cache_control" in block:
            _check_cache_control(block["cache_control"], f"{path}.cache_control")


def _check_cache_control(value: object, path: str) -> None:
    """Require an ephemeral cache control with a permitted TTL.

    Args:
        value: The ``cache_control`` value of the first system block.
        path: The key path of the value.

    Raises:
        DataBoundaryViolation: When the value has another form.
    """
    control = _as_object(value, path)
    _check_keys(control, _CACHE_CONTROL_KEYS, path)
    if control["type"] != "ephemeral":
        raise DataBoundaryViolation(f"{path}.type", "must be ephemeral")
    if control["ttl"] not in _CACHE_TTLS:
        raise DataBoundaryViolation(f"{path}.ttl", "must be 5m or 1h")


def _check_child(raw: object, path: str) -> None:
    """Check one child of a group: label, integer age, closed-set gender.

    Args:
        raw: The child object.
        path: The key path of the child.

    Raises:
        DataBoundaryViolation: When a key or a value form is not permitted.
    """
    child = _as_object(raw, path)
    _check_keys(child, _CHILD_KEYS, path)
    _check_string(child["label"], f"{path}.label", _LABEL_PATTERN)
    age = child["age"]
    # A JSON boolean is an ``int`` in Python and is not an age.
    if isinstance(age, bool) or not isinstance(age, int):
        raise DataBoundaryViolation(f"{path}.age", "must be an integer")
    if child["gender"] not in _GENDERS:
        raise DataBoundaryViolation(
            f"{path}.gender", "must be a gender of the closed set"
        )


def _check_item(raw: object, path: str) -> None:
    """Check one item of a group: the request-local ID and the description.

    Args:
        raw: The item object.
        path: The key path of the item.

    Raises:
        DataBoundaryViolation: When a key or a value form is not permitted.
    """
    item = _as_object(raw, path)
    _check_keys(item, _ITEM_KEYS, path)
    _check_string(item["item_id"], f"{path}.item_id", _ITEM_ID_PATTERN)
    _check_string(item["description"], f"{path}.description")


def _check_payload(content: object, path: str) -> None:
    """Check the JSON text of the user message against the key-path allowlist.

    Args:
        content: The ``content`` value of the user message.
        path: The key path of the content.

    Raises:
        DataBoundaryViolation: When the content is not JSON text or holds a
            key or a value form outside the allowlist.
    """
    if not isinstance(content, str):
        raise DataBoundaryViolation(path, "must be JSON text")
    try:
        parsed = cast("object", json.loads(content))
    except json.JSONDecodeError:
        raise DataBoundaryViolation(path, "must be JSON text") from None
    payload = _as_object(parsed, path)
    _check_keys(payload, _PAYLOAD_KEYS, path)
    groups_path = f"{path}.groups[]"
    # Each group is one order: a merchant, its children context, and its items.
    for raw_group in _as_list(payload["groups"], f"{path}.groups"):
        group = _as_object(raw_group, groups_path)
        _check_keys(group, _GROUP_KEYS, groups_path)
        _check_string(group["merchant"], f"{groups_path}.merchant")
        # Every child holds only the anonymous label, the age, and the gender.
        for child in _as_list(group["children"], f"{groups_path}.children"):
            _check_child(child, f"{groups_path}.children[]")
        # Every item holds only its request-local ID and its description.
        for item in _as_list(group["items"], f"{groups_path}.items"):
            _check_item(item, f"{groups_path}.items[]")


def assert_within_data_boundary(
    request_kwargs: Mapping[str, object], expected_system: Sequence[str]
) -> None:
    """Raise unless ``request_kwargs`` stays within the data boundary (D7).

    Args:
        request_kwargs: The keyword arguments of one model request.
        expected_system: The text of each system block that the request
            builder produced (instructions plus definition, then the payload
            guidance), in order.

    Raises:
        DataBoundaryViolation: Naming the first offending key.
    """
    _check_keys(request_kwargs, TOP_LEVEL_KEYS, "")
    _check_string(request_kwargs["model"], "model")
    max_tokens = request_kwargs["max_tokens"]
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int):
        raise DataBoundaryViolation("max_tokens", "must be an integer")
    output_config = _as_object(request_kwargs["output_config"], "output_config")
    _check_keys(output_config, _OUTPUT_CONFIG_KEYS, "output_config")
    _check_system(request_kwargs["system"], expected_system)
    messages = _as_list(request_kwargs["messages"], "messages")
    if len(messages) != 1:
        raise DataBoundaryViolation("messages", "must hold exactly one message")
    message = _as_object(messages[0], "messages[0]")
    _check_keys(message, _MESSAGE_KEYS, "messages[0]")
    if message["role"] != "user":
        raise DataBoundaryViolation("messages[0].role", "must be user")
    _check_payload(message["content"], "messages[0].content")


def guarded_send[T](
    request_kwargs: Mapping[str, object],
    expected_system: Sequence[str],
    send: Callable[..., T],
) -> T:
    """Run the guard and, only when it passes, call ``send``.

    Args:
        request_kwargs: The keyword arguments of one model request.
        expected_system: The system texts the request builder produced.
        send: The SDK call; it receives ``request_kwargs`` as keyword
            arguments.

    Returns:
        T: The result of ``send``.

    Raises:
        DataBoundaryViolation: When the guard rejects the request; ``send`` is
            then not called.
    """
    assert_within_data_boundary(request_kwargs, expected_system)
    return send(**request_kwargs)
