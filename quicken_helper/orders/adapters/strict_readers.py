"""Strict readers of decoded retailer payloads (spec rules P1 and P2).

A retailer payload is decoded with ``decode_json`` (every JSON number with a
fraction becomes a ``Decimal`` of its literal text) and then read through the
``require_*`` and ``optional_*`` functions. A missing required key, a wrong
JSON type, a non-finite or non-decimal amount, an unknown enumerated value, or
an unparseable date raises ``UnknownShapeError`` with the key path, the
expected type, and the JSON type that was found. Keys that no reader asks for
are ignored, so a payload may carry extra keys.

The error carries type names only, never a value read from the payload. The
error class and the key-path helpers are defined in ``shape_errors`` and
re-exported here, so callers import every reader name from this module.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from datetime import date, datetime
from decimal import Decimal
from typing import cast

from quicken_helper.orders.adapters.shape_errors import (
    MISSING,
    ROOT_PATH,
    UnknownShapeError,
    index_path,
    json_type_name,
    key_path,
)

__all__ = [
    "MISSING",
    "ROOT_PATH",
    "UnknownShapeError",
    "as_mapping",
    "decode_json",
    "extract_embedded_json",
    "index_path",
    "json_type_name",
    "key_path",
    "optional_date",
    "optional_decimal",
    "optional_list",
    "optional_str",
    "require_date",
    "require_decimal",
    "require_enum",
    "require_list",
    "require_mapping",
    "require_str",
]

# A decimal amount given as JSON text: optional sign, digits, optional fraction.
_DECIMAL_TEXT = re.compile(r"-?\d+(\.\d+)?")
# The closing tag that ends an embedded JSON block after its marker.
_SCRIPT_END = "</script>"


def _decode_constant(name: str) -> Decimal:
    """Decode the JSON constants ``NaN``, ``Infinity``, and ``-Infinity``.

    They decode to non-finite ``Decimal`` values, which ``require_decimal``
    rejects, so no ``float`` is ever produced.

    Args:
        name: The constant name.

    Returns:
        Decimal: The non-finite value.
    """
    return Decimal(name)


def decode_json(text: str) -> object:
    """Decode JSON text with every fractional number as a ``Decimal``.

    Args:
        text: The JSON text.

    Returns:
        object: The decoded value (dicts, lists, str, int, Decimal, bool, None).

    Raises:
        UnknownShapeError: When the text is not valid JSON.
    """
    try:
        return json.loads(text, parse_float=Decimal, parse_constant=_decode_constant)
    except json.JSONDecodeError as error:
        raise UnknownShapeError(ROOT_PATH, "json", "invalid") from error


def extract_embedded_json(html: str, marker: str) -> object:
    """Decode the single JSON block that follows ``marker`` in an HTML page.

    The block runs from the end of the marker to the next ``</script>``.

    Args:
        html: The page text.
        marker: The fixed text that opens the block.

    Returns:
        object: The decoded block.

    Raises:
        UnknownShapeError: When the marker occurs zero times or several times,
            when the block is not closed, or when the block is not valid JSON.
    """
    count = html.count(marker)
    # Exactly one block is accepted; zero or several is an unknown page shape.
    if count != 1:
        found = "none" if count == 0 else "several"
        raise UnknownShapeError(ROOT_PATH, "one embedded json block", found)
    start = html.index(marker) + len(marker)
    end = html.find(_SCRIPT_END, start)
    if end < 0:
        raise UnknownShapeError(ROOT_PATH, "closed embedded json block", "unclosed")
    return decode_json(html[start:end])


def as_mapping(value: object, path: str) -> Mapping[str, object]:
    """Return a decoded value as an object, or raise.

    Args:
        value: The decoded value.
        path: Its key path.

    Returns:
        Mapping[str, object]: The object.

    Raises:
        UnknownShapeError: When the value is not a JSON object.
    """
    if not isinstance(value, dict):
        raise UnknownShapeError(path, "object", json_type_name(value))
    decoded = cast("dict[object, object]", value)
    # json.loads builds dicts with str keys; copy them with an explicit str type.
    return {str(key): item for key, item in decoded.items()}


def _present(container: Mapping[str, object], key: str, path: str) -> object:
    """Return the value of a required key, or raise when it is absent.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.

    Returns:
        object: The value.

    Raises:
        UnknownShapeError: When the key is absent.
    """
    if key not in container:
        raise UnknownShapeError(key_path(path, key), "present", MISSING)
    return container[key]


def _optional(container: Mapping[str, object], key: str) -> object:
    """Return the value of an optional key; absent and null both give ``None``.

    Args:
        container: The enclosing object.
        key: The key name.

    Returns:
        object: The value, or ``None``.
    """
    return container.get(key)


def _to_str(value: object, path: str) -> str:
    """Return a value as a string, or raise.

    Args:
        value: The decoded value.
        path: Its key path.

    Returns:
        str: The string.

    Raises:
        UnknownShapeError: When the value is not a JSON string.
    """
    if not isinstance(value, str):
        raise UnknownShapeError(path, "string", json_type_name(value))
    return value


def _to_decimal(value: object, path: str) -> Decimal:
    """Return a value as a finite ``Decimal``, or raise.

    A JSON number (integer or fraction) and a string of decimal text are
    accepted; the result is exact.

    Args:
        value: The decoded value.
        path: Its key path.

    Returns:
        Decimal: The finite amount.

    Raises:
        UnknownShapeError: For a non-number, a non-decimal string, or a
            non-finite number.
    """
    # Route by decoded type: integers and Decimals are exact numbers; a string
    # must hold decimal text; everything else (bool included) is a wrong type.
    if isinstance(value, bool):
        raise UnknownShapeError(path, "decimal", "boolean")
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise UnknownShapeError(path, "finite decimal", "number")
        return value
    if isinstance(value, str):
        # The pattern admits only plain decimal text, so the conversion is exact.
        if _DECIMAL_TEXT.fullmatch(value) is None:
            raise UnknownShapeError(path, "decimal", "string")
        return Decimal(value)
    raise UnknownShapeError(path, "decimal", json_type_name(value))


def _to_date(value: object, path: str) -> date:
    """Return a value as a calendar date, or raise.

    Accepts an ISO 8601 date (``YYYY-MM-DD``) or an ISO 8601 date-time, whose
    date part is used.

    Args:
        value: The decoded value.
        path: Its key path.

    Returns:
        date: The date.

    Raises:
        UnknownShapeError: For a non-string or an unparseable date.
    """
    text = _to_str(value, path)
    try:
        # A bare date has ten characters; a longer text is a date-time.
        if len(text) == len("YYYY-MM-DD"):
            return date.fromisoformat(text)
        return datetime.fromisoformat(text).date()
    except ValueError as error:
        raise UnknownShapeError(path, "date", "string") from error


def _to_list(value: object, path: str) -> list[object]:
    """Return a value as a list, or raise.

    Args:
        value: The decoded value.
        path: Its key path.

    Returns:
        list[object]: The array elements.

    Raises:
        UnknownShapeError: When the value is not a JSON array.
    """
    if not isinstance(value, list):
        raise UnknownShapeError(path, "array", json_type_name(value))
    return list(cast("list[object]", value))


def require_mapping(
    container: Mapping[str, object], key: str, path: str
) -> Mapping[str, object]:
    """Return the object under a required key.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.

    Returns:
        Mapping[str, object]: The object.

    Raises:
        UnknownShapeError: When the key is absent or not an object.
    """
    return as_mapping(_present(container, key, path), key_path(path, key))


def require_list(container: Mapping[str, object], key: str, path: str) -> list[object]:
    """Return the array under a required key.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.

    Returns:
        list[object]: The array elements.

    Raises:
        UnknownShapeError: When the key is absent or not an array.
    """
    return _to_list(_present(container, key, path), key_path(path, key))


def require_str(container: Mapping[str, object], key: str, path: str) -> str:
    """Return the string under a required key.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.

    Returns:
        str: The string.

    Raises:
        UnknownShapeError: When the key is absent or not a string.
    """
    return _to_str(_present(container, key, path), key_path(path, key))


def require_decimal(container: Mapping[str, object], key: str, path: str) -> Decimal:
    """Return the finite amount under a required key.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.

    Returns:
        Decimal: The amount.

    Raises:
        UnknownShapeError: When the key is absent or not a finite decimal.
    """
    return _to_decimal(_present(container, key, path), key_path(path, key))


def require_date(container: Mapping[str, object], key: str, path: str) -> date:
    """Return the date under a required key.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.

    Returns:
        date: The date.

    Raises:
        UnknownShapeError: When the key is absent or not a parseable date.
    """
    return _to_date(_present(container, key, path), key_path(path, key))


def require_enum(
    container: Mapping[str, object],
    key: str,
    path: str,
    allowed: frozenset[str],
) -> str:
    """Return the enumerated string under a required key.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.
        allowed: The accepted values.

    Returns:
        str: The value, one of ``allowed``.

    Raises:
        UnknownShapeError: When the key is absent, not a string, or not one
            of ``allowed`` (the value itself is not reported).
    """
    value = require_str(container, key, path)
    if value not in allowed:
        raise UnknownShapeError(key_path(path, key), "enumerated value", "string")
    return value


def optional_str(container: Mapping[str, object], key: str, path: str) -> str | None:
    """Return the string under an optional key, or ``None``.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.

    Returns:
        str | None: The string; ``None`` when absent or null.

    Raises:
        UnknownShapeError: When the value is present and not a string.
    """
    value = _optional(container, key)
    return None if value is None else _to_str(value, key_path(path, key))


def optional_decimal(
    container: Mapping[str, object], key: str, path: str
) -> Decimal | None:
    """Return the amount under an optional key, or ``None``.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.

    Returns:
        Decimal | None: The amount; ``None`` when absent or null.

    Raises:
        UnknownShapeError: When the value is present and not a finite decimal.
    """
    value = _optional(container, key)
    return None if value is None else _to_decimal(value, key_path(path, key))


def optional_date(container: Mapping[str, object], key: str, path: str) -> date | None:
    """Return the date under an optional key, or ``None``.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.

    Returns:
        date | None: The date; ``None`` when absent or null.

    Raises:
        UnknownShapeError: When the value is present and not a parseable date.
    """
    value = _optional(container, key)
    return None if value is None else _to_date(value, key_path(path, key))


def optional_list(
    container: Mapping[str, object], key: str, path: str
) -> list[object] | None:
    """Return the array under an optional key, or ``None``.

    Args:
        container: The enclosing object.
        key: The key name.
        path: Path of the enclosing object.

    Returns:
        list[object] | None: The elements; ``None`` when absent or null.

    Raises:
        UnknownShapeError: When the value is present and not an array.
    """
    value = _optional(container, key)
    return None if value is None else _to_list(value, key_path(path, key))
