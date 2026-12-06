"""Mapping of Amazon order-history rows to order drafts and ``Order`` objects.

Rows are grouped into orders by ``Order ID`` across every order-history file.
Cancelled rows are excluded and counted; an order with any non-USD row is
skipped and counted (PD-10 fallback (b)). The amounts follow the PD-15 mapping,
so every evaluated order invariant holds by construction; an order whose values
still violate one is reported as ``ExportOrderError`` and never altered.

A draft keeps the values that charge derivation and return linking need (the
ASIN, the per-row ``Total Owed``, the ship date, and the tracking token); none of
them is stored on the ``Order``. No address column is read, and the payment
label is inspected for gift or promotional text only.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal

from quicken_helper.orders.adapters.amazon.columns import HeaderCheck
from quicken_helper.orders.adapters.amazon.errors import ExportOrderError
from quicken_helper.orders.adapters.amazon.parsing import (
    CellRef,
    CsvRow,
    CsvTable,
    is_missing,
    parse_amount,
    parse_quantity,
    parse_timestamp,
)
from quicken_helper.orders.model import (
    Order,
    OrderCharge,
    OrderInvariantError,
    OrderItem,
    OrderRefund,
)

__all__ = [
    "FLAG_AMOUNT_RECONCILIATION",
    "FLAG_PARTIAL_GIFT_PAYMENT",
    "RETAILER",
    "ItemDraft",
    "MappedExport",
    "OrderDraft",
    "OrderHistoryFile",
    "build_order",
    "map_order_history",
]

RETAILER = "amazon"
FLAG_AMOUNT_RECONCILIATION = "amount_reconciliation"
FLAG_PARTIAL_GIFT_PAYMENT = "partial_gift_payment"

_USD = "USD"
_CENT = Decimal("0.01")
_ZERO = Decimal("0")
_CANCELLED_MARKER = "cancel"
_GIFT_MARKERS = ("gift", "promo")


@dataclass(frozen=True)
class OrderHistoryFile:
    """One order-history CSV entry with its validated header.

    Attributes:
        table: The parsed rows of the entry.
        header: The column map of the validated header.
    """

    table: CsvTable
    header: HeaderCheck


@dataclass(frozen=True, kw_only=True)
class ItemDraft:
    """One mapped order-history row.

    Attributes:
        item: The order item (``returned`` is ``False`` until linking).
        asin: The product identifier, used only for return linking.
        row_number: The spreadsheet row number of the row.
        total_owed: The row's ``Total Owed``, used for the order total and charges.
        ship_date: The UTC ship date, or ``None`` when missing or a sentinel.
        tracking: The tracking token, or ``None`` when missing or a sentinel.
    """

    item: OrderItem
    asin: str
    row_number: int
    total_owed: Decimal
    ship_date: date | None
    tracking: str | None


@dataclass(frozen=True, kw_only=True)
class OrderDraft:
    """The mapped values of one order before charges and refunds are attached.

    Attributes:
        order_id: The order identifier as exported.
        file_name: The entry holding the order's first row.
        first_row_number: The spreadsheet row number of the order's first row.
        order_date: The earliest UTC order date among the order's rows.
        items: The item drafts in row order.
        subtotal: Sum of the line totals, or ``None`` when any is ``None``.
        tax: Sum of the item taxes, or ``None`` when any is ``None``.
        shipping: Sum of the shipping charges.
        fees: Always zero; the export has no fee column.
        discounts: Sum of the absolute discounts.
        total: Sum of ``Total Owed`` when the order equation holds, else ``None``.
        flags: Review flags of the order; reported, never stored.
    """

    order_id: str
    file_name: str
    first_row_number: int
    order_date: date
    items: tuple[ItemDraft, ...]
    subtotal: Decimal | None
    tax: Decimal | None
    shipping: Decimal
    fees: Decimal
    discounts: Decimal
    total: Decimal | None
    flags: frozenset[str]


@dataclass(frozen=True)
class MappedExport:
    """The result of mapping every order-history file of an export.

    Attributes:
        drafts: The order drafts in first-seen order.
        cancelled_row_count: The number of rows excluded as cancelled.
        skipped_non_usd_count: The number of orders skipped as non-USD.
    """

    drafts: tuple[OrderDraft, ...]
    cancelled_row_count: int
    skipped_non_usd_count: int


@dataclass(frozen=True)
class _SourceRow:
    """One order-history row with the file context needed to read its cells.

    Attributes:
        file_name: The entry holding the row.
        header: The column map of the entry.
        row: The row.
    """

    file_name: str
    header: HeaderCheck
    row: CsvRow

    def text(self, column: str) -> str:
        """Return the raw text of a required column.

        Args:
            column: The canonical column name.

        Returns:
            The cell text; an absent cell is the empty string.
        """
        return self.row.values.get(self.header.columns[column], "")

    def cell(self, column: str) -> CellRef:
        """Return the location of a required column's cell.

        Args:
            column: The canonical column name.

        Returns:
            The cell location, naming the header the file uses.
        """
        return CellRef(
            file_name=self.file_name,
            column=self.header.columns[column],
            row_number=self.row.row_number,
        )


def _sum(values: Iterable[Decimal]) -> Decimal:
    """Sum decimals exactly.

    Args:
        values: The amounts to add.

    Returns:
        The exact sum, ``Decimal("0")`` for no values.
    """
    return sum(values, _ZERO)


def _sum_known(values: Sequence[Decimal | None]) -> Decimal | None:
    """Sum decimals when every one is known.

    Args:
        values: The amounts, any of which may be ``None``.

    Returns:
        The exact sum, or ``None`` when any value is ``None``.
    """
    # Keep the known values; a shorter list means at least one was unknown.
    known = [value for value in values if value is not None]
    return _sum(known) if len(known) == len(values) else None


def _required_amount(row: _SourceRow, column: str) -> Decimal:
    """Parse an amount column that does not accept the sentinel.

    Args:
        row: The source row.
        column: The canonical column name.

    Returns:
        The amount.

    Raises:
        ExportValueError: When the cell is unparsable or the sentinel.
    """
    cell = row.cell(column)
    amount = parse_amount(row.text(column), cell)
    if amount is None:
        raise cell.error()
    return amount


def _line_total(quantity: Decimal, unit_price: Decimal | None) -> Decimal | None:
    """Return the pre-tax line amount ``quantity * unit_price``.

    Args:
        quantity: The item quantity.
        unit_price: The unit price, or ``None`` for the sentinel.

    Returns:
        The product, or ``None`` when the unit price is unknown or the product is
        not a whole number of cents (line amounts are never rounded).
    """
    if unit_price is None:
        return None
    product = quantity * unit_price
    return product if product % _CENT == _ZERO else None


def _draft_item(row: _SourceRow) -> ItemDraft:
    """Map one kept order-history row to an item draft.

    Args:
        row: The source row of a non-cancelled USD order.

    Returns:
        The item draft.

    Raises:
        ExportValueError: When a cell cannot be parsed or the product name is
            missing or the sentinel.
    """
    if is_missing(row.text("Product Name")):
        raise row.cell("Product Name").error()
    quantity = parse_quantity(row.text("Quantity"), row.cell("Quantity"))
    unit_price = parse_amount(row.text("Unit Price"), row.cell("Unit Price"))
    unit_tax = parse_amount(row.text("Unit Price Tax"), row.cell("Unit Price Tax"))
    item = OrderItem(
        description=row.text("Product Name").strip(),
        quantity=quantity,
        unit_price=unit_price,
        line_total=_line_total(quantity, unit_price),
        item_tax=None if unit_tax is None else quantity * unit_tax,
    )
    ship_text = row.text("Ship Date")
    tracking_text = row.text("Carrier Name & Tracking Number")
    return ItemDraft(
        item=item,
        asin=row.text("ASIN").strip(),
        row_number=row.row.row_number,
        total_owed=_required_amount(row, "Total Owed"),
        ship_date=(
            None
            if is_missing(ship_text)
            else parse_timestamp(ship_text, row.cell("Ship Date"))
        ),
        tracking=None if is_missing(tracking_text) else tracking_text.strip(),
    )


def _shipping(row: _SourceRow) -> Decimal:
    """Return a row's shipping charge, counting a missing value as zero.

    Args:
        row: The source row.

    Returns:
        The shipping charge.

    Raises:
        ExportValueError: When a present value cannot be parsed.
    """
    if is_missing(row.text("Shipping Charge")):
        return _ZERO
    return _required_amount(row, "Shipping Charge")


def _is_gift_payment(row: _SourceRow) -> bool:
    """Return whether a row's payment label names a gift or promotional balance.

    The label is inspected only here and is never stored or returned.

    Args:
        row: The source row.

    Returns:
        ``True`` when the label contains a gift or promotional marker.
    """
    label = row.text("Payment Instrument Type").lower()
    return any(marker in label for marker in _GIFT_MARKERS)


def _draft_order(order_id: str, rows: Sequence[_SourceRow]) -> OrderDraft:
    """Map the kept rows of one USD order to an order draft.

    Args:
        order_id: The order identifier.
        rows: The order's non-cancelled rows in first-seen order.

    Returns:
        The order draft with its PD-15 amounts and flags.

    Raises:
        ExportValueError: When a cell of the order cannot be parsed.
    """
    # Map each row to one item in row order, so item positions follow the export.
    items = tuple(_draft_item(row) for row in rows)
    # The order date is the earliest UTC order date among the order's rows.
    order_date = min(
        parse_timestamp(row.text("Order Date"), row.cell("Order Date")) for row in rows
    )
    # Aggregate the PD-15 order amounts from the items and rows: line totals and
    # item taxes stay unknown when any part is unknown; shipping, discount
    # magnitudes, and Total Owed are summed over every row.
    subtotal = _sum_known([draft.item.line_total for draft in items])
    tax = _sum_known([draft.item.item_tax for draft in items])
    shipping = _sum(_shipping(row) for row in rows)
    discounts = _sum(abs(_required_amount(row, "Total Discounts")) for row in rows)
    total_owed = _sum(draft.total_owed for draft in items)
    flags: set[str] = set()
    # The total is kept only when the order equation holds exactly; otherwise it
    # is left unknown and flagged, because altering an exported amount to make
    # the invariant hold is not permitted.
    reconciles = (
        subtotal is not None
        and tax is not None
        and subtotal + tax + shipping - discounts == total_owed
    )
    if not reconciles:
        flags.add(FLAG_AMOUNT_RECONCILIATION)
    if any(_is_gift_payment(row) for row in rows):
        flags.add(FLAG_PARTIAL_GIFT_PAYMENT)
    return OrderDraft(
        order_id=order_id,
        file_name=rows[0].file_name,
        first_row_number=rows[0].row.row_number,
        order_date=order_date,
        items=items,
        subtotal=subtotal,
        tax=tax,
        shipping=shipping,
        fees=_ZERO,
        discounts=discounts,
        total=total_owed if reconciles else None,
        flags=frozenset(flags),
    )


def map_order_history(files: Sequence[OrderHistoryFile]) -> MappedExport:
    """Group the order-history rows of an export into order drafts.

    Args:
        files: The order-history entries with validated headers, in entry order.

    Returns:
        The drafts of every kept USD order and the cancelled-row and non-USD
        counts. No start-date filter is applied; the import service owns it.

    Raises:
        ExportValueError: When an ``Order ID`` is missing or a cell of a kept
            order cannot be parsed.
    """
    groups: dict[str, list[_SourceRow]] = {}
    cancelled_row_count = 0
    # Walk every row of every file; a cancelled row is counted and dropped before
    # grouping, and every other row joins its order's group in first-seen order.
    for history in files:
        # Classify each row of this file: drop and count it, or group it.
        for csv_row in history.table.rows:
            row = _SourceRow(history.table.file_name, history.header, csv_row)
            if _CANCELLED_MARKER in row.text("Order Status").lower():
                cancelled_row_count += 1
                continue
            order_id = row.text("Order ID").strip()
            if not order_id:
                raise row.cell("Order ID").error()
            groups.setdefault(order_id, []).append(row)
    drafts: list[OrderDraft] = []
    skipped_non_usd_count = 0
    # A group with any non-USD row is skipped without parsing its amounts,
    # because a foreign export may use another number format; every other group
    # becomes a draft.
    for order_id, rows in groups.items():
        if any(row.text("Currency").strip() != _USD for row in rows):
            skipped_non_usd_count += 1
            continue
        drafts.append(_draft_order(order_id, rows))
    return MappedExport(
        drafts=tuple(drafts),
        cancelled_row_count=cancelled_row_count,
        skipped_non_usd_count=skipped_non_usd_count,
    )


def build_order(
    draft: OrderDraft,
    *,
    charges: Sequence[OrderCharge] = (),
    refunds: Sequence[OrderRefund] = (),
    returned_positions: frozenset[int] = frozenset(),
) -> Order:
    """Construct the final ``Order`` of a draft.

    Args:
        draft: The order draft.
        charges: The derived per-shipment charges.
        refunds: The linked refunds.
        returned_positions: The item positions marked returned.

    Returns:
        The order, with ``charges_complete`` ``False`` because the charges are
        inferred, not itemized payments.

    Raises:
        ExportOrderError: When the order violates an invariant; the error names
            the draft's file, first row, and the violated check.
    """
    # Copy each item, setting the returned flag on the positions linking marked.
    items = tuple(
        (
            replace(item.item, returned=True)
            if position in returned_positions
            else item.item
        )
        for position, item in enumerate(draft.items)
    )
    try:
        return Order(
            retailer=RETAILER,
            order_id=draft.order_id,
            order_date=draft.order_date,
            items=items,
            charges=tuple(charges),
            refunds=tuple(refunds),
            subtotal=draft.subtotal,
            tax=draft.tax,
            shipping=draft.shipping,
            fees=draft.fees,
            discounts=draft.discounts,
            total=draft.total,
            charges_complete=False,
        )
    except OrderInvariantError as error:
        raise ExportOrderError(
            file_name=draft.file_name,
            row_number=draft.first_row_number,
            check=error.check,
        ) from error
