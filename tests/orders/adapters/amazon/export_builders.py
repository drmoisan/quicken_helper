"""In-memory builders of synthetic Amazon export content for the adapter tests.

Every value is invented: order identifiers use only the digits 0 and 1, tracking
tokens start with letters, and products and amounts are fictional. The builders
return ``bytes`` or dictionaries and never touch the file system.
"""

from __future__ import annotations

import csv
import io
import zipfile
from collections.abc import Mapping, Sequence

from quicken_helper.orders.adapters.amazon.columns import (
    REQUIRED_COLUMNS,
    validate_order_history_header,
)
from quicken_helper.orders.adapters.amazon.mapper import OrderHistoryFile
from quicken_helper.orders.adapters.amazon.parsing import CsvTable, read_rows

ORDER_ONE = "111-0000000-0000001"
ORDER_TWO = "111-0000000-0000010"
ORDER_THREE = "111-0000000-0000011"
HISTORY_FILE = "Retail.OrderHistory.1/Retail.OrderHistory.1.csv"


def csv_bytes(header: Sequence[str], rows: Sequence[Mapping[str, str]]) -> bytes:
    """Render a CSV entry as UTF-8 bytes.

    Args:
        header: The header names in column order.
        rows: The data rows; a column absent from a row is written empty.

    Returns:
        The CSV bytes.
    """
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    # Write each row in header order so short dictionaries leave empty cells.
    for row in rows:
        writer.writerow([row.get(name, "") for name in header])
    return buffer.getvalue().encode("utf-8")


def zip_bytes(members: Mapping[str, bytes]) -> bytes:
    """Build a ZIP archive in memory.

    Args:
        members: Member names and their bytes.

    Returns:
        The archive bytes.
    """
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        # Add each member under its given name.
        for name, data in members.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def order_row(**overrides: str) -> dict[str, str]:
    """Return one synthetic order-history row with optional overrides.

    The default row is a shipped one-unit USD item of order ``ORDER_ONE`` whose
    amounts reconcile: unit price 10.00, unit tax 0.80, total owed 10.80.

    Args:
        **overrides: Column values keyed by column name with spaces replaced by
            underscores and ``&`` by ``and`` (for example ``Unit_Price``).

    Returns:
        The row keyed by column name.
    """
    row = {
        "Order ID": ORDER_ONE,
        "Order Date": "2025-03-05T14:22:10Z",
        "Product Name": "Synthetic Widget",
        "ASIN": "B000SYNTH1",
        "Currency": "USD",
        "Unit Price": "10.00",
        "Unit Price Tax": "0.80",
        "Shipping Charge": "0",
        "Total Discounts": "0",
        "Total Owed": "10.80",
        "Quantity": "1",
        "Order Status": "Closed",
        "Ship Date": "2025-03-06T08:00:00Z",
        "Carrier Name & Tracking Number": "SYNTHCARRIER(TRKA)",
        "Payment Instrument Type": "Synthetic Card",
        "Website": "Amazon.com",
    }
    # Translate each keyword name back to its column name before overriding.
    for key, value in overrides.items():
        column = key.replace("_and_", " & ").replace("_", " ")
        row[column] = value
    return row


def order_history_bytes(
    rows: Sequence[Mapping[str, str]], *, header: Sequence[str] = REQUIRED_COLUMNS
) -> bytes:
    """Render an order-history CSV entry.

    Args:
        rows: The data rows.
        header: The header; the required column set by default.

    Returns:
        The CSV bytes.
    """
    return csv_bytes(header, rows)


def history_file(
    rows: Sequence[Mapping[str, str]],
    *,
    file_name: str = HISTORY_FILE,
    header: Sequence[str] = REQUIRED_COLUMNS,
) -> OrderHistoryFile:
    """Build a parsed and header-validated order-history entry.

    Args:
        rows: The data rows.
        file_name: The entry name.
        header: The header; the required column set by default.

    Returns:
        The entry ready for ``map_order_history``.
    """
    table = read_rows(order_history_bytes(rows, header=header), file_name=file_name)
    check = validate_order_history_header(table.header, file_name=file_name)
    return OrderHistoryFile(table=table, header=check)


def table_of(header: Sequence[str], rows: Sequence[Mapping[str, str]]) -> CsvTable:
    """Build a parsed CSV entry of any kind.

    Args:
        header: The header names.
        rows: The data rows.

    Returns:
        The parsed table named ``Returns.csv``.
    """
    return read_rows(csv_bytes(header, rows), file_name="Returns.csv")
