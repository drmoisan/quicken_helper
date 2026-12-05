"""Handlers of ``settings.get``, ``settings.update``, and ``storage.status``.

The three methods are synchronous, non-control methods: the dispatcher's busy
gate returns -32007 while a task runs. Each handler reads its params, calls one
injected ``SidecarServices`` callable, and serializes the result.

- ``settings.get``: ``{"settings", "source", "errors"}``; -32003 when the file
  exists but cannot be read.
- ``settings.update``: ``{"settings"}``; -32602 with ``data.param``
  ``changes.<dotted key>`` for an invalid change; -32003 for a write failure.
  A successful update drops the cached orders backend, so the next
  ``orders.*`` request rebuilds it from the current settings and storage.
- ``storage.status``: the status object; ``refresh`` defaults to ``false``.

The protocol ``settings`` document omits the store's preserved unknown
top-level keys, and no result or error holds a secret.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, cast

from quicken_helper.settings.store import SettingsIOError
from quicken_helper.settings.validation import (
    SettingsValidationError,
    settings_to_document,
)
from quicken_helper.sidecar.context import Handler, HandlerContext
from quicken_helper.sidecar.framing import IO_ERROR, JsonObject, RpcError
from quicken_helper.sidecar.payloads import ParamReader, invalid_param, read_no_params

if TYPE_CHECKING:
    from quicken_helper.settings.model import Settings
    from quicken_helper.storage.selection import StorageStatus


def serialize_settings(settings: Settings) -> JsonObject:
    """Return the protocol ``settings`` document without preserved extra keys.

    Args:
        settings: The effective settings.

    Returns:
        JsonObject: The closed ``common.schema.json#/$defs/settings`` document.
    """
    return settings_to_document(replace(settings, extra={}))


def serialize_storage_status(status: StorageStatus) -> JsonObject:
    """Return the ``storage.status`` result object.

    Args:
        status: The storage status.

    Returns:
        JsonObject: ``engine``, ``state``, ``detail``, ``schema_versions``,
        and ``credential_store``.
    """
    return {
        "engine": status.engine,
        "state": status.state,
        "detail": status.detail,
        # One object per applied migration version, in status order.
        "schema_versions": [
            {"package": version.package, "version": version.version}
            for version in status.schema_versions
        ],
        "credential_store": status.credential_store,
    }


def _io_error(error: SettingsIOError) -> RpcError:
    """Return the -32003 error of a settings file failure.

    Args:
        error: The settings I/O error (its message names no secret).

    Returns:
        RpcError: ``IO_ERROR`` with ``data = {"reason"}``.
    """
    return RpcError(IO_ERROR, data={"reason": str(error)})


def read_changes(params: JsonObject) -> dict[str, object]:
    """Read the only param ``changes`` of ``settings.update``.

    Args:
        params: The request params.

    Returns:
        dict[str, object]: The partial settings document.

    Raises:
        RpcError: -32602 for an unknown param, a missing ``changes``, or a
            ``changes`` value that is not an object.
    """
    reader = ParamReader(params, ("changes",))
    if not reader.has("changes"):
        raise invalid_param("changes", "missing required param")
    value = cast("object", params["changes"])
    if not isinstance(value, dict):
        raise invalid_param("changes", "must be an object")
    return cast("dict[str, object]", value)


def read_refresh(params: JsonObject) -> bool:
    """Read ``storage.status`` ``refresh`` (default ``false``); -32602 otherwise."""
    return ParamReader(params, ("refresh",)).flag("refresh", False)


def handle_settings_get(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return the effective settings, their source, and any file errors.

    Args:
        context: The handler context.
        params: The request params (none accepted).

    Returns:
        JsonObject: ``{"settings", "source", "errors"}``.

    Raises:
        RpcError: -32602 for any param; -32003 when the file cannot be read.
    """
    read_no_params(params)
    try:
        snapshot = context.services.read_settings()
    except SettingsIOError as error:
        raise _io_error(error) from None
    return {
        "settings": serialize_settings(snapshot.settings),
        "source": snapshot.source,
        # One object per validation error of an invalid file.
        "errors": [
            {"field": item.field, "reason": item.reason} for item in snapshot.errors
        ],
    }


def handle_settings_update(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Apply a partial change set and return the updated settings.

    After a successful update the cached orders backend is dropped, so the
    next ``orders.*`` request rebuilds it from the current storage selector and
    ``orders.sync_start_date``; a failed update keeps it.

    Args:
        context: The handler context.
        params: ``{"changes": <settings_changes>}``.

    Returns:
        JsonObject: ``{"settings"}``.

    Raises:
        RpcError: -32602 with ``data.param`` ``changes.<dotted key>`` for the
            first invalid field; -32003 when the write fails.
    """
    changes = read_changes(params)
    try:
        snapshot = context.services.update_settings(changes)
    except SettingsValidationError as error:
        first = error.errors[0]
        raise invalid_param(f"changes.{first.field}", first.reason) from None
    except SettingsIOError as error:
        raise _io_error(error) from None
    # The cached orders backend holds the storage database and the
    # orders.sync_start_date read when it was built; dropping it after a
    # successful update makes the next orders.* request rebuild it from the
    # current storage selector and settings. A failed update raised above and
    # keeps the backend, because the stored settings did not change.
    context.state.drop_orders_backend()
    return {"settings": serialize_settings(snapshot.settings)}


def handle_storage_status(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return the storage status, re-probing once when ``refresh`` is true.

    Args:
        context: The handler context.
        params: ``{"refresh"?: boolean}``.

    Returns:
        JsonObject: The status object.

    Raises:
        RpcError: -32602 for an unknown param or a non-boolean ``refresh``.
    """
    refresh = read_refresh(params)
    return serialize_storage_status(context.services.storage_status(refresh))


SETTINGS_HANDLERS: dict[str, Handler] = {
    "settings.get": handle_settings_get,
    "settings.update": handle_settings_update,
    "storage.status": handle_storage_status,
}
