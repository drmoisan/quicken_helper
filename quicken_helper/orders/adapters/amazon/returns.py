"""Return and refund linking and final order construction for the Amazon export.

A return-request row marks the matching item of its order returned, matched by
``Order ID`` plus ``ASIN``. A refund row becomes an ``OrderRefund`` of a returned
item, linked by ``ASIN`` when the refund file carries one, otherwise to the
order's only returned item. A refund with no unique returned item is not stored,
because the order model has no order-level refund; the order is flagged
``refund_unlinked`` instead. A row whose order is absent from the mapped orders
(unknown, wholly cancelled, or non-USD) is counted as an orphan, not an error.

``finalize_orders`` then constructs each final ``Order`` once, with its items,
charges, and refunds, through ``mapper.build_order``, so an invariant violation
surfaces as ``ExportOrderError``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from quicken_helper.orders.adapters.amazon.charges import (
    FLAG_UNSHIPPED_ITEMS,
    derive_charges,
)
from quicken_helper.orders.adapters.amazon.mapper import OrderDraft, build_order
from quicken_helper.orders.adapters.amazon.parsing import (
    CellRef,
    CsvRow,
    CsvTable,
    is_missing,
    parse_amount,
    parse_quantity,
    parse_timestamp,
)
from quicken_helper.orders.model import Order, OrderRefund

__all__ = [
    "FLAG_REFUND_UNLINKED",
    "FinalOrder",
    "FinalizedExport",
    "LinkResult",
    "OrderLinks",
    "finalize_orders",
    "link_returns",
]

FLAG_REFUND_UNLINKED = "refund_unlinked"

_ORDER_ID = "Order ID"
_ASIN_COLUMNS = ("ASIN", "ASIN/ISBN")
_QUANTITY_COLUMNS = ("Quantity",)
_REFUND_AMOUNT_COLUMNS = ("Refund Amount", "Amount Refunded")
_REFUND_DATE_COLUMNS = ("Refund Date", "Creation Date", "Request Date")


@dataclass
class OrderLinks:
    """The return and refund links of one order.

    Attributes:
        returned_positions: The item positions marked returned.
        refunds: The refunds linked to returned items, in file order.
        refund_unlinked: ``True`` when a refund could not be linked to one item.
    """

    returned_positions: set[int] = field(default_factory=set[int])
    refunds: list[OrderRefund] = field(default_factory=list[OrderRefund])
    refund_unlinked: bool = False


@dataclass(frozen=True)
class LinkResult:
    """The links of every order and the orphan count.

    Attributes:
        links: The links keyed by order identifier; every draft has an entry.
        orphan_refund_count: The return and refund rows whose order is absent.
    """

    links: dict[str, OrderLinks]
    orphan_refund_count: int


@dataclass(frozen=True)
class FinalOrder:
    """One constructed order with its review flags.

    Attributes:
        order: The final order.
        flags: The review flags; reported in the import result, never stored.
    """

    order: Order
    flags: frozenset[str]


@dataclass(frozen=True)
class FinalizedExport:
    """The final orders of an export.

    Attributes:
        orders: The final orders in draft order.
        orphan_refund_count: The return and refund rows whose order is absent.
    """

    orders: tuple[FinalOrder, ...]
    orphan_refund_count: int


def _first_column(table: CsvTable, candidates: Sequence[str]) -> str | None:
    """Return the first candidate column the table's header carries.

    Args:
        table: The parsed CSV entry.
        candidates: Column names in preference order.

    Returns:
        The column name, or ``None`` when the header has none of them.
    """
    # The first candidate present wins, so the canonical name precedes aliases.
    for name in candidates:
        if name in table.header:
            return name
    return None


def _cell(table: CsvTable, row: CsvRow, column: str) -> CellRef:
    """Return the location of one cell of a return or refund row.

    Args:
        table: The parsed CSV entry.
        row: The row.
        column: The column name.

    Returns:
        The cell location.
    """
    return CellRef(file_name=table.file_name, column=column, row_number=row.row_number)


def _optional_text(row: CsvRow, column: str | None) -> str | None:
    """Return a cell's stripped text when the column exists and is not missing.

    Args:
        row: The row.
        column: The column name, or ``None`` when the file lacks it.

    Returns:
        The text, or ``None`` for an absent column or a missing value.
    """
    if column is None or is_missing(row.values.get(column, "")):
        return None
    return row.values[column].strip()


def _mark_returned(
    draft: OrderDraft, links: OrderLinks, asin: str, returned_quantity: int
) -> None:
    """Mark the first unmarked lines with an ASIN returned, per returned quantity.

    Args:
        draft: The order draft.
        links: The order's links; ``returned_positions`` is extended.
        asin: The returned product identifier.
        returned_quantity: The number of units returned.

    Returns:
        None.
    """
    remaining = returned_quantity
    # Walk the lines in row order and mark unmarked lines of the ASIN until the
    # returned quantity is covered, so duplicate-ASIN lines are marked in order.
    for position, item in enumerate(draft.items):
        if remaining <= 0:
            break
        if item.asin == asin and position not in links.returned_positions:
            links.returned_positions.add(position)
            remaining -= int(item.item.quantity)


def _apply_return_request(
    table: CsvTable, drafts: dict[str, OrderDraft], links: dict[str, OrderLinks]
) -> int:
    """Apply every row of one return-request file.

    Args:
        table: The return-request entry.
        drafts: The mapped orders keyed by identifier.
        links: The links keyed by identifier; updated in place.

    Returns:
        The number of orphan rows in the file.

    Raises:
        ExportValueError: When a present quantity is not a positive integer.
    """
    asin_column = _first_column(table, _ASIN_COLUMNS)
    quantity_column = _first_column(table, _QUANTITY_COLUMNS)
    orphans = 0
    # Each row either references an absent order (an orphan), carries no ASIN
    # (nothing can be matched), or marks lines of its ASIN returned.
    for row in table.rows:
        order_id = row.values.get(_ORDER_ID, "").strip()
        if order_id not in drafts:
            orphans += 1
            continue
        asin = _optional_text(row, asin_column)
        if asin is None:
            continue
        quantity_text = _optional_text(row, quantity_column)
        quantity = (
            1
            if quantity_text is None or quantity_column is None
            else int(parse_quantity(quantity_text, _cell(table, row, quantity_column)))
        )
        _mark_returned(drafts[order_id], links[order_id], asin, quantity)
    return orphans


def _refund_position(
    draft: OrderDraft, links: OrderLinks, asin: str | None
) -> int | None:
    """Return the returned item position a refund links to.

    Args:
        draft: The order draft.
        links: The order's links.
        asin: The refund's ASIN, or ``None`` when the file carries none.

    Returns:
        The item position, or ``None`` when no unique returned item exists.
    """
    returned = sorted(links.returned_positions)
    # With an ASIN, the first returned line of that ASIN is the target; without
    # one, the refund can only be attributed when exactly one item was returned.
    if asin is not None:
        matches = [
            position for position in returned if draft.items[position].asin == asin
        ]
        return matches[0] if matches else None
    return returned[0] if len(returned) == 1 else None


def _apply_refunds(
    table: CsvTable, drafts: dict[str, OrderDraft], links: dict[str, OrderLinks]
) -> int:
    """Apply every row of one refund file.

    Args:
        table: The refund entry.
        drafts: The mapped orders keyed by identifier.
        links: The links keyed by identifier; updated in place.

    Returns:
        The number of orphan rows in the file.

    Raises:
        ExportValueError: When a refund amount or a present date cannot be read.
    """
    amount_column = _first_column(table, _REFUND_AMOUNT_COLUMNS)
    date_column = _first_column(table, _REFUND_DATE_COLUMNS)
    asin_column = _first_column(table, _ASIN_COLUMNS)
    if amount_column is None:
        return 0
    orphans = 0
    # Each row either references an absent order (an orphan), refunds nothing
    # (a zero amount), links to one returned item, or flags the order unlinked.
    for row in table.rows:
        order_id = row.values.get(_ORDER_ID, "").strip()
        if order_id not in drafts:
            orphans += 1
            continue
        amount_cell = _cell(table, row, amount_column)
        amount = parse_amount(row.values.get(amount_column, ""), amount_cell)
        if amount is None:
            raise amount_cell.error()
        if amount == 0:
            continue
        date_text = _optional_text(row, date_column)
        refund_date = (
            None
            if date_text is None or date_column is None
            else parse_timestamp(date_text, _cell(table, row, date_column))
        )
        order_links = links[order_id]
        position = _refund_position(
            drafts[order_id], order_links, _optional_text(row, asin_column)
        )
        if position is None:
            order_links.refund_unlinked = True
            continue
        order_links.refunds.append(
            OrderRefund(
                item_position=position, amount=abs(amount), refund_date=refund_date
            )
        )
    return orphans


def link_returns(
    drafts: Sequence[OrderDraft],
    *,
    return_tables: Sequence[CsvTable] = (),
    refund_tables: Sequence[CsvTable] = (),
) -> LinkResult:
    """Link the return requests and refunds of an export to its order drafts.

    Return requests are applied before refunds, because a refund links only to
    an item already marked returned.

    Args:
        drafts: The mapped orders.
        return_tables: The return-request entries.
        refund_tables: The refund entries.

    Returns:
        The links of every draft and the orphan row count.

    Raises:
        ExportValueError: When a quantity, refund amount, or refund date cannot
            be read.
    """
    # Index the drafts and give each one an empty link record.
    by_id = {draft.order_id: draft for draft in drafts}
    links = {draft.order_id: OrderLinks() for draft in drafts}
    orphans = 0
    # Apply every return-request file first, then every refund file.
    for table in return_tables:
        orphans += _apply_return_request(table, by_id, links)
    # Link refunds only after every return is marked, so a refund can find
    # its returned item.
    for table in refund_tables:
        orphans += _apply_refunds(table, by_id, links)
    return LinkResult(links=links, orphan_refund_count=orphans)


def finalize_orders(
    drafts: Sequence[OrderDraft],
    *,
    return_tables: Sequence[CsvTable] = (),
    refund_tables: Sequence[CsvTable] = (),
) -> FinalizedExport:
    """Derive charges, link returns and refunds, and construct every order once.

    Args:
        drafts: The mapped orders.
        return_tables: The return-request entries.
        refund_tables: The refund entries.

    Returns:
        The final orders with their flags and the orphan row count.

    Raises:
        ExportValueError: When a return or refund cell cannot be read.
        ExportOrderError: When a final order violates an invariant, for example
            refunds above ``line_total + item_tax`` (check ``refund_item``).
    """
    linked = link_returns(
        drafts, return_tables=return_tables, refund_tables=refund_tables
    )
    final: list[FinalOrder] = []
    # Build each order with its charges and links; the draft flags gain the
    # unshipped and unlinked-refund flags that the later steps found.
    for draft in drafts:
        links = linked.links[draft.order_id]
        derivation = derive_charges(draft.items)
        order = build_order(
            draft,
            charges=derivation.charges,
            refunds=links.refunds,
            returned_positions=frozenset(links.returned_positions),
        )
        flags = set(draft.flags)
        if derivation.unshipped_items:
            flags.add(FLAG_UNSHIPPED_ITEMS)
        if links.refund_unlinked:
            flags.add(FLAG_REFUND_UNLINKED)
        final.append(FinalOrder(order=order, flags=frozenset(flags)))
    return FinalizedExport(
        orders=tuple(final), orphan_refund_count=linked.orphan_refund_count
    )
