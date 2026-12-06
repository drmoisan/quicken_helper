"""Typed errors of the Amazon export adapter.

Every error derives from ``AmazonExportError``, which derives from the merged
``OrderSourceError``, so each one is a wrong-format input error of the adapter
contract and sets the inherited ``detail``. No error message carries a cell
value: errors name the file, the column, the row number, or the violated check.
"""

from __future__ import annotations

from collections.abc import Sequence

from quicken_helper.orders.adapter import OrderSourceError

__all__ = [
    "AmazonExportError",
    "ExportHeaderError",
    "ExportLayoutError",
    "ExportOrderError",
    "ExportValueError",
]


class AmazonExportError(OrderSourceError):
    """Base error of every defect found in an Amazon export.

    The error carries names and numbers only, never a cell value, so its text is
    safe to log and to return over the sidecar.

    Attributes:
        detail: A message describing the defect (inherited).
        file_name: The export entry the defect was found in, or ``None`` when the
            defect concerns the export as a whole.
    """

    def __init__(self, detail: str, *, file_name: str | None = None) -> None:
        """Create the error.

        Args:
            detail: A message describing the defect; it must hold no cell value.
            file_name: The export entry name, or ``None`` for the whole export.
        """
        super().__init__(detail)
        self.file_name = file_name


class ExportLayoutError(AmazonExportError):
    """Raised when the export as a whole cannot be read.

    Causes: an unreadable or corrupt archive, an export with no CSV entry or no
    order-history CSV, a nested archive beyond one level, or an export beyond the
    entry-count or size bounds.
    """


class ExportHeaderError(AmazonExportError):
    """Raised when a classified file lacks a required column.

    One error lists every difference of the header, so a layout drift is reported
    in one message.

    Attributes:
        missing_columns: The required columns that are absent, in table order.
        unexpected_columns: The headers present that are neither required, an
            alias, nor known-optional, in header order.
    """

    def __init__(
        self,
        *,
        file_name: str,
        missing_columns: Sequence[str],
        unexpected_columns: Sequence[str],
    ) -> None:
        """Create the error and compose its one-message detail.

        Args:
            file_name: The export entry whose header differs.
            missing_columns: The required columns that are absent.
            unexpected_columns: The unrecognized headers that are present.
        """
        missing_text = ", ".join(missing_columns) or "none"
        unexpected_text = ", ".join(unexpected_columns) or "none"
        detail = (
            f"{file_name}: the header does not match the order-history layout; "
            f"missing columns: {missing_text}; unexpected columns: {unexpected_text}"
        )
        super().__init__(detail, file_name=file_name)
        self.missing_columns = tuple(missing_columns)
        self.unexpected_columns = tuple(unexpected_columns)


class ExportValueError(AmazonExportError):
    """Raised when one cell cannot be parsed into its typed value.

    The error locates the cell and never carries its value.

    Attributes:
        column: The column name of the cell.
        row_number: The spreadsheet row number of the cell (the header is row 1).
    """

    def __init__(self, *, file_name: str, column: str, row_number: int) -> None:
        """Create the error for one cell.

        Args:
            file_name: The export entry holding the cell.
            column: The column name of the cell.
            row_number: The spreadsheet row number of the cell.
        """
        detail = (
            f"{file_name}: column '{column}' in row {row_number} "
            "holds a value that cannot be read"
        )
        super().__init__(detail, file_name=file_name)
        self.column = column
        self.row_number = row_number


class ExportOrderError(AmazonExportError):
    """Raised when the mapped values of one order violate an order invariant.

    The adapter never alters an exported amount to satisfy a check; it reports
    the order instead. The error carries no cell value.

    Attributes:
        row_number: The spreadsheet row number of the order's first row.
        check: The name of the violated check of ``OrderInvariantError``.
    """

    def __init__(self, *, file_name: str, row_number: int, check: str) -> None:
        """Create the error for one order.

        Args:
            file_name: The export entry holding the order's first row.
            row_number: The spreadsheet row number of the order's first row.
            check: The violated invariant check name.
        """
        detail = (
            f"{file_name}: the order starting in row {row_number} "
            f"violates the order check '{check}'"
        )
        super().__init__(detail, file_name=file_name)
        self.row_number = row_number
        self.check = check
