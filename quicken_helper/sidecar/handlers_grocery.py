"""Handlers of the five ``grocery.*`` methods of the sidecar protocol.

Methods: ``grocery.analysis.run`` (long-running), ``grocery.report.get``,
``grocery.lists.get``, ``grocery.lists.correct``, and
``grocery.overrides.status``.

Every handler reads its params first (-32602) and then obtains the grocery
service through ``context.services.grocery_service()``. The factory builds the
service over lazy accessors, so no database, file, or network is reached
before a service operation runs.

Errors: storage that is not ready is -32002 with ``required`` ``storage``,
whether it surfaces from the factory, from a synchronous operation, or inside
the running analysis (the task then finishes ``failed`` with that code). A
list or override file that cannot be read or written is -32003. A correction
that cannot be applied is -32602. The ``disabled`` status of an analysis is
result data, not an error.

Loaded transactions: ``grocery.analysis.run`` passes the loaded QIF
transactions by transaction key to the service, which hands them to the item
source. Without a loaded QIF the mapping is empty; that is not an error.

Logging: this module writes no log record; the service logs counts only.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING

from quicken_helper.grocery.lists import CorrectionError
from quicken_helper.orders.qif_source import QifTransactionSource
from quicken_helper.sidecar.foundation_services import storage_error_to_rpc
from quicken_helper.sidecar.framing import IO_ERROR, JsonObject, RpcError
from quicken_helper.sidecar.payloads import invalid_param
from quicken_helper.sidecar.payloads_grocery import (
    read_analysis_run_params,
    read_lists_correct_params,
    read_lists_get_params,
    read_overrides_status_params,
    read_report_get_params,
    serialize_analysis_result,
    serialize_correction_outcome,
    serialize_lists,
    serialize_override_status,
    serialize_report,
)
from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.utilities.progress import check_cancelled

if TYPE_CHECKING:
    from quicken_helper.data_model.interfaces import ITransaction
    from quicken_helper.sidecar.context import Handler, HandlerContext, SidecarState
    from quicken_helper.sidecar.tasks import DeferredStart
    from quicken_helper.utilities.progress import CancellationToken, ProgressReporter

_PROGRESS_LABEL = "Analyzing groceries"


@contextmanager
def _mapped_errors() -> Iterator[None]:
    """Map storage and file failures of the enclosed block to RPC errors.

    Raises:
        RpcError: -32002 with ``required`` ``storage`` for a storage outage;
            -32003 with the exception type for a list or override file that
            cannot be read or written (the message is omitted, because it can
            hold a host path).
    """
    try:
        yield
    except StorageUnavailableError as error:
        raise storage_error_to_rpc(error) from None
    except OSError as error:
        raise RpcError(IO_ERROR, data={"reason": type(error).__name__}) from None


def loaded_transactions(state: SidecarState) -> dict[str, ITransaction]:
    """Return the loaded QIF transactions by transaction key.

    The keys are the ones ``QifTransactionSource.from_transactions`` assigns,
    which are the keys stored order matches refer to.

    Args:
        state: The session state.

    Returns:
        dict[str, ITransaction]: One entry per loaded transaction; empty when
        no QIF is loaded.
    """
    if state.data.qif_path is None:
        return {}
    loaded = state.data.qif_txns
    keyed = QifTransactionSource.from_transactions(loaded, lines_read=0).read()
    # The source keeps the input order, so each key pairs with its transaction.
    return {
        source.key: transaction
        for source, transaction in zip(keyed.transactions, loaded, strict=True)
    }


class _ProgressBridge:
    """Forwards the service's (done, total) reports to a ``ProgressReporter``.

    Purpose: the service reports absolute counts; a reporter takes ``start``
    once and then increments.

    Usage: pass the instance as the ``progress`` callback of the run and call
    ``close`` when the run ends. ``close`` calls ``finish`` only after a
    ``start``, as the reporter contract requires.

    Attributes:
        _reporter: The task's progress reporter.
        _started: Whether ``start`` was called.
        _done: The count reported so far.
    """

    def __init__(self, reporter: ProgressReporter) -> None:
        """Create a bridge over ``reporter``."""
        self._reporter = reporter
        self._started = False
        self._done = 0

    def __call__(self, done: int, total: int) -> None:
        """Report that ``done`` of ``total`` transactions are stored.

        Args:
            done: The number of transactions stored so far.
            total: The number of transactions to store.
        """
        # The first report opens the run; later ones add the difference.
        if not self._started:
            self._started = True
            self._reporter.start(total, label=_PROGRESS_LABEL)
        if done > self._done:
            self._reporter.advance(done - self._done)
            self._done = done

    def close(self) -> None:
        """Finish the reporter when a run was started."""
        if self._started:
            self._reporter.finish()


def handle_analysis_run(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``grocery.analysis.run`` over the stored grocery items.

    Args:
        context: The handler context.
        params: ``{"date_from"?, "date_to"?, "reanalyze"?}``.

    Returns:
        DeferredStart: The task reference and its start. The finished result
        holds ``status`` (``completed`` or ``disabled``) and the four counts.
        A storage outage inside the run finishes the task ``failed`` with
        -32002.

    Raises:
        RpcError: -32602 for invalid params; -32002 (``storage``) when the
            service cannot be built because storage is not ready.
    """
    request = read_analysis_run_params(params)
    with _mapped_errors():
        service = context.services.grocery_service()
    transactions = loaded_transactions(context.state)

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Run the analysis and return its finished result.

        Args:
            progress: Progress reporter of the task.
            token: Cancellation token of the task, checked before each
                transaction is stored.

        Returns:
            JsonObject: The serialized analysis result.

        Raises:
            OperationCancelledError: When the task was cancelled.
            RpcError: -32002 or -32003 for a storage or file failure.
        """
        bridge = _ProgressBridge(progress)

        def stop_when_cancelled() -> None:
            """Raise when ``task.cancel`` was requested."""
            check_cancelled(token)

        try:
            with _mapped_errors():
                result = service.run(
                    date_from=request.date_range.date_from,
                    date_to=request.date_range.date_to,
                    reanalyze=request.reanalyze,
                    transactions=transactions,
                    progress=bridge,
                    check_cancelled=stop_when_cancelled,
                )
        finally:
            bridge.close()
        return serialize_analysis_result(result)

    return context.tasks.begin(operation)


def handle_report_get(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``grocery.report.get``: totals and transaction rows of a date range.

    Args:
        context: The handler context.
        params: ``{"date_from"?, "date_to"?}``.

    Returns:
        JsonObject: ``totals`` and ``transactions``.

    Raises:
        RpcError: -32602 for invalid params; -32002 when storage is not ready.
    """
    date_range = read_report_get_params(params)
    with _mapped_errors():
        report = context.services.grocery_service().report(
            date_from=date_range.date_from, date_to=date_range.date_to
        )
    return serialize_report(report)


def handle_lists_get(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``grocery.lists.get``: the active lists with their version.

    Raises:
        RpcError: -32602 for any param; -32002 when storage is not ready;
            -32003 when the list file cannot be read.
    """
    read_lists_get_params(params)
    with _mapped_errors():
        view = context.services.grocery_service().lists()
    return serialize_lists(view)


def handle_lists_correct(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Apply ``grocery.lists.correct``: one user correction of the lists.

    Args:
        context: The handler context.
        params: ``{"description", "classification", "canonical"?}``.

    Returns:
        JsonObject: ``version`` (the list version after the correction) and
        ``applied``.

    Raises:
        RpcError: -32602 for invalid params or a correction that cannot be
            applied; -32002 when storage is not ready; -32003 when the list
            file cannot be read or written.
    """
    request = read_lists_correct_params(params)
    with _mapped_errors():
        try:
            outcome = context.services.grocery_service().correct(
                description=request.description,
                classification=request.classification,
                canonical=request.canonical,
            )
        except CorrectionError as error:
            # The message names the rule that refused the correction; it holds
            # no item text.
            raise invalid_param("", str(error)) from None
    return serialize_correction_outcome(outcome)


def handle_overrides_status(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``grocery.overrides.status``: the state of the override table.

    Raises:
        RpcError: -32602 for any param; -32002 when storage is not ready;
            -32003 when the override table cannot be read.
    """
    read_overrides_status_params(params)
    with _mapped_errors():
        status = context.services.grocery_service().overrides_status()
    return serialize_override_status(status)


# Method table of this module, merged into the dispatcher's table.
GROCERY_HANDLERS: dict[str, Handler] = {
    "grocery.analysis.run": handle_analysis_run,
    "grocery.report.get": handle_report_get,
    "grocery.lists.get": handle_lists_get,
    "grocery.lists.correct": handle_lists_correct,
    "grocery.overrides.status": handle_overrides_status,
}
