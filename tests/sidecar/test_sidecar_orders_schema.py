"""Schema tests of the ``orders_`` definitions in ``common.schema.json``.

Each amount property of the orders payload definitions must reference the shared
``decimal`` pattern (or its nullable wrapper), so a property declared as a plain
string, which would accept exponent text, fails its case.
"""

from __future__ import annotations

from typing import Any, cast

import pytest
from sidecar_harness import CONTRACT_ROOT, read_json

DECIMAL = {"$ref": "#/$defs/decimal"}
DECIMAL_OR_NULL = {"$ref": "#/$defs/decimal_or_null"}

# Each case: the definition, the path of row properties inside it (empty for the
# definition's own properties), the amount property, and its expected reference.
AMOUNT_CASES: list[tuple[str, tuple[str, ...], str, dict[str, str]]] = [
    ("orders_order_summary", (), "total", DECIMAL_OR_NULL),
    # The six nullable order-level amounts of the detail.
    *[
        ("orders_order_detail", (), name, DECIMAL_OR_NULL)
        for name in ("total", "subtotal", "tax", "shipping", "fees", "discounts")
    ],
    ("orders_order_detail", ("items",), "quantity", DECIMAL),
    # The three nullable amounts of an item row.
    *[
        ("orders_order_detail", ("items",), name, DECIMAL_OR_NULL)
        for name in ("unit_price", "line_total", "item_tax")
    ],
    ("orders_order_detail", ("charges",), "amount", DECIMAL),
    ("orders_order_detail", ("refunds",), "amount", DECIMAL),
    ("orders_match_row", (), "transaction_amount", DECIMAL),
    ("orders_review_row", (), "expected_amount", DECIMAL),
    ("orders_candidate_transaction", (), "amount", DECIMAL),
]


def common_defs() -> dict[str, Any]:
    """Return the ``$defs`` object of ``common.schema.json``."""
    schema = cast("dict[str, Any]", read_json(CONTRACT_ROOT / "common.schema.json"))
    return cast("dict[str, Any]", schema["$defs"])


def properties_of(definition: dict[str, Any], rows: tuple[str, ...]) -> dict[str, Any]:
    """Return the properties of ``definition``, or of the array rows named by ``rows``.

    Args:
        definition: An object schema with ``properties``.
        rows: Names of array properties to descend into, outermost first.

    Returns:
        dict[str, Any]: The ``properties`` object reached.
    """
    current = definition
    # Descend through each named array property into its row object schema.
    for name in rows:
        current = cast("dict[str, Any]", current["properties"][name]["items"])
    return cast("dict[str, Any]", current["properties"])


@pytest.mark.parametrize(
    ("definition", "rows", "name", "expected"),
    AMOUNT_CASES,
    # Each case id is the dotted path of the amount property.
    ids=[".".join((d, *r, n)) for d, r, n, _ in AMOUNT_CASES],
)
def test_orders_amount_fields_reference_decimal(
    definition: str, rows: tuple[str, ...], name: str, expected: dict[str, str]
) -> None:
    """Each orders amount property references ``decimal`` or ``decimal_or_null``."""
    # Arrange
    defs = common_defs()

    # Act
    schema = properties_of(cast("dict[str, Any]", defs[definition]), rows)[name]

    # Assert
    assert schema == expected


def test_decimal_or_null_wraps_decimal() -> None:
    """``decimal_or_null`` is exactly ``oneOf`` the decimal reference and null."""
    # Arrange
    defs = common_defs()

    # Act
    wrapper = defs["decimal_or_null"]

    # Assert
    assert wrapper == {"oneOf": [{"$ref": "#/$defs/decimal"}, {"type": "null"}]}
