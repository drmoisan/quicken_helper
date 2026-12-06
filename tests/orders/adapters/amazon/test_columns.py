"""Tests of ``quicken_helper.orders.adapters.amazon.columns``."""

from __future__ import annotations

import pytest

from quicken_helper.orders.adapters.amazon.columns import (
    REQUIRED_COLUMNS,
    FileKind,
    classify_csv,
    normalize_header,
    validate_order_history_header,
)
from quicken_helper.orders.adapters.amazon.errors import ExportHeaderError

FILE_NAME = "Retail.OrderHistory.1/Retail.OrderHistory.1.csv"


def _with(*replacements: tuple[str, str]) -> list[str]:
    """Return the required header with some names replaced.

    Args:
        *replacements: Pairs of a required name and its replacement.

    Returns:
        The header list.
    """
    mapping = dict(replacements)
    return [mapping.get(name, name) for name in REQUIRED_COLUMNS]


def test_full_header_validates_with_identity_column_map() -> None:
    """The exact required set maps every column to itself with no extras."""
    # Act
    check = validate_order_history_header(REQUIRED_COLUMNS, file_name=FILE_NAME)

    # Assert
    assert dict(check.columns) == {name: name for name in REQUIRED_COLUMNS}
    assert check.unrecognized_columns == ()


def test_missing_column_raises_header_error_naming_file_and_column() -> None:
    """A header without ``Currency`` raises an error naming file and column."""
    # Arrange
    header = [name for name in REQUIRED_COLUMNS if name != "Currency"]

    # Act
    with pytest.raises(ExportHeaderError) as caught:
        validate_order_history_header(header, file_name=FILE_NAME)

    # Assert
    assert caught.value.missing_columns == ("Currency",)
    assert caught.value.file_name == FILE_NAME
    assert FILE_NAME in caught.value.detail


def test_aliases_satisfy_their_required_columns() -> None:
    """``Original Quantity`` and ``Total Amount`` stand for their canonical names."""
    # Arrange
    header = _with(("Quantity", "Original Quantity"), ("Total Owed", "Total Amount"))

    # Act
    check = validate_order_history_header(header, file_name=FILE_NAME)

    # Assert
    assert check.columns["Quantity"] == "Original Quantity"
    assert check.columns["Total Owed"] == "Total Amount"
    assert check.unrecognized_columns == ()


def test_canonical_name_wins_over_its_alias() -> None:
    """When both names are present the canonical header is used."""
    # Arrange
    header = ["Original Quantity", *REQUIRED_COLUMNS]

    # Act
    check = validate_order_history_header(header, file_name=FILE_NAME)

    # Assert
    assert check.columns["Quantity"] == "Quantity"


def test_extra_unknown_columns_alone_are_reported_not_raised() -> None:
    """Unknown extras with every required column return ``unrecognized_columns``."""
    # Arrange
    header = [*REQUIRED_COLUMNS, "Shipping Address", "Colour", "Colour", "", "Size"]

    # Act
    check = validate_order_history_header(header, file_name=FILE_NAME)

    # Assert: known-optional and blank headers are not listed; duplicates once.
    assert check.unrecognized_columns == ("Colour", "Size")


def test_combined_difference_is_reported_in_one_message() -> None:
    """Every missing column and every unexpected header appear in one error."""
    # Arrange
    header = [name for name in REQUIRED_COLUMNS if name not in ("ASIN", "Website")] + [
        "Colour",
        "Billing Address",
    ]

    # Act
    with pytest.raises(ExportHeaderError) as caught:
        validate_order_history_header(header, file_name=FILE_NAME)

    # Assert
    assert caught.value.missing_columns == ("ASIN", "Website")
    assert caught.value.unexpected_columns == ("Colour",)
    assert "missing columns: ASIN, Website" in caught.value.detail
    assert "unexpected columns: Colour" in caught.value.detail


def test_byte_order_mark_and_whitespace_are_removed_from_headers() -> None:
    """A BOM and padding on header names do not break validation."""
    # Arrange
    header = list(REQUIRED_COLUMNS)
    header[0] = "﻿ Order ID "
    header[5] = " Unit Price\t"

    # Act
    normalized = normalize_header(header)
    check = validate_order_history_header(header, file_name=FILE_NAME)

    # Assert
    assert normalized[0] == "Order ID"
    assert normalized[5] == "Unit Price"
    assert check.columns["Order ID"] == "Order ID"


def test_comparison_is_case_sensitive() -> None:
    """A header that differs only in case does not satisfy a required column."""
    # Arrange
    header = _with(("Currency", "currency"))

    # Act
    with pytest.raises(ExportHeaderError) as caught:
        validate_order_history_header(header, file_name=FILE_NAME)

    # Assert
    assert caught.value.missing_columns == ("Currency",)
    assert caught.value.unexpected_columns == ("currency",)


@pytest.mark.parametrize(
    ("header", "file_name", "expected"),
    [
        (list(REQUIRED_COLUMNS), "any/Name.csv", FileKind.ORDER_HISTORY),
        (
            _with(("Quantity", "Original Quantity")),
            "Bestellungen.csv",
            FileKind.ORDER_HISTORY,
        ),
        (
            ["Order ID", "Refund Amount", "Refund Date"],
            "Refunds.csv",
            FileKind.REFUND,
        ),
        (["Order ID", "Amount Refunded"], "x.csv", FileKind.REFUND),
        (
            ["Order ID", "ASIN", "Return Reason Code"],
            "Returns.csv",
            FileKind.RETURN_REQUEST,
        ),
        (["Order ID", "Title", "Reason"], "r.csv", FileKind.RETURN_REQUEST),
        (
            ["Order ID", "Digital Order Item ID", "Order Date", "Price"],
            "Digital.csv",
            FileKind.DIGITAL,
        ),
        (["Order ID", "Return Reason"], "r.csv", FileKind.UNKNOWN),
        (["Date Added", "ASIN", "Quantity"], "Cart History.csv", FileKind.UNKNOWN),
        ([], "empty.csv", FileKind.UNKNOWN),
    ],
)
def test_each_classification(
    header: list[str], file_name: str, expected: FileKind
) -> None:
    """Each header signature classifies its file kind regardless of file name."""
    # Act
    kind = classify_csv(header, file_name=file_name)

    # Assert
    assert kind is expected


def test_order_history_prefix_is_only_a_tiebreaker() -> None:
    """A sparse header with ``Order ID`` is order history only under the prefix."""
    # Arrange
    header = ["Order ID", "Order Date", "Currency"]

    # Act
    with_prefix = classify_csv(
        header, file_name="Export\\Retail.OrderHistory.2\\Retail.OrderHistory.2.csv"
    )
    without_prefix = classify_csv(header, file_name="Other.csv")

    # Assert
    assert with_prefix is FileKind.ORDER_HISTORY
    assert without_prefix is FileKind.UNKNOWN


def test_prefix_does_not_override_a_signature() -> None:
    """A refund header under the order-history prefix is still a refund file."""
    # Act
    kind = classify_csv(
        ["Order ID", "Refund Amount"], file_name="Retail.OrderHistory.9.csv"
    )

    # Assert
    assert kind is FileKind.REFUND


def test_prefix_without_order_id_is_unknown() -> None:
    """The prefix alone does not classify a header that lacks ``Order ID``."""
    # Act
    kind = classify_csv(["Colour"], file_name="Retail.OrderHistory.1.csv")

    # Assert
    assert kind is FileKind.UNKNOWN
