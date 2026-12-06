"""Handlers of the ``orders.sync.*`` methods of the sidecar protocol.

Methods (spec ``### Sidecar methods``):

- ``orders.sync.submit`` (main process only, long-running): the task builds the
  retailer adapter over every capture before any import. An unknown payload
  shape or capture rule fails the task with -32004 and ``data`` exactly
  ``{"retailer", "reason", "rule"}``; the value-free shape report is logged at
  warning level and stored in the sync history only (D9). Otherwise the child 3
  import service runs once with the sync start date read at call time, the
  history row records the success, and the result holds the seven counts and
  at most 200 not-imported entries (D14).
- ``orders.sync.status``: one entry per retailer from the sync history, the
  settings, and the credential store, holding no secret.
- ``orders.sync.login_secret`` (main process only): the stored login when the
  opt-in is on and both values are stored, else ``{"enabled": false}``.
- ``orders.sync.set_login`` and ``orders.sync.clear_login``: the stored-login
  steps of ``order_sync_login``.

Every method answers -32002 when storage or the credential store is
unavailable. Log lines hold identifiers, counts, reason codes, and the shape
report only; no capture body, user name, or password is logged.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, cast

from quicken_helper.credentials.store import CredentialStoreUnavailableError
from quicken_helper.orders.adapters.capture_orders import (
    Capture,
    CaptureOrderAdapter,
    CaptureRule,
    UnknownRuleError,
)
from quicken_helper.orders.adapters.shape_report import build_shape_report
from quicken_helper.orders.adapters.strict_readers import (
    UnknownShapeError,
    decode_json,
    extract_embedded_json,
)
from quicken_helper.orders.adapters.sync_history import (
    NOT_IMPORTED_CAP,
    SyncCounts,
    SyncHistoryEntry,
    SyncHistoryRepository,
)
from quicken_helper.orders.adapters.target import keys as target_keys
from quicken_helper.orders.adapters.target.adapter import TargetAdapter
from quicken_helper.orders.adapters.walmart import keys as walmart_keys
from quicken_helper.orders.adapters.walmart.adapter import WalmartAdapter
from quicken_helper.orders.import_service import OrderImportService
from quicken_helper.sidecar.foundation_services import storage_error_to_rpc
from quicken_helper.sidecar.framing import (
    INPUT_PARSE_ERROR,
    INVALID_STATE,
    JsonObject,
    RpcError,
)
from quicken_helper.sidecar.order_sync_login import (
    clear_login,
    login_status,
    read_login,
    retailer_username_key,
    store_login,
)
from quicken_helper.sidecar.order_sync_payloads import (
    read_retailer_param,
    read_set_login_params,
    read_sync_submit_params,
)
from quicken_helper.sidecar.payloads import read_no_params
from quicken_helper.storage.errors import StorageUnavailableError

if TYPE_CHECKING:
    from quicken_helper.credentials.store import CredentialStore
    from quicken_helper.settings.model import RetailerId, Settings
    from quicken_helper.sidecar.context import Handler, HandlerContext
    from quicken_helper.sidecar.tasks import DeferredStart
    from quicken_helper.utilities.progress import CancellationToken, ProgressReporter

__all__ = ["ORDER_SYNC_HANDLERS", "UNKNOWN_RULE", "UNKNOWN_SHAPE"]

log = logging.getLogger(__name__)

UNKNOWN_SHAPE = "unknown_shape"
UNKNOWN_RULE = "unknown_rule"

# The adapter and capture rules of each sync retailer.
_ADAPTERS: Mapping[str, Callable[[Sequence[Capture]], CaptureOrderAdapter]] = {
    target_keys.RETAILER: TargetAdapter,
    walmart_keys.RETAILER: WalmartAdapter,
}
_RULES: Mapping[str, Mapping[str, CaptureRule]] = {
    target_keys.RETAILER: target_keys.CAPTURE_RULES,
    walmart_keys.RETAILER: walmart_keys.CAPTURE_RULES,
}


def _sync_history(context: HandlerContext) -> SyncHistoryRepository:
    """Return the sync-history repository; -32002 (``storage``) when storage is down.

    Args:
        context: The handler context.

    Returns:
        SyncHistoryRepository: The repository over the storage database.

    Raises:
        RpcError: -32002 with ``required`` ``storage``.
    """
    try:
        return context.services.sync_history()
    except StorageUnavailableError as error:
        raise storage_error_to_rpc(error) from error


def _credential_error() -> RpcError:
    """Return the -32002 error of an unreachable credential store."""
    return RpcError(INVALID_STATE, data={"required": "credential_store"})


def _credential_store(context: HandlerContext, retailer: RetailerId) -> CredentialStore:
    """Return the credential store after one read that proves it is reachable.

    The probe reads the retailer's user-name entry, so an unreachable vault is
    reported before any settings change or write.

    Args:
        context: The handler context.
        retailer: The retailer whose entry is probed.

    Returns:
        CredentialStore: The reachable store.

    Raises:
        RpcError: -32002 with ``required`` ``credential_store``.
    """
    try:
        store = context.services.credential_store()
        store.get(retailer_username_key(retailer))
    except CredentialStoreUnavailableError:
        raise _credential_error() from None
    return store


def _failing_capture(
    factory: Callable[[Sequence[Capture]], CaptureOrderAdapter],
    captures: Sequence[Capture],
) -> Capture:
    """Return the first capture whose own parse raises ``UnknownShapeError``.

    Called after the whole submission failed with ``UnknownShapeError``, so at
    least one capture fails; when none of the others does, it is the last one.

    Args:
        factory: The retailer adapter class.
        captures: The submitted captures (at least one).

    Returns:
        Capture: The failing capture.
    """
    # Parse each capture alone in order; the first that fails is the culprit.
    for capture in captures[:-1]:
        try:
            factory([capture])
        except UnknownShapeError:
            return capture
    return captures[-1]


def _shape_report(
    rules: Mapping[str, CaptureRule], capture: Capture
) -> list[dict[str, str]]:
    """Return the value-free shape report of a capture body (P5).

    Args:
        rules: The retailer's capture rules.
        capture: The capture that failed (its rule is known).

    Returns:
        list[dict[str, str]]: The ``{path, type}`` entries; empty when the body
        cannot be decoded at all.
    """
    rule = rules[capture.rule]
    try:
        # An html rule reports its embedded block; a json rule its whole body.
        value = (
            extract_embedded_json(capture.body, rule.marker)
            if rule.marker is not None
            else decode_json(capture.body)
        )
    except UnknownShapeError:
        return []
    return build_shape_report(value)


def _submit_failure(
    history: SyncHistoryRepository,
    retailer: str,
    reason: str,
    rule: str,
    report: list[dict[str, str]],
) -> RpcError:
    """Record a failed submission and return its -32004 task error.

    Args:
        history: The sync-history repository.
        retailer: The retailer identifier.
        reason: ``unknown_shape`` or ``unknown_rule``.
        rule: The capture rule identifier of the failing capture.
        report: The value-free shape report (empty for an unknown rule).

    Returns:
        RpcError: -32004 with ``data`` exactly ``{"retailer", "reason", "rule"}``.
    """
    history.record_failure(retailer, INPUT_PARSE_ERROR, reason, rule, report)
    return RpcError(
        INPUT_PARSE_ERROR, data={"retailer": retailer, "reason": reason, "rule": rule}
    )


def handle_sync_submit(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``orders.sync.submit``: parse every capture, then import once.

    Args:
        context: The handler context.
        params: ``{"retailer", "captured_at", "captures"}``.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for invalid params; -32002 when storage is not ready.
    """
    submitted = read_sync_submit_params(params)
    backend = context.state.require_orders(context.services.orders_backend)
    history = _sync_history(context)
    sync_start = context.services.read_settings().settings.orders.sync_start_date
    retailer = submitted.retailer
    factory = _ADAPTERS[retailer]

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Parse every capture, import the built orders, and record the history."""
        # Parsing runs before any import, so an unknown shape or rule stores
        # no order of the submission.
        try:
            adapter = factory(submitted.captures)
        except UnknownShapeError:
            failing = _failing_capture(factory, submitted.captures)
            report = _shape_report(_RULES[retailer], failing)
            log.warning(
                "Unknown payload shape: retailer=%s rule=%s shape=%s",
                retailer,
                failing.rule,
                json.dumps(report),
            )
            raise _submit_failure(
                history, retailer, UNKNOWN_SHAPE, failing.rule, report
            ) from None
        except UnknownRuleError as error:
            log.warning("Unknown capture rule: retailer=%s", retailer)
            raise _submit_failure(
                history, retailer, UNKNOWN_RULE, error.rule, []
            ) from None
        summary = OrderImportService(backend.orders, sync_start=sync_start).import_from(
            adapter, progress=progress, cancellation=token
        )
        reported = adapter.not_imported
        counts = SyncCounts(
            orders_parsed=summary.read_count + len(reported),
            orders_created=summary.inserted_count,
            orders_updated=summary.updated_count,
            orders_unchanged=summary.unchanged_count,
            orders_before_start_date=summary.skipped_before_start_count,
            orders_not_imported=len(reported),
        )
        history.record_success(retailer, submitted.captured_at, counts, reported)
        log.info(
            "Sync submission imported: retailer=%s counts=%s",
            retailer,
            json.dumps(counts.to_json()),
        )
        return {
            "retailer": retailer,
            **counts.to_json(),
            # The result lists at most 200 entries; the count keeps every one.
            "not_imported": [entry.to_json() for entry in reported[:NOT_IMPORTED_CAP]],
        }

    return context.tasks.begin(operation)


def _status_entry(
    entry: SyncHistoryEntry, settings: Settings, store: CredentialStore
) -> JsonObject:
    """Return the ``orders.sync.status`` entry of one retailer.

    Args:
        entry: The retailer's sync history.
        settings: The current settings.
        store: The credential store (read for presence only).

    Returns:
        JsonObject: The entry; it holds no stored user name or password.
    """
    retailer = cast("RetailerId", entry.retailer)
    login = login_status(store, settings, retailer)
    # The last result exists only once a submission succeeded.
    last_result: JsonObject | None = (
        None
        if entry.counts is None
        else {**entry.counts.to_json(), "not_imported": list(entry.not_imported)}
    )
    # The last error exists only after a failure that no success has cleared.
    last_error: JsonObject | None = (
        None
        if entry.last_error_code is None
        else {
            "code": entry.last_error_code,
            "reason": entry.last_error_reason,
            "rule": entry.last_error_rule,
        }
    )
    return {
        "retailer": entry.retailer,
        "last_success_at": entry.last_success_at,
        "last_result": last_result,
        "last_error": last_error,
        "sync_start_date": settings.orders.sync_start_date.isoformat(),
        "store_password": login.store_password,
        "login_stored": login.login_stored,
    }


def handle_sync_status(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``orders.sync.status``: one entry per sync retailer.

    Args:
        context: The handler context.
        params: No params are accepted.

    Returns:
        JsonObject: ``{"retailers": [...]}``.

    Raises:
        RpcError: -32602 for any param; -32002 when storage or the credential
            store is unavailable.
    """
    read_no_params(params)
    entries = _sync_history(context).read_all()
    store = _credential_store(context, "target")
    settings = context.services.read_settings().settings
    try:
        # Build each retailer's entry; the store is read for presence only.
        retailers = [_status_entry(entry, settings, store) for entry in entries]
    except CredentialStoreUnavailableError:
        raise _credential_error() from None
    return {"retailers": retailers}


def handle_login_secret(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``orders.sync.login_secret`` for the main-process form fill.

    Args:
        context: The handler context.
        params: ``{"retailer"}``.

    Returns:
        JsonObject: ``{"enabled": false}`` or
        ``{"enabled": true, "username", "password"}``.

    Raises:
        RpcError: -32602 for invalid params; -32002 when the credential store
            is unavailable.
    """
    retailer = cast("RetailerId", read_retailer_param(params))
    store = _credential_store(context, retailer)
    settings = context.services.read_settings().settings
    try:
        login = read_login(store, settings, retailer)
    except CredentialStoreUnavailableError:
        raise _credential_error() from None
    if login is None:
        return {"enabled": False}
    return {"enabled": True, "username": login.username, "password": login.password}


def handle_set_login(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Turn the opt-in on and store the user name and password of one retailer.

    Args:
        context: The handler context.
        params: ``{"retailer", "username", "password"}``.

    Returns:
        JsonObject: ``{"stored": true}``.

    Raises:
        RpcError: -32602 for invalid params; -32002 when the credential store
            is unavailable.
    """
    login = read_set_login_params(params)
    retailer = cast("RetailerId", login.retailer)
    store = _credential_store(context, retailer)
    try:
        store_login(
            context.services.update_settings,
            store,
            retailer,
            username=login.username,
            password=login.password,
        )
    except CredentialStoreUnavailableError:
        raise _credential_error() from None
    log.info("Stored login updated: retailer=%s", retailer)
    return {"stored": True}


def handle_clear_login(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Turn the opt-in off and delete the stored login of one retailer.

    Args:
        context: The handler context.
        params: ``{"retailer"}``.

    Returns:
        JsonObject: ``{"cleared": true}``, also when nothing was stored.

    Raises:
        RpcError: -32602 for invalid params; -32002 when the credential store
            is unavailable.
    """
    retailer = cast("RetailerId", read_retailer_param(params))
    store = _credential_store(context, retailer)
    try:
        clear_login(context.services.update_settings, store, retailer)
    except CredentialStoreUnavailableError:
        raise _credential_error() from None
    log.info("Stored login cleared: retailer=%s", retailer)
    return {"cleared": True}


# Method table of this module, merged into the dispatcher's table.
ORDER_SYNC_HANDLERS: dict[str, Handler] = {
    "orders.sync.clear_login": handle_clear_login,
    "orders.sync.login_secret": handle_login_secret,
    "orders.sync.set_login": handle_set_login,
    "orders.sync.status": handle_sync_status,
    "orders.sync.submit": handle_sync_submit,
}
