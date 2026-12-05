"""Value-free shape reports of decoded retailer payloads (spec rule P5).

When a payload has an unknown shape, the sidecar logs and stores a report of
its structure so that a follow-up change to the key mapping can be made
without seeing any retailer value. The report is a list of ``{path, type}``
entries in depth-first order: each path names a key or an array element and
each type is a JSON type name. A key that contains a digit is rendered as
``<key>``, because such keys are often identifiers. Array elements share the
path segment ``[]``, and a repeated ``(path, type)`` pair is listed once. The
report holds at most 200 entries and never a value.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import cast

from quicken_helper.orders.adapters.strict_readers import ROOT_PATH, json_type_name

__all__ = ["SHAPE_REPORT_CAP", "build_shape_report"]

SHAPE_REPORT_CAP = 200
_PLACEHOLDER_KEY = "<key>"


def _render_key(key: object) -> str:
    """Return the report form of an object key.

    Args:
        key: The key as decoded.

    Returns:
        str: ``<key>`` when the key contains a digit, otherwise the key text.
    """
    text = str(key)
    return _PLACEHOLDER_KEY if any(char.isdigit() for char in text) else text


def _walk(value: object, path: str) -> Iterator[tuple[str, str]]:
    """Yield ``(path, type)`` pairs of a value and its descendants, depth first.

    Args:
        value: A decoded JSON value.
        path: The value's report path.

    Yields:
        tuple[str, str]: The path and JSON type name of each node.
    """
    yield path, json_type_name(value)
    # Descend into containers only; scalars end the walk. Objects contribute
    # their (possibly placeholder) key names; arrays share one element segment.
    if isinstance(value, dict):
        mapping = cast("dict[object, object]", value)
        # Visit each member under its rendered key path.
        for key, member in mapping.items():
            yield from _walk(member, f"{path}.{_render_key(key)}")
    elif isinstance(value, list):
        elements = cast("list[object]", value)
        # Visit each element under the shared element path.
        for element in elements:
            yield from _walk(element, f"{path}[]")


def build_shape_report(value: object) -> list[dict[str, str]]:
    """Return the value-free shape report of a decoded payload.

    Args:
        value: A decoded JSON value.

    Returns:
        list[dict[str, str]]: At most 200 ``{"path", "type"}`` entries, each
        ``(path, type)`` pair once, in first-seen depth-first order.
    """
    seen: set[tuple[str, str]] = set()
    report: list[dict[str, str]] = []
    # Collect distinct pairs until the cap is reached; later pairs are dropped.
    for path, type_name in _walk(value, ROOT_PATH):
        if (path, type_name) in seen:
            continue
        seen.add((path, type_name))
        report.append({"path": path, "type": type_name})
        if len(report) >= SHAPE_REPORT_CAP:
            break
    return report
