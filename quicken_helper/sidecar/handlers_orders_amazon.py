"""Handler of the ``orders.amazon.import`` method of the sidecar protocol.

Rules (spec ``## API / CLI Surface``):

- Params are ``{"path": string}``; an unknown key and a missing, non-string, or
  empty ``path`` are -32602 before any task starts.
- The method is long-running: the response is ``{"task_id"}``, the import runs
  through ``SidecarServices.import_amazon_export`` under ``TaskRunner``, and
  ``task.finished`` carries the import counts.
- ``AmazonExportError`` is -32004 (``input_parse_error``) with ``data`` holding
  ``detail`` and, where they apply, ``file``, ``column``, ``missing_columns``,
  ``unexpected_columns``, ``row``, and ``check``; no cell value is sent.
  ``OSError`` (-32003), cancellation (-32006), and any other exception (-32603)
  follow the shared task mapping, and a running task makes the request -32007.
- The handler adds no transaction: a failure after some orders were saved is
  reported unchanged, and the saved orders stay.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from quicken_helper.orders.adapters.amazon.errors import (
    AmazonExportError,
    ExportHeaderError,
    ExportOrderError,
    ExportValueError,
)
from quicken_helper.sidecar.framing import INPUT_PARSE_ERROR, JsonObject, RpcError
from quicken_helper.sidecar.payloads import ParamReader, invalid_param

if TYPE_CHECKING:
    from quicken_helper.orders.adapters.amazon.adapter import AmazonImportResult
    from quicken_helper.sidecar.context import Handler, HandlerContext
    from quicken_helper.sidecar.tasks import DeferredStart
    from quicken_helper.utilities.progress import CancellationToken, ProgressReporter

__all__ = [
    "AMAZON_ORDER_HANDLERS",
    "export_error_data",
    "handle_amazon_import",
    "read_amazon_import_params",
    "serialize_import_result",
]


def read_amazon_import_params(params: JsonObject) -> str:
    """Read the only param ``path`` of ``orders.amazon.import``.

    Args:
        params: The request params object.

    Returns:
        str: The export path.

    Raises:
        RpcError: -32602 for an unknown key or a missing, non-string, or empty
            (blank) ``path``.
    """
    path = ParamReader(params, ("path",)).text("path")
    if not path.strip():
        raise invalid_param("path", "must not be empty")
    return path


def serialize_import_result(result: AmazonImportResult) -> JsonObject:
    """Return the ``task.finished`` result of a successful import.

    Args:
        result: The import result.

    Returns:
        JsonObject: Integer counts and lists of names; ``flags`` maps each flag
        token to its order count.
    """
    return {
        "orders_imported": result.orders_imported,
        "items_imported": result.items_imported,
        "charges_imported": result.charges_imported,
        "skipped_before_start_count": result.skipped_before_start_count,
        "cancelled_row_count": result.cancelled_row_count,
        "orphan_refund_count": result.orphan_refund_count,
        "skipped_non_usd_count": result.skipped_non_usd_count,
        "flagged_order_count": result.flagged_order_count,
        "flags": dict(result.flags),
        "ignored_files": list(result.ignored_files),
        "unrecognized_columns": list(result.unrecognized_columns),
    }


def export_error_data(error: AmazonExportError) -> JsonObject:
    """Return the ``data`` of the -32004 error of an export defect.

    Args:
        error: The export error; it carries names and numbers only.

    Returns:
        JsonObject: ``detail`` plus the location fields of the error's type.
    """
    data: JsonObject = {"detail": error.detail}
    if error.file_name is not None:
        data["file"] = error.file_name
    # Routing table: a header error lists the column differences, a value error
    # locates one cell, and an order error names its first row and the check; a
    # layout error carries the detail and file only.
    if isinstance(error, ExportHeaderError):
        data["missing_columns"] = list(error.missing_columns)
        data["unexpected_columns"] = list(error.unexpected_columns)
    elif isinstance(error, ExportValueError):
        data["column"] = error.column
        data["row"] = error.row_number
    elif isinstance(error, ExportOrderError):
        data["row"] = error.row_number
        data["check"] = error.check
    return data


def handle_amazon_import(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``orders.amazon.import`` for the export at ``path``.

    Args:
        context: The handler context.
        params: The request params.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for invalid params, before any task starts.
    """
    path = read_amazon_import_params(params)
    importer = context.services.import_amazon_export

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Run the import and return its counts; map an export defect to -32004."""
        try:
            result = importer(path, progress, token)
        except AmazonExportError as error:
            raise RpcError(INPUT_PARSE_ERROR, data=export_error_data(error)) from error
        return serialize_import_result(result)

    return context.tasks.begin(operation)


# Method table of this module, merged into the dispatcher's table.
AMAZON_ORDER_HANDLERS: dict[str, Handler] = {
    "orders.amazon.import": handle_amazon_import,
}
