"""Handlers of the session and conversion methods of the sidecar protocol.

Methods: ``session.load_qif``, ``session.load_excel``, ``session.save``, and
``convert.run``; all four are long-running.

Flow of every handler: read the params (-32602), check the preconditions
(-32002, SD11), check the output path for ``session.save`` and
``convert.run`` (-32003 ``exists``, SD21), and only then return
``HandlerContext.tasks.begin(operation)``. A rejected request therefore starts
no task and calls no service. The operation calls the injected
``SidecarServices`` and returns the ``task.finished`` result; its exceptions
are mapped by ``tasks.error_for_exception`` (SD8).
"""

from __future__ import annotations

from pathlib import Path

from quicken_helper.controllers.conversion_pipeline import ConversionRequest
from quicken_helper.controllers.data_session import DataSession
from quicken_helper.sidecar.context import Handler, HandlerContext
from quicken_helper.sidecar.framing import (
    INPUT_PARSE_ERROR,
    INVALID_STATE,
    IO_ERROR,
    JsonObject,
    RpcError,
)
from quicken_helper.sidecar.payloads import (
    invalid_param,
    read_convert_params,
    read_load_qif_params,
    read_path_param,
    read_save_params,
    serialize_parse_stats,
)
from quicken_helper.sidecar.tasks import DeferredStart
from quicken_helper.utilities.progress import CancellationToken, ProgressReporter


def check_output_free(context: HandlerContext, path: Path, overwrite: bool) -> None:
    """Reject an existing output path when ``overwrite`` is false (SD21).

    Args:
        context: The handler context; ``services.path_exists`` is called.
        path: The output path.
        overwrite: Whether an existing output may be replaced.

    Returns:
        None.

    Raises:
        RpcError: -32003 with ``data = {"path", "reason": "exists"}``.
    """
    if not overwrite and context.services.path_exists(path):
        raise RpcError(IO_ERROR, data={"path": str(path), "reason": "exists"})


def handle_load_qif(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``session.load_qif`` (SD9, SD10, SD23).

    The operation loads through ``services.load_qif``. A load whose statistics
    hold errors and whose list is empty fails with -32004 and the statistics in
    ``data``, after the QIF fields are reset; any other load succeeds with
    ``{"path", "transaction_count", "stats"}``. Either way the loaded QIF list
    changed, so both match sessions are dropped.

    Args:
        context: The handler context.
        params: ``{"path", "encoding"?}``.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for invalid params.
    """
    request = read_load_qif_params(params)

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Load the QIF file and report its count and statistics."""
        state = context.state
        txns = context.services.load_qif(
            state.data, Path(request.path), request.encoding, progress, token
        )
        state.drop_match_sessions()
        stats = state.data.qif_stats
        # A parse that produced errors and no transaction is a failure (SD9);
        # the fields are reset so that the QIF side reads as not loaded.
        if not txns and stats is not None and stats.has_errors:
            empty = DataSession()
            state.data.qif_path = empty.qif_path
            state.data.qif_txns = empty.qif_txns
            state.data.qif_stats = empty.qif_stats
            raise RpcError(
                INPUT_PARSE_ERROR, data={"stats": serialize_parse_stats(stats)}
            )
        return {
            "path": request.path,
            "transaction_count": len(txns),
            "stats": serialize_parse_stats(stats),
        }

    return context.tasks.begin(operation)


def handle_load_excel(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``session.load_excel`` (SD10, SD23).

    The operation loads through ``services.load_excel``; a ``ValueError`` (a
    missing column) fails with -32004. A successful load drops both match
    sessions and returns ``{"path", "row_count", "group_count",
    "transaction_count"}``.

    Args:
        context: The handler context.
        params: ``{"path"}``.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for invalid params.
    """
    path = read_path_param(params)

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Load the workbook and report its row, group, and transaction counts."""
        state = context.state
        try:
            txns = context.services.load_excel(state.data, Path(path), progress, token)
        except ValueError as error:
            raise RpcError(INPUT_PARSE_ERROR, data={"detail": str(error)}) from error
        state.drop_match_sessions()
        return {
            "path": path,
            "row_count": len(state.data.excel_rows),
            "group_count": len(state.data.excel_groups),
            "transaction_count": len(txns),
        }

    return context.tasks.begin(operation)


def handle_save(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``session.save`` (SD11, SD20, SD21).

    ``merged_qif`` needs a ``MatchSession``: the operation applies the Excel
    splits, selects the matched bank rows (``only_matched``) or all bank rows,
    and writes them as QIF; its result reports ``transfers_skipped``, the number
    of matched transfer transactions that the split application left unchanged.
    ``normalized_excel`` needs a ``CategoryMatchSession`` and a loaded workbook:
    the operation writes the normalized workbook and reports
    ``transactions_written`` and ``transfers_skipped`` as ``None``.

    Args:
        context: The handler context.
        params: ``{"target", "output_path", "only_matched"?, "overwrite"?}``.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for invalid params, -32002 for a missing session or
            workbook, -32003 for an existing output without ``overwrite``.
    """
    request = read_save_params(params)
    state = context.state
    services = context.services
    output = Path(request.output_path)

    # Routing by target: each target has its own precondition and writer, and
    # the preconditions are checked before the output path (-32002 first).
    if request.target == "merged_qif":
        match = state.require_match_session()
        check_output_free(context, output, request.overwrite)

        def write_merged(
            progress: ProgressReporter, token: CancellationToken
        ) -> JsonObject:
            """Apply the Excel splits and write the selected bank rows as QIF.

            Args:
                progress: Progress reporter of the task (unused by this writer).
                token: Cancellation token of the task (unused by this writer).

            Returns:
                JsonObject: ``target``, ``output_path``, ``transactions_written``
                (the number of rows written), and ``transfers_skipped`` (the
                number of transfer pairs the split application left unchanged).
            """
            skipped = services.apply_excel_splits(match)
            rows = (
                services.build_matched_only_txns(match)
                if request.only_matched
                else match.bank_txns
            )
            services.write_qif(rows, output)
            return {
                "target": request.target,
                "output_path": request.output_path,
                "transactions_written": len(rows),
                "transfers_skipped": skipped,
            }

        return context.tasks.begin(write_merged)

    categories = state.require_category_session()
    excel_path = state.data.excel_path
    if excel_path is None:
        raise RpcError(INVALID_STATE, data={"required": "excel_loaded"})
    check_output_free(context, output, request.overwrite)

    def write_normalized(
        progress: ProgressReporter, token: CancellationToken
    ) -> JsonObject:
        """Write the workbook with the mapped category names.

        Args:
            progress: Progress reporter of the task (unused by this writer).
            token: Cancellation token of the task (unused by this writer).

        Returns:
            JsonObject: ``target``, ``output_path``, and ``transactions_written``
            and ``transfers_skipped`` as ``None``, because a workbook write
            counts no transactions.
        """
        services.apply_categories_to_excel(categories, excel_path, output)
        return {
            "target": request.target,
            "output_path": request.output_path,
            "transactions_written": None,
            "transfers_skipped": None,
        }

    return context.tasks.begin(write_normalized)


def handle_convert(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``convert.run`` through the injected conversion pipeline.

    The ``ConversionRequest`` is built synchronously; its ``ValueError`` for
    a value outside an enumeration is -32602 naming that field. The result is
    ``{"output_path", "transactions_written", "stats"}``.

    Args:
        context: The handler context.
        params: The ``convert.run`` params.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for invalid params or an invalid option value,
            -32003 for an existing output without ``overwrite``.
    """
    convert = read_convert_params(params)
    try:
        request = ConversionRequest(
            input_path=Path(convert.input_path),
            output_path=Path(convert.output_path),
            **convert.options,
        )
    except ValueError as error:
        # The message starts with the name of the first invalid field.
        detail = str(error)
        raise invalid_param(detail.split(" ", 1)[0], detail) from error
    check_output_free(context, request.output_path, convert.overwrite)

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Run the pipeline and report the written count and statistics."""
        result = context.services.run_conversion(request, progress, token)
        return {
            "output_path": convert.output_path,
            "transactions_written": len(result.transactions),
            "stats": serialize_parse_stats(result.stats),
        }

    return context.tasks.begin(operation)


# Method table of this module, merged into the dispatcher's table.
SESSION_HANDLERS: dict[str, Handler] = {
    "session.load_qif": handle_load_qif,
    "session.load_excel": handle_load_excel,
    "session.save": handle_save,
    "convert.run": handle_convert,
}
