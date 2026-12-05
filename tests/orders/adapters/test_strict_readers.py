"""Tests of the strict payload readers (spec rules P1 and P2)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.orders.adapters.strict_readers import (
    UnknownShapeError,
    as_mapping,
    decode_json,
    extract_embedded_json,
    index_path,
    json_type_name,
    optional_date,
    optional_decimal,
    optional_list,
    optional_str,
    require_date,
    require_decimal,
    require_enum,
    require_list,
    require_mapping,
    require_str,
)

MARKER = '<script id="synthetic-data" type="application/json">'
STATUSES = frozenset({"delivered", "shipped"})


def order_object(text: str) -> Mapping[str, object]:
    """Decode a synthetic JSON object for the reader tests."""
    return as_mapping(decode_json(text), "$")


def read_nested_id(payload: Mapping[str, object]) -> object:
    """Read the required ``id`` of the required ``order`` object."""
    return require_str(require_mapping(payload, "order", "$"), "id", "$.order")


def read_id(payload: Mapping[str, object]) -> object:
    """Read the required string ``id``."""
    return require_str(payload, "id", "$")


def read_total(payload: Mapping[str, object]) -> object:
    """Read the required amount ``total``."""
    return require_decimal(payload, "total", "$")


def read_status(payload: Mapping[str, object]) -> object:
    """Read the required enumerated ``status``."""
    return require_enum(payload, "status", "$", STATUSES)


def read_date(payload: Mapping[str, object]) -> object:
    """Read the required date ``date``."""
    return require_date(payload, "date", "$")


def read_items(payload: Mapping[str, object]) -> object:
    """Read the required array ``items``."""
    return require_list(payload, "items", "$")


def read_order(payload: Mapping[str, object]) -> object:
    """Read the required object ``order``."""
    return require_mapping(payload, "order", "$")


# Each violation case names the reader that meets the violation.
READERS: dict[str, Callable[[Mapping[str, object]], object]] = {
    "nested_id": read_nested_id,
    "id": read_id,
    "total": read_total,
    "status": read_status,
    "date": read_date,
    "items": read_items,
    "order": read_order,
}


def test_json_number_decodes_to_decimal_of_its_text() -> None:
    """A JSON number with a fraction decodes to ``Decimal`` of its literal text."""
    # Arrange
    payload = order_object('{"total": 6.35, "count": 2, "tiny": 0.10}')

    # Act
    total = require_decimal(payload, "total", "$")
    count = require_decimal(payload, "count", "$")
    tiny = require_decimal(payload, "tiny", "$")

    # Assert
    assert isinstance(payload["total"], Decimal)
    assert total == Decimal("6.35")
    assert str(tiny) == "0.10"
    assert count == Decimal("2")


@pytest.mark.parametrize(
    ("text", "read", "path", "expected", "found"),
    [
        ('{"order": {}}', "nested_id", "$.order.id", "present", "missing"),
        ('{"id": 7}', "id", "$.id", "string", "number"),
        ('{"total": NaN}', "total", "$.total", "finite decimal", "number"),
        ('{"total": Infinity}', "total", "$.total", "finite decimal", "number"),
        ('{"total": "six"}', "total", "$.total", "decimal", "string"),
        ('{"total": true}', "total", "$.total", "decimal", "boolean"),
        ('{"total": [1]}', "total", "$.total", "decimal", "array"),
        ('{"status": "lost"}', "status", "$.status", "enumerated value", "string"),
        ('{"date": "2026-02-30"}', "date", "$.date", "date", "string"),
        ('{"date": "not a date at all"}', "date", "$.date", "date", "string"),
        ('{"items": {}}', "items", "$.items", "array", "object"),
        ('{"order": []}', "order", "$.order", "object", "array"),
    ],
    ids=[
        "missing-key",
        "wrong-type",
        "nan-amount",
        "infinite-amount",
        "non-decimal-text",
        "boolean-amount",
        "array-amount",
        "unknown-enum",
        "invalid-calendar-date",
        "unparseable-date",
        "object-for-array",
        "array-for-object",
    ],
)
def test_each_violation_raises_unknown_shape(
    text: str,
    read: str,
    path: str,
    expected: str,
    found: str,
) -> None:
    """Each P2 violation raises ``UnknownShapeError`` with path and types."""
    # Arrange
    payload = order_object(text)

    # Act
    with pytest.raises(UnknownShapeError) as raised:
        READERS[read](payload)

    # Assert
    assert raised.value.path == path
    assert raised.value.expected == expected
    assert raised.value.found_type == found


def test_violation_message_holds_no_value() -> None:
    """The error message names types only, never the offending value."""
    # Arrange
    payload = order_object('{"status": "synthetic-secret-status"}')

    # Act
    with pytest.raises(UnknownShapeError) as raised:
        require_enum(payload, "status", "$", STATUSES)

    # Assert
    assert "synthetic-secret-status" not in str(raised.value)


def test_extra_keys_are_ignored() -> None:
    """Keys that no reader asks for raise nothing."""
    # Arrange
    payload = order_object(
        '{"id": "SYN-ORDER-0001", "date": "2026-01-15", "status": "shipped",'
        ' "total": "6.35", "items": [], "unexpected": {"nested": 1}}'
    )

    # Act
    values = (
        require_str(payload, "id", "$"),
        require_date(payload, "date", "$"),
        require_enum(payload, "status", "$", STATUSES),
        require_decimal(payload, "total", "$"),
        require_list(payload, "items", "$"),
    )

    # Assert
    assert values == (
        "SYN-ORDER-0001",
        date(2026, 1, 15),
        "shipped",
        Decimal("6.35"),
        [],
    )


def test_date_time_text_gives_its_date() -> None:
    """An ISO date-time is read as its calendar date."""
    # Arrange
    payload = order_object('{"placed": "2026-01-15T10:30:00Z"}')

    # Act
    placed = require_date(payload, "placed", "$")

    # Assert
    assert placed == date(2026, 1, 15)


def test_optional_readers_return_none_for_absent_or_null() -> None:
    """Optional readers return ``None`` for an absent key and for null."""
    # Arrange
    payload = order_object('{"tip": null}')

    # Act
    results = (
        optional_decimal(payload, "tip", "$"),
        optional_decimal(payload, "fee", "$"),
        optional_str(payload, "note", "$"),
        optional_date(payload, "shipped", "$"),
        optional_list(payload, "payments", "$"),
    )

    # Assert
    assert results == (None, None, None, None, None)


def test_optional_readers_return_present_values_and_reject_wrong_types() -> None:
    """Optional readers return present values and still check their type."""
    # Arrange
    payload = order_object(
        '{"tip": 1.50, "note": "synthetic", "shipped": "2026-01-16",'
        ' "payments": [1], "bad": 3}'
    )

    # Act
    tip = optional_decimal(payload, "tip", "$")
    note = optional_str(payload, "note", "$")
    shipped = optional_date(payload, "shipped", "$")
    payments = optional_list(payload, "payments", "$")
    with pytest.raises(UnknownShapeError) as raised:
        optional_str(payload, "bad", "$")

    # Assert
    assert (tip, note, shipped, payments) == (
        Decimal("1.50"),
        "synthetic",
        date(2026, 1, 16),
        [1],
    )
    assert raised.value.path == "$.bad"


def test_embedded_json_single_block_is_decoded() -> None:
    """One embedded block after the marker is decoded with Decimal amounts."""
    # Arrange
    html = f'<html><body>{MARKER}{{"total": 6.35}}</script></body></html>'

    # Act
    decoded = as_mapping(extract_embedded_json(html, MARKER), "$")

    # Assert
    assert decoded == {"total": Decimal("6.35")}


@pytest.mark.parametrize(
    ("html", "found"),
    [
        ("<html><body>no block</body></html>", "none"),
        (f"{MARKER}{{}}</script>{MARKER}{{}}</script>", "several"),
        (f"{MARKER}{{}}", "unclosed"),
        (f"{MARKER}{{not json</script>", "invalid"),
    ],
    ids=["zero-blocks", "several-blocks", "unclosed-block", "invalid-json"],
)
def test_embedded_json_zero_or_several_blocks_raise(html: str, found: str) -> None:
    """Zero, several, unclosed, or invalid embedded blocks raise at the root."""
    # Arrange / Act
    with pytest.raises(UnknownShapeError) as raised:
        extract_embedded_json(html, MARKER)

    # Assert
    assert raised.value.path == "$"
    assert raised.value.found_type == found


def test_json_type_names_and_index_path() -> None:
    """Type names follow JSON, and element paths use brackets."""
    # Arrange
    values: list[object] = [None, True, 1, Decimal("1.5"), "s", [], {}, object()]

    # Act
    names = [json_type_name(value) for value in values]

    # Assert
    assert names == [
        "null",
        "boolean",
        "number",
        "number",
        "string",
        "array",
        "object",
        "unknown",
    ]
    assert index_path("$.items", 2) == "$.items[2]"


def test_as_mapping_rejects_non_object() -> None:
    """``as_mapping`` raises for an array element that is not an object."""
    # Arrange / Act
    with pytest.raises(UnknownShapeError) as raised:
        as_mapping("text", "$.items[0]")

    # Assert
    assert (raised.value.path, raised.value.found_type) == ("$.items[0]", "string")
