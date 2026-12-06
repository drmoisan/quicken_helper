"""Column sets, header validation, and CSV classification of the Amazon export.

The export's file names are localized and therefore untrusted, so each CSV is
classified by its header signature. Headers are compared after removing a
byte-order mark and surrounding whitespace, case-sensitively. The column sets
are assumptions from public third-party parsers and an owner-supplied list; the
header tests pin them.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType

from quicken_helper.orders.adapters.amazon.errors import ExportHeaderError

__all__ = [
    "COLUMN_ALIASES",
    "KNOWN_OPTIONAL_COLUMNS",
    "ORDER_HISTORY_NAME_PREFIX",
    "REQUIRED_COLUMNS",
    "FileKind",
    "HeaderCheck",
    "classify_csv",
    "normalize_header",
    "validate_order_history_header",
]

BYTE_ORDER_MARK = "﻿"

REQUIRED_COLUMNS: tuple[str, ...] = (
    "Order ID",
    "Order Date",
    "Product Name",
    "ASIN",
    "Currency",
    "Unit Price",
    "Unit Price Tax",
    "Shipping Charge",
    "Total Discounts",
    "Total Owed",
    "Quantity",
    "Order Status",
    "Ship Date",
    "Carrier Name & Tracking Number",
    "Payment Instrument Type",
    "Website",
)

COLUMN_ALIASES: Mapping[str, str] = MappingProxyType(
    {"Original Quantity": "Quantity", "Total Amount": "Total Owed"}
)

KNOWN_OPTIONAL_COLUMNS: frozenset[str] = frozenset(
    {
        "Purchase Order Number",
        "Shipment Item Subtotal",
        "Shipment Item Subtotal Tax",
        "Product Condition",
        "Shipment Status",
        "Shipping Option",
        "Shipping Address",
        "Billing Address",
        "Item Serial Number",
        "Gift Message",
        "Gift Sender Name",
        "Gift Recipient Contact Details",
        "Payment Method Type",
    }
)

ORDER_HISTORY_NAME_PREFIX = "Retail.OrderHistory"

# An order-history header must carry at least this many required columns to be
# classified by signature alone; fewer needs the file-name tiebreaker.
_ORDER_HISTORY_SIGNATURE_MINIMUM = len(REQUIRED_COLUMNS) // 2

_DIGITAL_SIGNATURE = "Digital Order Item ID"
_REFUND_AMOUNT_COLUMNS = ("Refund Amount", "Amount Refunded")
_RETURN_REASON_COLUMNS = ("Return Reason Code", "Return Reason", "Reason")
_RETURN_ITEM_COLUMNS = ("ASIN", "Product Name", "Title")


class FileKind(StrEnum):
    """The kind of one CSV entry of the export, decided by its header."""

    ORDER_HISTORY = "order_history"
    REFUND = "refund"
    RETURN_REQUEST = "return_request"
    DIGITAL = "digital"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class HeaderCheck:
    """The result of a successful order-history header validation.

    Attributes:
        columns: Maps each required column name to the header name the file uses
            for it (the canonical name or its alias).
        unrecognized_columns: Headers present that are neither required, an
            alias, nor known-optional, in header order.
    """

    columns: Mapping[str, str]
    unrecognized_columns: tuple[str, ...]


def normalize_header(header: Sequence[str]) -> tuple[str, ...]:
    """Remove a byte-order mark and surrounding whitespace from every header name.

    Args:
        header: The raw header cells of a CSV file.

    Returns:
        The normalized header names in the same order.
    """
    # Each header cell may carry its own BOM when a file was concatenated, so the
    # mark is removed from every cell, not only the first.
    return tuple(name.replace(BYTE_ORDER_MARK, "").strip() for name in header)


def _canonical_names(header: Iterable[str]) -> set[str]:
    """Return the canonical column names that a header provides.

    Args:
        header: Normalized header names.

    Returns:
        The header names with each alias replaced by its canonical name.
    """
    return {COLUMN_ALIASES.get(name, name) for name in header}


def classify_csv(header: Sequence[str], *, file_name: str = "") -> FileKind:
    """Classify one CSV entry of the export by its header signature.

    Signatures are checked from the most specific to the least specific: a
    digital-order column, then the order-history column set, then a refund
    amount, then a return reason with an item column. The file-name prefix
    ``Retail.OrderHistory`` is used only as a tiebreaker for a header that
    carries ``Order ID`` but matches no signature.

    Args:
        header: The header names of the file (normalized or raw).
        file_name: The entry name; only its last path segment is inspected.

    Returns:
        The kind of the file; ``FileKind.UNKNOWN`` when nothing matches.
    """
    names = set(normalize_header(header))
    canonical = _canonical_names(names)
    has_order_id = "Order ID" in names
    # Count the required columns the header provides, aliases included.
    required_present = sum(1 for column in REQUIRED_COLUMNS if column in canonical)
    base_name = file_name.replace("\\", "/").rsplit("/", 1)[-1]
    # Routing table: digital files are recognized first because they also carry
    # order columns; order history needs Order ID, Order Date, and at least half of
    # the required set; refund and return files need Order ID plus their own
    # column; the file-name prefix decides only when no signature matched.
    if _DIGITAL_SIGNATURE in names:
        return FileKind.DIGITAL
    if (
        has_order_id
        and "Order Date" in names
        and required_present >= _ORDER_HISTORY_SIGNATURE_MINIMUM
    ):
        return FileKind.ORDER_HISTORY
    if has_order_id and any(column in names for column in _REFUND_AMOUNT_COLUMNS):
        return FileKind.REFUND
    if (
        has_order_id
        and any(column in names for column in _RETURN_REASON_COLUMNS)
        and any(column in names for column in _RETURN_ITEM_COLUMNS)
    ):
        return FileKind.RETURN_REQUEST
    if has_order_id and base_name.startswith(ORDER_HISTORY_NAME_PREFIX):
        return FileKind.ORDER_HISTORY
    return FileKind.UNKNOWN


def validate_order_history_header(
    header: Sequence[str], *, file_name: str
) -> HeaderCheck:
    """Validate an order-history header against the required column set.

    Args:
        header: The header names of the file (normalized or raw).
        file_name: The entry name used in the error message.

    Returns:
        The column map and the unrecognized extra columns.

    Raises:
        ExportHeaderError: When any required column is absent; the error lists
            every missing required column and every unrecognized header.
    """
    names = normalize_header(header)
    columns: dict[str, str] = {}
    unrecognized: list[str] = []
    # Map each header to its canonical column; a canonical name wins over its
    # alias when a file carries both, and every other header is either a known
    # optional column or an unrecognized one. A blank header (a trailing
    # delimiter) names no column and is skipped.
    for name in names:
        if not name:
            continue
        canonical = COLUMN_ALIASES.get(name, name)
        if canonical in REQUIRED_COLUMNS:
            if canonical not in columns or name == canonical:
                columns[canonical] = name
        elif name not in KNOWN_OPTIONAL_COLUMNS and name not in unrecognized:
            unrecognized.append(name)
    # List the required columns no header provided, in table order.
    missing = [column for column in REQUIRED_COLUMNS if column not in columns]
    if missing:
        raise ExportHeaderError(
            file_name=file_name,
            missing_columns=missing,
            unexpected_columns=unrecognized,
        )
    return HeaderCheck(
        columns=MappingProxyType(columns), unrecognized_columns=tuple(unrecognized)
    )
