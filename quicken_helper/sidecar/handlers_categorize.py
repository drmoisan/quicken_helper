"""Handlers of the six ``categorize.*`` methods of the sidecar protocol (D12).

Methods: ``categorize.run`` (long-running), ``categorize.results.list``,
``categorize.correction.record``, ``categorize.rules.list``,
``categorize.rules.delete``, and ``categorize.cost.summary``.

Every handler obtains its service through
``context.services.categorization()``. The session-dependent inputs come from
the other services of the context:

- the orders backend gives the stored orders and matches, from which
  ``matched_items`` derives the items of matched transactions;
- the loaded QIF gives the matched transactions themselves, which exclusion
  needs (``categorize.run`` and ``categorize.correction.record`` are -32002
  ``qif_loaded`` without one, and an item whose transaction is not in the
  loaded file is unknown to both);
- the category services give the active definition, its version, and the
  family profile.

Errors: an unknown ``transaction_id``, ``item_ref``, or ``rule_id``, a category
absent from the active definition, a correction for an excluded item, and a
malformed param are -32602 with ``data`` ``{"param", "reason"}``. Storage that
is not ready is -32002 (``storage``); a definition or profile file that cannot
be read is -32003. A run status such as ``api_key_missing`` is result data,
not an error.

Logging (logger ``quicken_helper.sidecar.handlers_categorize``): INFO when a
correction is recorded and when a rule is deleted, with identifiers only. No
record holds an item description, a category, or a credential.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING

from quicken_helper.categories.profile import FamilyProfile
from quicken_helper.categories.working_copy import DefinitionIOError
from quicken_helper.categorization.exclusion import EligibleItem, classify_item
from quicken_helper.categorization.matched_items import (
    MatchedItem,
    matched_items,
    pipeline_items,
)
from quicken_helper.categorization.service import RunInputs
from quicken_helper.orders.qif_source import QifTransactionSource
from quicken_helper.sidecar.foundation_services import storage_error_to_rpc
from quicken_helper.sidecar.framing import (
    INVALID_STATE,
    IO_ERROR,
    JsonObject,
    RpcError,
)
from quicken_helper.sidecar.handlers_categories import category_services
from quicken_helper.sidecar.payloads import invalid_param
from quicken_helper.sidecar.payloads_categorize import (
    read_correction_params,
    read_cost_summary_params,
    read_results_list_params,
    read_rule_delete_params,
    read_rules_list_params,
    read_run_params,
    serialize_correction,
    serialize_cost_summary,
    serialize_item_result,
    serialize_rule,
    serialize_run_result,
)
from quicken_helper.storage.errors import StorageUnavailableError

if TYPE_CHECKING:
    from quicken_helper.categories.working_copy import ActiveDefinition
    from quicken_helper.categorization.pipeline import PipelineItem
    from quicken_helper.data_model.interfaces import ITransaction
    from quicken_helper.sidecar.context import Handler, HandlerContext, SidecarState
    from quicken_helper.sidecar.tasks import DeferredStart
    from quicken_helper.utilities.progress import CancellationToken, ProgressReporter

logger = logging.getLogger(__name__)

_PROGRESS_LABEL = "Categorizing"


@contextmanager
def _mapped_errors() -> Iterator[None]:
    """Map storage and file failures of the enclosed block to RPC errors.

    Raises:
        RpcError: -32002 with ``required`` ``storage`` for a storage outage;
            -32003 with the exception type for a definition or profile file
            that cannot be read (the message is omitted, because it can hold
            a host path).
    """
    try:
        yield
    except StorageUnavailableError as error:
        raise storage_error_to_rpc(error) from None
    except (DefinitionIOError, OSError) as error:
        raise RpcError(IO_ERROR, data={"reason": type(error).__name__}) from None


def _matched(context: HandlerContext) -> tuple[MatchedItem, ...]:
    """Return the items of every matched order from the orders backend.

    Raises:
        RpcError: -32002 (``storage``) when storage is not ready.
    """
    backend = context.state.require_orders(context.services.orders_backend)
    return matched_items(backend.orders.list_orders(), backend.matches.list_matches())


def _loaded_transactions(state: SidecarState) -> dict[str, ITransaction]:
    """Return the loaded QIF transactions by transaction key.

    Raises:
        RpcError: -32002 with ``required`` ``qif_loaded`` when no QIF is loaded.
    """
    if state.data.qif_path is None:
        raise RpcError(INVALID_STATE, data={"required": "qif_loaded"})
    loaded = state.data.qif_txns
    keyed = QifTransactionSource.from_transactions(loaded, lines_read=0).read()
    # The source keeps the input order, so each key pairs with its transaction.
    return {
        source.key: transaction
        for source, transaction in zip(keyed.transactions, loaded, strict=True)
    }


def _active(context: HandlerContext) -> ActiveDefinition:
    """Return the active category definition with its version."""
    return category_services(context).configuration.active


def _profile(context: HandlerContext) -> FamilyProfile:
    """Return the stored family profile, or the empty profile when none is valid."""
    loaded = category_services(context).profile_store.load().profile
    return loaded if loaded is not None else FamilyProfile.empty()


def _session_items(context: HandlerContext) -> list[PipelineItem]:
    """Return the matched items whose transaction is in the loaded QIF.

    Raises:
        RpcError: -32002 without a loaded QIF or ready storage.
    """
    transactions = _loaded_transactions(context.state)
    return pipeline_items(_matched(context), transactions)


class _ProgressBridge:
    """Forwards the service's (done, total) reports to a ``ProgressReporter``.

    The service reports absolute counts; a reporter takes ``start`` once and
    then increments. ``close`` calls ``finish`` only after a ``start``, as the
    reporter contract requires.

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
        """Report that ``done`` of ``total`` items are answered.

        Args:
            done: The number of items answered so far.
            total: The number of items that need a request.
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


def handle_run(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``categorize.run`` over the items of matched transactions.

    Returns:
        DeferredStart: The task reference and its start. The finished result
        is the D12 ``finished_result``; a cancelled run finishes with status
        ``cancelled`` and keeps the results obtained so far.

    Raises:
        RpcError: -32602 for a malformed param or an unknown transaction
            identifier; -32002 without a loaded QIF or ready storage; -32003
            when the definition or the profile cannot be read.
    """
    transaction_ids = read_run_params(params)
    with _mapped_errors():
        items = _session_items(context)
        active = _active(context)
        profile = _profile(context)
    if transaction_ids is not None:
        # Collect the transactions that the matched items name.
        known = {item.transaction_id for item in items}
        # Every listed transaction must be a matched, loaded transaction.
        if any(transaction_id not in known for transaction_id in transaction_ids):
            raise invalid_param("transaction_ids", "unknown_transaction")
    service = context.services.categorization()
    inputs = RunInputs(items, active.definition, active.content_hash, profile)

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Run the categorizer and return its finished result."""
        bridge = _ProgressBridge(progress)

        def is_cancelled() -> bool:
            """Return whether ``task.cancel`` was requested."""
            return token.is_cancelled

        try:
            with _mapped_errors():
                result = service.run(
                    inputs,
                    transaction_ids=transaction_ids,
                    progress=bridge,
                    is_cancelled=is_cancelled,
                )
        finally:
            bridge.close()
        return serialize_run_result(result)

    return context.tasks.begin(operation)


def handle_results_list(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``categorize.results.list``: the stored results of one transaction.

    Every stored result of the active definition version is listed: decided,
    flagged, and excluded items alike.

    Raises:
        RpcError: -32602 for a malformed param or a transaction that no stored
            match names; -32002 when storage is not ready.
    """
    transaction_id = read_results_list_params(params)
    with _mapped_errors():
        matched = _matched(context)
        # The transaction is known when at least one matched item names it.
        if all(item.transaction_id != transaction_id for item in matched):
            raise invalid_param("transaction_id", "unknown_transaction")
        version = _active(context).content_hash
        repository = context.services.categorization().repository
        results = repository.item_results(version, transaction_id=transaction_id)
    # The stored result holds no description; it comes from the order.
    descriptions = {
        item.candidate.item_ref: item.candidate.description for item in matched
    }
    return {
        "transaction_id": transaction_id,
        # One entry per stored result, sorted by item reference.
        "items": [
            serialize_item_result(result, descriptions.get(result.item_ref, ""))
            for result in results
        ],
    }


def handle_correction_record(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Record a manual correction and create or replace its learned rule.

    Raises:
        RpcError: -32602 for a malformed param, an unknown ``item_ref``, a
            category absent from the active definition, or an excluded item
            (a transfer, income, or refund item); -32002 without a loaded QIF
            or ready storage.
    """
    item_ref, category = read_correction_params(params)
    with _mapped_errors():
        # Index the session items by reference to find the corrected item.
        items = {item.candidate.item_ref: item for item in _session_items(context)}
        item = items.get(item_ref)
        if item is None:
            raise invalid_param("item_ref", "unknown_item")
        if category not in _active(context).definition.category_names():
            raise invalid_param("category", "unknown_category")
        # Exclusion runs before precedence, so a correction could never apply.
        outcome = classify_item(item.candidate, item.transaction, frozenset())
        if not isinstance(outcome, EligibleItem):
            raise invalid_param("item_ref", "excluded_item")
        repository = context.services.categorization().repository
        record = repository.record_correction(
            item_ref, item.candidate.description, item.candidate.merchant, category
        )
    logger.info(
        "Recorded correction %s with learned rule %s.",
        record.correction_id,
        record.rule_id,
    )
    return serialize_correction(record)


def handle_rules_list(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``categorize.rules.list``: every learned rule in creation order.

    Raises:
        RpcError: -32602 for any param; -32002 when storage is not ready.
    """
    read_rules_list_params(params)
    with _mapped_errors():
        rules = context.services.categorization().repository.list_rules()
    # One entry per stored rule.
    return {"rules": [serialize_rule(rule) for rule in rules]}


def handle_rules_delete(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Delete one learned rule; the correction that created it is kept.

    Raises:
        RpcError: -32602 for a malformed param or an unknown ``rule_id``;
            -32002 when storage is not ready.
    """
    rule_id = read_rule_delete_params(params)
    with _mapped_errors():
        deleted = context.services.categorization().repository.delete_rule(rule_id)
    if not deleted:
        raise invalid_param("rule_id", "unknown_rule")
    logger.info("Deleted learned rule %s.", rule_id)
    return {"deleted": True}


def handle_cost_summary(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``categorize.cost.summary``: the latest runs and the totals.

    Raises:
        RpcError: -32602 for a malformed or out-of-range ``limit``; -32002
            when storage is not ready.
    """
    limit = read_cost_summary_params(params)
    with _mapped_errors():
        summary = context.services.categorization().repository.cost_summary(limit)
    return serialize_cost_summary(summary)


# Method table of this module, merged into the dispatcher's table.
CATEGORIZE_HANDLERS: dict[str, Handler] = {
    "categorize.run": handle_run,
    "categorize.results.list": handle_results_list,
    "categorize.correction.record": handle_correction_record,
    "categorize.rules.list": handle_rules_list,
    "categorize.rules.delete": handle_rules_delete,
    "categorize.cost.summary": handle_cost_summary,
}
