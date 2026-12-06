"""Pure cell parsing and CSV row reading for the Amazon export.

Every amount is parsed to ``decimal.Decimal``; no value passes through
``float``. A cell that cannot be parsed raises ``ExportValueError`` naming the
file, the column, and the row number, never the cell value.
"""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from types import MappingProxyType

from quicken_helper.orders.adapters.amazon.columns import normalize_header
from quicken_helper.orders.adapters.amazon.errors import (
    ExportLayoutError,
    ExportValueError,
)

__all__ = [
    "NOT_AVAILABLE",
    "ROW_BATCH_SIZE",
    "CellRef",
    "CsvRow",
    "CsvTable",
    "is_missing",
    "parse_amount",
    "parse_quantity",
    "parse_timestamp",
    "read_rows",
]

NOT_AVAILABLE = "Not Available"

# The cancellation callback of ``read_rows`` runs before each batch of this many
# rows, so a cancel request stops a large file within one batch.
ROW_BATCH_SIZE = 500

# A plain decimal (``1016.38``) or a comma-grouped one (``1,016.38``), optionally
# negative; no currency symbol, exponent, or locale decimal comma.
_AMOUNT_PATTERN = re.compile(r"-?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?")
_QUANTITY_PATTERN = re.compile(r"\d+")
_WRAPPING_QUOTES = "'\""


@dataclass(frozen=True)
class CellRef:
    """The location of one cell, used to raise a value error without its value.

    Attributes:
        file_name: The export entry holding the cell.
        column: The column name of the cell.
        row_number: The spreadsheet row number (the header is row 1).
    """

    file_name: str
    column: str
    row_number: int

    def error(self) -> ExportValueError:
        """Build the value error for this cell.

        Returns:
            An ``ExportValueError`` naming the file, column, and row.
        """
        return ExportValueError(
            file_name=self.file_name, column=self.column, row_number=self.row_number
        )


@dataclass(frozen=True)
class CsvRow:
    """One data row of a CSV entry.

    Attributes:
        row_number: The spreadsheet row number (the first data row is row 2).
        values: Cell text keyed by normalized header name; a short row maps its
            missing cells to the empty string.
    """

    row_number: int
    values: Mapping[str, str]


@dataclass(frozen=True)
class CsvTable:
    """The header and rows of one CSV entry.

    Attributes:
        file_name: The export entry name.
        header: The normalized header names.
        rows: The data rows in file order.
    """

    file_name: str
    header: tuple[str, ...]
    rows: tuple[CsvRow, ...]


def is_missing(value: str) -> bool:
    """Return whether a cell is empty or holds the ``Not Available`` sentinel.

    Args:
        value: The raw cell text.

    Returns:
        ``True`` for an empty, blank, or sentinel cell.
    """
    text = value.strip()
    return not text or text == NOT_AVAILABLE


def parse_amount(value: str, cell: CellRef) -> Decimal | None:
    """Parse an exported amount exactly.

    Accepted forms: a plain decimal, a comma-grouped decimal (the CSV reader
    already removed the double quotes around it), and a value wrapped in single
    or double quotes such as a quote-wrapped negative discount.

    Args:
        value: The raw cell text.
        cell: The cell location used in the error.

    Returns:
        The amount as a ``Decimal``, or ``None`` for the ``Not Available``
        sentinel, which only callers that accept a missing amount keep.

    Raises:
        ExportValueError: When the text is empty or not an accepted amount form.
    """
    text = value.strip()
    if text == NOT_AVAILABLE:
        return None
    # A quote-wrapped value keeps its quotes inside the cell; one matching pair
    # is removed before the form check.
    if len(text) >= 2 and text[0] == text[-1] and text[0] in _WRAPPING_QUOTES:
        text = text[1:-1].strip()
    if not _AMOUNT_PATTERN.fullmatch(text):
        raise cell.error()
    return Decimal(text.replace(",", ""))


def parse_timestamp(value: str, cell: CellRef) -> date:
    """Parse an ISO 8601 timestamp or date and return its UTC calendar date.

    A timestamp with an offset (``Z`` included) is converted to UTC; a timestamp
    without an offset is read as UTC already.

    Args:
        value: The raw cell text.
        cell: The cell location used in the error.

    Returns:
        The UTC calendar date.

    Raises:
        ExportValueError: When the text is not an ISO 8601 date or timestamp.
    """
    try:
        parsed = datetime.fromisoformat(value.strip())
    except ValueError as error:
        raise cell.error() from error
    # Aware values move to UTC before the date is taken, because a late-evening
    # local timestamp can fall on the next UTC day; naive values are UTC.
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(UTC)
    return parsed.date()


def parse_quantity(value: str, cell: CellRef) -> Decimal:
    """Parse an item quantity, which must be a positive whole number.

    Args:
        value: The raw cell text.
        cell: The cell location used in the error.

    Returns:
        The quantity as a ``Decimal`` integer.

    Raises:
        ExportValueError: For zero, a negative or fractional value, or any text
            that is not digits.
    """
    text = value.strip()
    if not _QUANTITY_PATTERN.fullmatch(text) or int(text) == 0:
        raise cell.error()
    return Decimal(int(text))


def _no_cancellation_check() -> None:
    """Do nothing; the default batch callback of ``read_rows``.

    Returns:
        None.
    """


def read_rows(
    data: bytes,
    *,
    file_name: str,
    check_cancelled: Callable[[], None] = _no_cancellation_check,
) -> CsvTable:
    """Decode one CSV entry and split it into a header and numbered rows.

    The leading byte-order mark is removed from the text and every header name
    is normalized. ``check_cancelled`` runs before each batch of
    ``ROW_BATCH_SIZE`` rows, so a cancellation raised by it stops the read before
    the next batch.

    Args:
        data: The raw bytes of the entry.
        file_name: The entry name, used in errors and stored on the table.
        check_cancelled: Callback run once per row batch; it raises
            ``OperationCancelledError`` to stop the read.

    Returns:
        The table of the entry; an empty entry has an empty header and no rows.

    Raises:
        ExportLayoutError: When the bytes are not UTF-8 text or not valid CSV.
        OperationCancelledError: When ``check_cancelled`` raises it.
    """
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ExportLayoutError(
            f"{file_name}: the file is not UTF-8 text", file_name=file_name
        ) from error
    reader = csv.reader(io.StringIO(text, newline=""))
    rows: list[CsvRow] = []
    no_header: list[str] = []
    try:
        header = normalize_header(next(reader, no_header))
        # Pair each record with the header; the record index plus two is the
        # spreadsheet row number, and the callback runs at each batch boundary.
        for index, record in enumerate(reader):
            if index % ROW_BATCH_SIZE == 0:
                check_cancelled()
            padded = record + [""] * (len(header) - len(record))
            values = dict(zip(header, padded, strict=False))
            rows.append(CsvRow(row_number=index + 2, values=MappingProxyType(values)))
    except csv.Error as error:
        raise ExportLayoutError(
            f"{file_name}: the file is not valid CSV", file_name=file_name
        ) from error
    return CsvTable(file_name=file_name, header=header, rows=tuple(rows))
