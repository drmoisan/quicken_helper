"""Tests of ``quicken_helper.orders.adapters.amazon.parsing``."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given, strategies as st

from quicken_helper.orders.adapters.amazon import parsing
from quicken_helper.orders.adapters.amazon.errors import (
    ExportLayoutError,
    ExportValueError,
)
from quicken_helper.orders.adapters.amazon.parsing import (
    ROW_BATCH_SIZE,
    CellRef,
    is_missing,
    parse_amount,
    parse_quantity,
    parse_timestamp,
    read_rows,
)
from quicken_helper.utilities.progress import (
    CancellationToken,
    OperationCancelledError,
    check_cancelled,
)

FILE_NAME = "Retail.OrderHistory.1.csv"
CELL = CellRef(file_name=FILE_NAME, column="Unit Price", row_number=5)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("10.00", Decimal("10.00")),
        ("0", Decimal("0")),
        ("1,016.38", Decimal("1016.38")),
        ("12,345,678.9", Decimal("12345678.9")),
        ("-18", Decimal("-18")),
        ("'-18'", Decimal("-18")),
        ('"-2.50"', Decimal("-2.50")),
        (" 3.10 ", Decimal("3.10")),
    ],
)
def test_parse_amount_accepted_forms(text: str, expected: Decimal) -> None:
    """Each accepted amount form parses to its exact ``Decimal`` value."""
    # Act
    amount = parse_amount(text, CELL)

    # Assert
    assert amount == expected


def test_parse_amount_returns_none_for_the_sentinel() -> None:
    """The ``Not Available`` sentinel is returned as ``None``."""
    # Act / Assert
    assert parse_amount(" Not Available ", CELL) is None


@pytest.mark.parametrize(
    "text",
    ["", "abc", "$10.00", "1,23.00", "1.2.3", "1e5", "10,00", "'", "NaN", ".5"],
)
def test_parse_amount_rejects_bad_forms_without_the_value(text: str) -> None:
    """A bad amount raises a value error that names the cell, not the value."""
    # Act
    with pytest.raises(ExportValueError) as caught:
        parse_amount(text, CELL)

    # Assert
    assert caught.value.column == "Unit Price"
    assert caught.value.row_number == 5
    assert caught.value.file_name == FILE_NAME
    # A one-character value can occur in the fixed message text by chance, so
    # the absence check applies to longer values only.
    if len(text.strip()) > 1:
        assert text not in caught.value.detail


def test_every_parsed_amount_is_a_decimal() -> None:
    """No accepted form yields a ``float`` or ``int``."""
    # Arrange
    texts = ["10", "10.5", "1,000", "'-3'", "0.00"]

    # Act: parse every form.
    amounts = [parse_amount(text, CELL) for text in texts]

    # Assert
    assert all(type(amount) is Decimal for amount in amounts)


@given(
    st.decimals(
        min_value=Decimal("-1000000000"),
        max_value=Decimal("1000000000"),
        places=2,
        allow_nan=False,
        allow_infinity=False,
    )
)
def test_parse_amount_round_trips_plain_and_grouped(value: Decimal) -> None:
    """Plain and comma-grouped renderings of a value parse back to it exactly."""
    # Arrange
    plain = format(value, "f")
    grouped = format(value, ",f")

    # Act
    parsed_plain = parse_amount(plain, CELL)
    parsed_grouped = parse_amount(grouped, CELL)

    # Assert
    assert parsed_plain == value
    assert parsed_grouped == value
    assert type(parsed_plain) is Decimal
    assert type(parsed_grouped) is Decimal


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2025-03-05T14:22:10Z", date(2025, 3, 5)),
        ("2025-03-05T23:30:00-05:00", date(2025, 3, 6)),
        ("2025-03-05T01:00:00+02:00", date(2025, 3, 4)),
        ("2025-03-05T14:22:10", date(2025, 3, 5)),
        ("2025-03-05", date(2025, 3, 5)),
        ("2025-03-05T14:22:10.123Z", date(2025, 3, 5)),
    ],
)
def test_parse_timestamp_returns_utc_date(text: str, expected: date) -> None:
    """An ISO 8601 value is converted to its UTC calendar date."""
    # Act / Assert
    assert parse_timestamp(text, CELL) == expected


@pytest.mark.parametrize("text", ["Not Available", "", "03/05/2025", "yesterday"])
def test_parse_timestamp_rejects_non_iso_values(text: str) -> None:
    """A non-ISO value raises a value error that names the cell, not the value."""
    # Act
    with pytest.raises(ExportValueError) as caught:
        parse_timestamp(text, CELL)

    # Assert
    assert caught.value.row_number == 5
    if text:
        assert text not in caught.value.detail


@pytest.mark.parametrize(("text", "expected"), [("1", 1), (" 12 ", 12), ("007", 7)])
def test_parse_quantity_accepts_positive_integers(text: str, expected: int) -> None:
    """A positive whole number parses to a ``Decimal`` integer."""
    # Act
    quantity = parse_quantity(text, CELL)

    # Assert
    assert quantity == Decimal(expected)
    assert type(quantity) is Decimal


def test_parse_quantity_rejects_zero_negative_and_fraction() -> None:
    """``0``, ``-1``, and ``1.5`` each raise a value error without the value."""
    # Arrange
    cell = CellRef(file_name=FILE_NAME, column="Quantity", row_number=9)

    # Act / Assert: each rejected form names the file, column, and row only.
    for text in ("0", "-1", "1.5"):
        with pytest.raises(ExportValueError) as caught:
            parse_quantity(text, cell)
        assert caught.value.file_name == FILE_NAME
        assert caught.value.column == "Quantity"
        assert caught.value.row_number == 9
        assert f" {text} " not in f" {caught.value.detail} "


@pytest.mark.parametrize(
    ("text", "expected"),
    [("", True), ("  ", True), ("Not Available", True), ("x", False), ("0", False)],
)
def test_is_missing(text: str, expected: bool) -> None:
    """Empty, blank, and sentinel cells are missing; other text is not."""
    # Act / Assert
    assert is_missing(text) is expected


def test_read_rows_numbers_rows_and_strips_the_file_bom() -> None:
    """The BOM is removed, headers are normalized, and rows are numbered from 2."""
    # Arrange
    data = '﻿Order ID, Unit Price \n111-0000000-0000001,"1,016.38"\nX,2\n'.encode()

    # Act
    table = read_rows(data, file_name=FILE_NAME)

    # Assert
    assert table.file_name == FILE_NAME
    assert table.header == ("Order ID", "Unit Price")
    assert [row.row_number for row in table.rows] == [2, 3]
    assert table.rows[0].values["Unit Price"] == "1,016.38"


def test_read_rows_pads_short_rows_and_drops_extra_cells() -> None:
    """A short row maps missing cells to empty text; extra cells are ignored."""
    # Arrange
    data = b"A,B,C\n1\n1,2,3,4\n"

    # Act
    table = read_rows(data, file_name=FILE_NAME)

    # Assert
    assert dict(table.rows[0].values) == {"A": "1", "B": "", "C": ""}
    assert dict(table.rows[1].values) == {"A": "1", "B": "2", "C": "3"}


def test_read_rows_of_an_empty_entry() -> None:
    """An empty entry has an empty header and no rows."""
    # Act
    table = read_rows(b"", file_name=FILE_NAME)

    # Assert
    assert table.header == ()
    assert table.rows == ()


def test_read_rows_rejects_non_utf8_bytes() -> None:
    """Bytes that are not UTF-8 raise a layout error naming the file."""
    # Act
    with pytest.raises(ExportLayoutError) as caught:
        read_rows(b"A\n\xff\xfe\n", file_name=FILE_NAME)

    # Assert
    assert caught.value.file_name == FILE_NAME


def test_read_rows_rejects_invalid_csv() -> None:
    """A field above the CSV reader limit raises a layout error naming the file."""
    # Arrange: one quoted field longer than the reader's field size limit.
    data = b'A\n"' + b"x" * 200_000 + b'"\n'

    # Act
    with pytest.raises(ExportLayoutError) as caught:
        read_rows(data, file_name=FILE_NAME)

    # Assert
    assert caught.value.file_name == FILE_NAME
    assert "x" * 20 not in caught.value.detail


def _rows_bytes(count: int) -> bytes:
    """Build a one-column CSV with ``count`` data rows.

    Args:
        count: The number of data rows.

    Returns:
        The CSV bytes.
    """
    return ("A\n" + "".join(f"{index}\n" for index in range(count))).encode()


def test_read_rows_checks_cancellation_every_batch() -> None:
    """The callback runs once per row batch; a mid-file cancel stops the read."""
    # Arrange: two and a half batches, a recording callback, and a token that
    # is cancelled while the first batch is read.
    data = _rows_bytes(ROW_BATCH_SIZE * 2 + ROW_BATCH_SIZE // 2)
    recorded: list[int] = []
    token = CancellationToken()
    cancel_calls: list[int] = []

    def cancel_after_first_batch() -> None:
        """Check the token, then cancel it so the next batch observes it."""
        cancel_calls.append(1)
        check_cancelled(token)
        token.cancel()

    # Act
    table = read_rows(
        data, file_name=FILE_NAME, check_cancelled=lambda: recorded.append(1)
    )
    with pytest.raises(OperationCancelledError):
        read_rows(data, file_name=FILE_NAME, check_cancelled=cancel_after_first_batch)

    # Assert: three batches for the full read; the cancelled read stopped at the
    # start of the second batch.
    assert len(table.rows) == ROW_BATCH_SIZE * 2 + ROW_BATCH_SIZE // 2
    assert len(recorded) == 3
    assert len(cancel_calls) == 2


def test_read_rows_batch_size_is_read_from_the_module_constant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Lowering the module constant changes the number of callback calls."""
    # Arrange
    monkeypatch.setattr(parsing, "ROW_BATCH_SIZE", 2)
    recorded: list[int] = []

    # Act
    read_rows(
        _rows_bytes(5), file_name=FILE_NAME, check_cancelled=lambda: recorded.append(1)
    )

    # Assert
    assert len(recorded) == 3
