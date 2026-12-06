"""The receipt order source adapter (rule R9, decisions D8, D10, D14).

``ReceiptAdapter`` maps one parsed receipt to at most one ``Order``. A receipt
without a flag is mapped per R9 and built through ``build_order_or_report``;
a flagged receipt, or one whose mapped order fails a construction check, is
reported as one ``NotImportedOrder`` and ``read`` returns nothing. The order
identifier is ``receipt-`` and the first 16 hexadecimal digits of the SHA-256
of the newline-normalized text, so importing the same text twice is
idempotent.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from decimal import Decimal

from quicken_helper.orders.adapters.not_imported import (
    RECEIPT_FLAGGED,
    NotImportedOrder,
    StatedAmounts,
    build_order_or_report,
)
from quicken_helper.orders.adapters.receipts.lines import LineKind
from quicken_helper.orders.adapters.receipts.parser import ReceiptResult
from quicken_helper.orders.model import Order, OrderCharge, OrderItem
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)

__all__ = ["ReceiptAdapter", "receipt_order_identifier"]

_ZERO = Decimal("0")
_ONE = Decimal("1")
# The retailer of a receipt without a merchant; such a receipt is flagged
# ``merchant_missing`` and never builds an order.
_UNKNOWN_MERCHANT = "unknown-merchant"


def receipt_order_identifier(normalized_text: str) -> str:
    """Return ``receipt-`` and 16 hex digits of the text's SHA-256 (D10).

    Args:
        normalized_text: The newline-normalized receipt text.

    Returns:
        str: The content-derived order identifier.
    """
    digest = hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()
    return f"receipt-{digest[:16]}"


def _earliest_amount(result: ReceiptResult, kind: LineKind) -> Decimal | None:
    """Return the amount of the earliest line of a kind, or ``None``.

    Args:
        result: The parsed receipt.
        kind: ``subtotal`` or ``total``.

    Returns:
        Decimal | None: The earliest stated amount, or ``None``.
    """
    # The lines are in receipt order, so the first match is the earliest.
    for line in result.lines:
        if line.kind is kind:
            return line.amount
    return None


def _stated_amounts(result: ReceiptResult) -> StatedAmounts:
    """Return the stated amounts of a receipt's not-imported entry (R9).

    Args:
        result: The parsed receipt.

    Returns:
        StatedAmounts: Earliest subtotal and total lines, tax, fee and tip
        lines as fees, absolute discounts, and no shipping.
    """
    return StatedAmounts(
        subtotal=_earliest_amount(result, LineKind.SUBTOTAL),
        tax=result.tax,
        shipping=None,
        fees=result.fees + result.tips,
        discounts=result.discounts,
        total=_earliest_amount(result, LineKind.TOTAL),
    )


def _deposit_items(result: ReceiptResult) -> list[tuple[int, OrderItem]]:
    """Return one item per deposit line, keyed by its line number.

    Used only when the deposits are inside the stated subtotal (R9).

    Args:
        result: The parsed receipt.

    Returns:
        list[tuple[int, OrderItem]]: ``(line number, item)`` pairs.
    """
    texts = {line.number: line.text.strip() for line in result.lines}
    items: list[tuple[int, OrderItem]] = []
    # Describe each deposit by its line text and the item line it belongs to.
    for deposit in result.deposits:
        suffix = (
            "(deposit)"
            if deposit.linked_line is None
            else f"(deposit for line {deposit.linked_line})"
        )
        items.append(
            (
                deposit.line_number,
                OrderItem(
                    description=f"{texts[deposit.line_number]} {suffix}",
                    quantity=_ONE,
                    unit_price=deposit.amount,
                    line_total=deposit.amount,
                    item_tax=None,
                ),
            )
        )
    return items


def _map_order(result: ReceiptResult, order_id: str) -> Order | NotImportedOrder:
    """Map an unflagged receipt to an ``Order`` per R9, or report it.

    Args:
        result: A parsed receipt without a flag.
        order_id: The receipt order identifier.

    Returns:
        Order | NotImportedOrder: The order, or an entry naming the failed
        construction check.

    Raises:
        ValueError: When the receipt has no merchant, date, or stated total
            (impossible for a receipt without a flag).
    """
    if (
        result.merchant is None
        or result.purchase_date is None
        or result.stated_total is None
    ):
        raise ValueError("an unflagged receipt has a merchant, a date, and a total")
    inside = result.deposit_placement == "inside"
    # Map every accepted item to an order item, keyed by its line number.
    numbered: list[tuple[int, OrderItem]] = [
        (
            item.line_number,
            OrderItem(
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.line_total,
                item_tax=None,
            ),
        )
        for item in result.items
    ]
    # Deposits inside the subtotal are items; outside, they are fees.
    if inside:
        numbered.extend(_deposit_items(result))
    numbered.sort(key=lambda pair: pair[0])
    items = tuple(item for _, item in numbered)
    subtotal = sum((item.line_total or _ZERO for item in items), _ZERO)
    fees = result.fees + result.tips + (_ZERO if inside else result.deposit_total)
    return build_order_or_report(
        retailer=result.merchant,
        order_id=order_id,
        order_date=result.purchase_date,
        items=items,
        charges=(
            OrderCharge(amount=result.stated_total, charge_date=result.purchase_date),
        ),
        subtotal=subtotal,
        tax=result.tax,
        shipping=_ZERO,
        fees=fees,
        discounts=result.discounts,
        total=result.stated_total,
        charges_complete=True,
        stated=_stated_amounts(result),
    )


class ReceiptAdapter:
    """An ``OrderSourceAdapter`` over one parsed receipt.

    Usage: construct with a ``ReceiptResult``; the mapping runs once at
    construction. ``read`` returns the built order, or nothing when the receipt
    was reported; ``not_imported`` holds the report entry in that case.

    Attributes:
        result: The parsed receipt.
        order_identifier: The content-derived identifier (D10).
    """

    def __init__(self, result: ReceiptResult) -> None:
        """Map the receipt to an order or a not-imported entry.

        Args:
            result: The parsed receipt.
        """
        self.result = result
        self.order_identifier = receipt_order_identifier(result.normalized_text)
        self._order: Order | None = None
        self._not_imported: tuple[NotImportedOrder, ...] = ()
        # A flagged receipt is reported as a whole; otherwise map and build it.
        if result.flags:
            self._not_imported = (
                NotImportedOrder(
                    order_identifier=self.order_identifier,
                    reason=RECEIPT_FLAGGED,
                    flags=tuple(str(flag) for flag in result.flags),
                    stated=_stated_amounts(result),
                ),
            )
            return
        built = _map_order(result, self.order_identifier)
        if isinstance(built, Order):
            self._order = built
        else:
            self._not_imported = (built,)

    @property
    def retailer(self) -> str:
        """Return the merchant of the receipt (the order's retailer)."""
        return self.result.merchant or _UNKNOWN_MERCHANT

    @property
    def not_imported(self) -> tuple[NotImportedOrder, ...]:
        """Return the not-imported entry of a reported receipt, or nothing."""
        return self._not_imported

    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> Sequence[Order]:
        """Return the built order, or an empty sequence when it was reported.

        Args:
            progress: Reporter of the read (unused; one order at most).
            cancellation: Token checked before the order is returned.

        Returns:
            Sequence[Order]: Zero or one order.
        """
        del progress
        check_cancelled(cancellation)
        return () if self._order is None else (self._order,)
