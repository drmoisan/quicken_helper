"""Tests of the value-free shape report (spec rule P5)."""

from __future__ import annotations

from quicken_helper.orders.adapters.shape_report import (
    SHAPE_REPORT_CAP,
    build_shape_report,
)
from quicken_helper.orders.adapters.strict_readers import decode_json


def test_report_lists_paths_and_types_without_values() -> None:
    """The report lists each path once with its JSON type and holds no value."""
    # Arrange
    payload = decode_json(
        '{"orders": [{"id": "SYN-ORDER-0001", "total": 6.35, "gift": false},'
        ' {"id": "SYN-ORDER-0002", "total": 9.50, "gift": null}]}'
    )

    # Act
    report = build_shape_report(payload)

    # Assert
    assert report == [
        {"path": "$", "type": "object"},
        {"path": "$.orders", "type": "array"},
        {"path": "$.orders[]", "type": "object"},
        {"path": "$.orders[].id", "type": "string"},
        {"path": "$.orders[].total", "type": "number"},
        {"path": "$.orders[].gift", "type": "boolean"},
        {"path": "$.orders[].gift", "type": "null"},
    ]
    rendered = repr(report)
    assert "SYN-ORDER" not in rendered
    assert "6.35" not in rendered


def test_digit_key_is_rendered_as_placeholder() -> None:
    """A key containing a digit is rendered as ``<key>``."""
    # Arrange
    payload = decode_json('{"byId": {"SYN-0001": {"total": 1.00}}, "v2": 1}')

    # Act
    report = build_shape_report(payload)

    # Assert
    paths = [entry["path"] for entry in report]
    assert paths == ["$", "$.byId", "$.byId.<key>", "$.byId.<key>.total", "$.<key>"]
    assert "SYN-0001" not in repr(report)


def test_report_is_truncated_at_cap() -> None:
    """A payload with more distinct paths than the cap gives exactly the cap."""
    # Arrange
    members = ", ".join(
        f'"key{chr(97 + i % 26)}{chr(97 + i // 26)}": 1' for i in range(300)
    )
    payload = decode_json("{" + members + "}")

    # Act
    report = build_shape_report(payload)

    # Assert
    assert len(report) == SHAPE_REPORT_CAP
    assert report[0] == {"path": "$", "type": "object"}
