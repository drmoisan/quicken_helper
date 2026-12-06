"""Tests of the shape error and key-path helpers (spec rules P1 and P2)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from quicken_helper.orders.adapters import shape_errors, strict_readers
from quicken_helper.orders.adapters.shape_errors import (
    UnknownShapeError,
    index_path,
    json_type_name,
    key_path,
)


def test_error_carries_path_expected_and_found_type() -> None:
    """The error message and attributes hold the path and type names only."""
    # Arrange / Act
    error = UnknownShapeError("$.orders[0].total", "decimal", "string")

    # Assert
    assert str(error) == "$.orders[0].total: expected decimal, found string"
    assert (error.path, error.expected, error.found_type) == (
        "$.orders[0].total",
        "decimal",
        "string",
    )
    assert isinstance(error, ValueError)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "null"),
        (True, "boolean"),
        (3, "number"),
        (Decimal("6.35"), "number"),
        ("SYN-ORDER-0001", "string"),
        ([], "array"),
        ({}, "object"),
        (object(), "unknown"),
    ],
)
def test_json_type_name_of_each_decoded_type(value: object, expected: str) -> None:
    """Each decoded Python type maps to its JSON type name; bool is not a number."""
    # Arrange / Act
    name = json_type_name(value)

    # Assert
    assert name == expected


def test_key_and_index_paths_compose() -> None:
    """Key and index paths nest from the root path."""
    # Arrange / Act
    path = key_path(index_path(key_path(shape_errors.ROOT_PATH, "orders"), 2), "id")

    # Assert
    assert path == "$.orders[2].id"


def test_strict_readers_re_exports_the_same_objects() -> None:
    """``strict_readers`` re-exports every name, so both import paths agree."""
    # Arrange
    names = shape_errors.__all__

    # Act: collect every exported name whose two module attributes differ.
    mismatched = [
        name
        for name in names
        if getattr(strict_readers, name) is not getattr(shape_errors, name)
    ]

    # Assert
    assert mismatched == []
    assert set(names) <= set(strict_readers.__all__)
