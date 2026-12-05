"""Key-path helpers shared by the data-boundary tests (D7).

This is a plain helper module, not a ``conftest.py``; it defines no fixture.

- ``ALLOWLIST``: the permitted key paths of the user-message payload.
- ``leaf_paths``: the key paths of every leaf of a decoded JSON value.
- ``payload_of``: the decoded payload of the user message of a request.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import cast

ALLOWLIST = {
    "groups[].merchant",
    "groups[].children[].label",
    "groups[].children[].age",
    "groups[].children[].gender",
    "groups[].items[].item_id",
    "groups[].items[].description",
}

JsonObject = dict[str, object]


def leaf_paths(value: object, prefix: str = "") -> set[str]:
    """Return the key paths of every leaf of a decoded JSON value.

    Args:
        value: The decoded JSON value.
        prefix: The key path of ``value``.

    Returns:
        set[str]: One path per leaf; array elements share the path ``[]``.
    """
    if isinstance(value, dict):
        paths: set[str] = set()
        # Extend the path with each key of the object.
        for key, member in cast("dict[str, object]", value).items():
            paths |= leaf_paths(member, f"{prefix}.{key}" if prefix else key)
        return paths
    if isinstance(value, list):
        paths = set()
        # Every element of an array shares the path of the array.
        for member in cast("list[object]", value):
            paths |= leaf_paths(member, f"{prefix}[]")
        return paths
    return {prefix}


def payload_of(kwargs: Mapping[str, object]) -> JsonObject:
    """Return the decoded JSON payload of the user message.

    Args:
        kwargs: The keyword arguments, or the decoded HTTP body, of a request.

    Returns:
        JsonObject: The decoded content of the first message.
    """
    messages = cast("list[dict[str, object]]", kwargs["messages"])
    return cast("JsonObject", json.loads(cast("str", messages[0]["content"])))
