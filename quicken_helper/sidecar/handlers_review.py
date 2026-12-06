"""Handlers of the seven ``review.*`` methods of the sidecar protocol (SB27).

Methods: ``review.splits.build`` (long-running), ``review.rows.list``,
``review.rows.approve``, ``review.rows.approve_unflagged``,
``review.items.set_category``, ``review.splits.set_tag``, and
``review.settings.set_split_mode``.

Each request builds a ``ReviewService`` over the split review repository of
``SidecarServices.review_repository`` and the upstream sources of the context:
the stored orders and matches of the orders backend, the categorization results
and corrections of ``SidecarServices.categorization``, and the category names of
the active category definition, whose ``content_hash`` is the result version.
The split mode is the settings key ``splits.mode``.

Only ``review.splits.build`` needs a loaded QIF file: it stores the date and
payee of each built transaction from the loaded transaction of the same key, so
the other methods work without one. Its params and preconditions are checked
synchronously; each transaction is built and stored inside the task after a
cancellation check, so a cancelled build keeps the earlier transactions.

Errors (``_mapped_errors``): a storage outage is -32002 with ``required``
``storage``; a failure of a ready database, a settings file, or the category
definition is -32003 with ``data.reason``; an invalid value is -32602; an
unknown key or position and approving a flagged row without splits are -32002.

Logging: the service logs flag reasons with the transaction key only.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING

from quicken_helper.categories.working_copy import DefinitionIOError
from quicken_helper.orders.qif_source import QifTransactionSource
from quicken_helper.settings.store import SettingsIOError
from quicken_helper.settings.validation import SettingsValidationError
from quicken_helper.sidecar.foundation_services import storage_error_to_rpc
from quicken_helper.sidecar.framing import (
    INVALID_STATE,
    IO_ERROR,
    JsonObject,
    RpcError,
)
from quicken_helper.sidecar.handlers_categories import category_services
from quicken_helper.sidecar.payloads import invalid_param
from quicken_helper.sidecar.payloads_review import (
    read_approve_params,
    read_build_params,
    read_no_review_params,
    read_set_category_params,
    read_set_tag_params,
    read_split_mode_params,
    serialize_row,
    serialize_rows,
)
from quicken_helper.splits.errors import (
    ReviewStateError,
    ReviewStorageError,
    ReviewValidationError,
)
from quicken_helper.splits.flags import SplitMode
from quicken_helper.splits.review_records import ReviewSources
from quicken_helper.splits.service import ReviewService
from quicken_helper.splits.upstream import TransactionDetails
from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.utilities.progress import check_cancelled

if TYPE_CHECKING:
    from collections.abc import Set

    from quicken_helper.categorization.records import ItemResult
    from quicken_helper.orders.transactions import SourceTransaction
    from quicken_helper.sidecar.context import Handler, HandlerContext, SidecarState
    from quicken_helper.sidecar.tasks import DeferredStart
    from quicken_helper.utilities.progress import CancellationToken, ProgressReporter

_PROGRESS_LABEL = "Building splits"

# The request param that each review validation reason names.
_REASON_PARAMS: dict[str, str] = {
    "invalid_tag": "tag",
    "empty_category": "category",
    "unknown_category": "category",
    "refund_item": "item_key",
}


@contextmanager
def _mapped_errors() -> Iterator[None]:
    """Map the storage, file, and review failures of the enclosed block.

    Raises:
        RpcError: -32002 with ``required`` ``storage`` for a storage outage;
            -32003 with ``data.reason`` for a database failure of a ready
            store, a settings file failure, or a category definition that
            cannot be read (the type name only, because a message can hold a
            host path); -32602 for an invalid value; -32002 for a request the
            review state does not allow.
    """
    try:
        yield
    except StorageUnavailableError as error:
        raise storage_error_to_rpc(error) from None
    except ReviewStorageError:
        raise RpcError(IO_ERROR, data={"reason": "ReviewStorageError"}) from None
    except SettingsIOError as error:
        # The settings store's message names the operation and the OS reason
        # only, as the settings handlers report it.
        raise RpcError(IO_ERROR, data={"reason": str(error)}) from None
    except (DefinitionIOError, OSError) as error:
        raise RpcError(IO_ERROR, data={"reason": type(error).__name__}) from None
    except ReviewValidationError as error:
        param = _REASON_PARAMS.get(error.reason, "")
        raise invalid_param(param, error.reason) from None
    except ReviewStateError as error:
        raise RpcError(INVALID_STATE, data={"reason": str(error)}) from None


def _service(context: HandlerContext) -> ReviewService:
    """Return a review service over the repository and sources of the context.

    Args:
        context: The handler context.

    Returns:
        The service; the sources read lazily when the service calls them.

    Raises:
        RpcError: -32002 (``storage``) when the orders backend cannot be built.
        StorageUnavailableError: When the review repository cannot be built.
    """
    backend = context.state.require_orders(context.services.orders_backend)
    repository = context.services.categorization().repository
    categories = category_services(context)

    def results() -> tuple[ItemResult, ...]:
        """Return the results of the active category definition version."""
        version = categories.configuration.active.content_hash
        return repository.item_results(version)

    def category_names() -> Set[str]:
        """Return the category names of the active definition (A5)."""
        return categories.configuration.active.definition.category_names()

    sources = ReviewSources(
        orders=backend.orders.list_orders,
        matches=backend.matches.list_matches,
        results=results,
        corrections=repository.corrections,
        category_names=category_names,
        record_correction=repository.record_correction,
    )
    return ReviewService(context.services.review_repository(), sources)


def _split_mode(context: HandlerContext) -> SplitMode:
    """Return the ``splits.mode`` setting.

    Raises:
        SettingsIOError: When the settings file cannot be read.
    """
    return SplitMode(context.services.read_settings().settings.splits.mode)


def _loaded_sources(state: SidecarState) -> dict[str, SourceTransaction]:
    """Return the loaded QIF transactions keyed by transaction key.

    Args:
        state: The session state.

    Returns:
        The keyed source transactions of the loaded file.

    Raises:
        RpcError: -32002 with ``required`` ``qif_loaded`` when no QIF is loaded.
    """
    if state.data.qif_path is None:
        raise RpcError(INVALID_STATE, data={"required": "qif_loaded"})
    keyed = QifTransactionSource.from_transactions(state.data.qif_txns, lines_read=0)
    # Index every loaded transaction by its stable key.
    return {source.key: source for source in keyed.read().transactions}


def handle_build(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``review.splits.build`` over the matched transactions of the loaded QIF.

    Returns:
        DeferredStart: The task reference and its start. The finished result
        holds the ``built``, ``unchanged``, and ``flagged`` counts.

    Raises:
        RpcError: -32602 for a malformed param; -32002 without a loaded QIF,
            without ready storage, or for a listed key that is not a matched
            transaction of the loaded QIF; -32003 for a file failure. Every
            error is raised before a task starts.
    """
    listed = read_build_params(params)
    loaded = _loaded_sources(context.state)
    with _mapped_errors():
        service = _service(context)
        mode = _split_mode(context)
        inputs = service.load_inputs()
    # Only matched transactions of the loaded file can be built.
    buildable = [key for key in inputs.transaction_keys if key in loaded]
    selected = buildable
    if listed is not None:
        # Every listed key must name a buildable transaction.
        if any(key not in buildable for key in listed):
            raise RpcError(INVALID_STATE, data={"reason": "unknown_transaction"})
        wanted = set(listed)
        selected = [key for key in buildable if key in wanted]

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Build and store each selected transaction, counting the outcomes."""
        counts: JsonObject = {"built": 0, "unchanged": 0, "flagged": 0}
        progress.start(len(selected), label=_PROGRESS_LABEL)
        # Each transaction is stored in its own database transaction, so a
        # cancellation keeps every transaction built before it.
        for key in selected:
            check_cancelled(token)
            details = TransactionDetails.from_source(loaded[key])
            with _mapped_errors():
                outcome = service.build_transaction(
                    key, mode=mode, details=details, inputs=inputs
                )
            counts[outcome] += 1
            progress.advance(1)
        progress.finish()
        return counts

    return context.tasks.begin(operation)


def handle_rows_list(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``review.rows.list``: the split mode and every stored row.

    Raises:
        RpcError: -32602 for any param; -32002 without ready storage; -32003
            for a file or database failure.
    """
    read_no_review_params(params)
    with _mapped_errors():
        mode = _split_mode(context)
        rows = _service(context).list_rows()
    return serialize_rows(mode, rows)


def handle_approve(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Approve one row per the SB21 table and return it.

    Raises:
        RpcError: -32602 for a malformed param; -32002 for an unknown key or a
            flagged row without splits; -32003 for a database failure.
    """
    transaction_key = read_approve_params(params)
    with _mapped_errors():
        row = _service(context).approve(transaction_key)
    return {"row": serialize_row(row)}


def handle_approve_unflagged(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Approve every pending row and return the count.

    Raises:
        RpcError: -32602 for any param; -32002 without ready storage; -32003
            for a database failure.
    """
    read_no_review_params(params)
    with _mapped_errors():
        count = _service(context).approve_unflagged()
    return {"approved_count": count}


def handle_set_category(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Record a manual category for one item and return the rebuilt row (SB23).

    Raises:
        RpcError: -32602 for a malformed param, an empty or unknown category,
            or a refund item; -32002 for an unknown key or item; -32003 for a
            file or database failure.
    """
    transaction_key, item_key, category = read_set_category_params(params)
    with _mapped_errors():
        mode = _split_mode(context)
        row = _service(context).set_category(
            transaction_key, item_key, category, mode=mode
        )
    return {"row": serialize_row(row)}


def handle_set_tag(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Set or clear the tag of one split's items and return the rebuilt row.

    Raises:
        RpcError: -32602 for a malformed param or a forbidden tag character;
            -32002 for an unknown key or position; -32003 for a file or
            database failure.
    """
    transaction_key, position, tag = read_set_tag_params(params)
    with _mapped_errors():
        mode = _split_mode(context)
        row = _service(context).set_tag(transaction_key, position, tag, mode=mode)
    return {"row": serialize_row(row)}


def handle_set_split_mode(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Write the ``splits.mode`` setting and return it.

    Raises:
        RpcError: -32602 for a malformed param, an unknown mode, or a rejected
            change; -32003 when the settings file cannot be written.
    """
    mode = read_split_mode_params(params)
    try:
        snapshot = context.services.update_settings({"splits": {"mode": mode.value}})
    except SettingsValidationError as error:
        first = error.errors[0]
        raise invalid_param(f"changes.{first.field}", first.reason) from None
    except SettingsIOError as error:
        raise RpcError(IO_ERROR, data={"reason": str(error)}) from None
    return {"split_mode": snapshot.settings.splits.mode}


# Method table of this module, merged into the dispatcher's table.
REVIEW_HANDLERS: dict[str, Handler] = {
    "review.splits.build": handle_build,
    "review.rows.list": handle_rows_list,
    "review.rows.approve": handle_approve,
    "review.rows.approve_unflagged": handle_approve_unflagged,
    "review.items.set_category": handle_set_category,
    "review.splits.set_tag": handle_set_tag,
    "review.settings.set_split_mode": handle_set_split_mode,
}
