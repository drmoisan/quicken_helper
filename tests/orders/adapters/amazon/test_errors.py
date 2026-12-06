"""Tests of ``quicken_helper.orders.adapters.amazon.errors``."""

from __future__ import annotations

import pytest

from quicken_helper.orders.adapter import OrderSourceError
from quicken_helper.orders.adapters.amazon.errors import (
    AmazonExportError,
    ExportHeaderError,
    ExportLayoutError,
    ExportOrderError,
    ExportValueError,
)

FILE_NAME = "Retail.OrderHistory.1/Retail.OrderHistory.1.csv"


def _every_error() -> list[AmazonExportError]:
    """Return one instance of every export error type.

    Returns:
        The base error and its four subclasses, each with synthetic arguments.
    """
    return [
        AmazonExportError("the export cannot be read"),
        ExportLayoutError("the archive is corrupt", file_name="export.zip"),
        ExportHeaderError(
            file_name=FILE_NAME,
            missing_columns=["Currency"],
            unexpected_columns=["Colour"],
        ),
        ExportValueError(file_name=FILE_NAME, column="Unit Price", row_number=4),
        ExportOrderError(file_name=FILE_NAME, row_number=2, check="positivity"),
    ]


def test_amazon_export_error_is_order_source_error() -> None:
    """Every export error type is an ``OrderSourceError`` with a non-empty detail."""
    # Arrange
    errors = _every_error()

    # Act / Assert: check each instance against the adapter error contract.
    for error in errors:
        assert isinstance(error, OrderSourceError), type(error).__name__
        assert error.detail.strip(), type(error).__name__
        assert str(error) == error.detail


def test_export_value_error_locates_the_cell() -> None:
    """A value error names the file, column, and row in its attributes and text."""
    # Act
    error = ExportValueError(file_name=FILE_NAME, column="Quantity", row_number=7)

    # Assert
    assert (error.file_name, error.column, error.row_number) == (
        FILE_NAME,
        "Quantity",
        7,
    )
    assert FILE_NAME in error.detail
    assert "'Quantity'" in error.detail
    assert "row 7" in error.detail


def test_export_order_error_names_the_check() -> None:
    """An order error carries the file, the first row, and the check name."""
    # Act
    error = ExportOrderError(file_name=FILE_NAME, row_number=3, check="refund_item")

    # Assert
    assert (error.file_name, error.row_number, error.check) == (
        FILE_NAME,
        3,
        "refund_item",
    )
    assert "row 3" in error.detail
    assert "'refund_item'" in error.detail


def test_export_header_error_lists_every_difference() -> None:
    """A header error lists the missing and unexpected columns in one message."""
    # Act
    error = ExportHeaderError(
        file_name=FILE_NAME,
        missing_columns=["Currency", "Website"],
        unexpected_columns=["Colour"],
    )

    # Assert
    assert error.missing_columns == ("Currency", "Website")
    assert error.unexpected_columns == ("Colour",)
    assert "missing columns: Currency, Website" in error.detail
    assert "unexpected columns: Colour" in error.detail


def test_export_header_error_states_none_for_an_empty_list() -> None:
    """An empty difference list is written as ``none`` in the message."""
    # Act
    error = ExportHeaderError(
        file_name=FILE_NAME, missing_columns=["Currency"], unexpected_columns=[]
    )

    # Assert
    assert "unexpected columns: none" in error.detail


@pytest.mark.parametrize("error_type", [ExportLayoutError, AmazonExportError])
def test_whole_export_error_has_no_file_name_by_default(
    error_type: type[AmazonExportError],
) -> None:
    """An error about the whole export carries ``None`` as its file name."""
    # Act
    error = error_type("no order-history CSV was found")

    # Assert
    assert error.file_name is None
