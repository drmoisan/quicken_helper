"""Handler of the ``orders.receipts.import`` method of the sidecar protocol.

``orders.receipts.import`` (renderer, long-running; spec ``### Receipt import``):
the params and their caps are read before any task starts. The task extracts
the text of a PDF source with ``extract_text`` (a ``PdfTextError`` fails the
task with -32004 and its reason), parses the text with ``parse_receipt``, maps
it with ``ReceiptAdapter``, and runs the child 3 import service once with
``sync_start`` ``date.min`` only when the adapter built an order, so a receipt
is never skipped by the sync start date. A flagged receipt, or one whose order
fails a construction check, is not stored and is reported as one not-imported
entry (D8, D14).

The handler logs the status, flags, and counts only; no receipt line, text,
or PDF byte is logged.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import TYPE_CHECKING

from quicken_helper.orders.adapters.receipts.adapter import ReceiptAdapter
from quicken_helper.orders.adapters.receipts.lines import LineKind
from quicken_helper.orders.adapters.receipts.parser import parse_receipt
from quicken_helper.orders.adapters.receipts.pdf_text import PdfTextError, extract_text
from quicken_helper.orders.import_service import OrderImportService
from quicken_helper.sidecar.framing import INPUT_PARSE_ERROR, JsonObject, RpcError
from quicken_helper.sidecar.order_sync_payloads import (
    ReceiptImportParams,
    read_receipt_import_params,
)

if TYPE_CHECKING:
    from quicken_helper.orders.adapters.receipts.parser import ReceiptResult
    from quicken_helper.sidecar.context import Handler, HandlerContext, OrdersBackend
    from quicken_helper.sidecar.tasks import DeferredStart
    from quicken_helper.utilities.progress import CancellationToken, ProgressReporter

__all__ = ["RECEIPT_HANDLERS", "STATUS_IMPORTED", "STATUS_NOT_IMPORTED"]

log = logging.getLogger(__name__)

STATUS_IMPORTED = "imported"
STATUS_NOT_IMPORTED = "not_imported"


def _receipt_text(request: ReceiptImportParams) -> str:
    """Return the receipt text of a text source, or the extracted text of a PDF.

    Args:
        request: The read params; exactly one of ``text`` and ``pdf`` is set.

    Returns:
        str: The receipt text.

    Raises:
        RpcError: -32004 with ``data.reason`` ``encrypted_pdf``,
            ``no_text_layer``, or ``invalid_pdf``.
    """
    if request.text is not None:
        return request.text
    try:
        return extract_text(request.pdf or b"")
    except PdfTextError as error:
        raise RpcError(INPUT_PARSE_ERROR, data={"reason": error.reason}) from None


def _lines(result: ReceiptResult) -> list[JsonObject]:
    """Return every numbered line with its text and kind.

    Args:
        result: The parsed receipt.

    Returns:
        list[JsonObject]: ``{"number", "text", "kind"}`` per line, in order.
    """
    # Report every line in receipt order, flagged or not.
    return [
        {
            "number": line.number,
            "text": line.text,
            "kind": (line.kind or LineKind.OTHER).value,
        }
        for line in result.lines
    ]


def _import(
    backend: OrdersBackend,
    request: ReceiptImportParams,
    progress: ProgressReporter,
    token: CancellationToken,
) -> JsonObject:
    """Parse, map, and import one receipt; return the ``finished_result``.

    Args:
        backend: The orders backend whose repository stores the order.
        request: The read params.
        progress: The task's progress reporter.
        token: The task's cancellation token.

    Returns:
        JsonObject: ``status``, ``stored``, ``flags``, ``order_identifier``,
        ``line_count``, ``item_count``, ``lines``, and ``not_imported``.

    Raises:
        RpcError: -32004 for a PDF without readable text.
    """
    result = parse_receipt(
        _receipt_text(request),
        merchant=request.merchant,
        purchase_date=request.purchase_date,
    )
    adapter = ReceiptAdapter(result)
    stored = bool(adapter.read(cancellation=token))
    # Only a built order is imported; receipts ignore the sync start date.
    if stored:
        OrderImportService(backend.orders, sync_start=date.min).import_from(
            adapter, progress=progress, cancellation=token
        )
    status = STATUS_IMPORTED if stored else STATUS_NOT_IMPORTED
    flags = [str(flag) for flag in result.flags]
    log.info(
        "Receipt import: status=%s flags=%s lines=%d items=%d",
        status,
        ",".join(flags),
        len(result.lines),
        len(result.items),
    )
    entries = adapter.not_imported
    return {
        "status": status,
        "stored": stored,
        "flags": flags,
        "order_identifier": adapter.order_identifier,
        "line_count": len(result.lines),
        "item_count": len(result.items),
        "lines": _lines(result),
        "not_imported": entries[0].to_json() if entries else None,
    }


def handle_receipt_import(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``orders.receipts.import`` after its params and storage are checked.

    Args:
        context: The handler context.
        params: ``{"source", "merchant"?, "purchase_date"?}``.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for invalid params (reason ``too_large`` above a
            cap), before any task starts; -32002 when storage is not ready.
    """
    request = read_receipt_import_params(params)
    backend = context.state.require_orders(context.services.orders_backend)

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Import the receipt of this request."""
        return _import(backend, request, progress, token)

    return context.tasks.begin(operation)


# Method table of this module, merged into the dispatcher's table.
RECEIPT_HANDLERS: dict[str, Handler] = {
    "orders.receipts.import": handle_receipt_import,
}
