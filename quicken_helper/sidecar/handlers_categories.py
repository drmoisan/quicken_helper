"""Handlers of the six ``categories.*`` sidecar methods.

The methods are synchronous, non-control methods: the dispatcher's busy gate
returns -32007 while a task runs. The category services are built on the first
``categories.*`` call through ``SidecarServices.open_category_services`` and
cached in ``SidecarState.categories``; the handshake builds nothing.

- ``categories.definition.status``: active version, working copy path, and the
  last validation.
- ``categories.definition.reload``: re-reads the working copy; invalid content is
  a normal result with ``accepted`` false.
- ``categories.definition.validation``: the last validation result.
- ``categories.versions.list``: recorded versions, newest first.
- ``categories.profile.get``: the stored profile and its validation.
- ``categories.profile.set``: validates, saves, and returns the profile; -32602
  names the first failing path.

``DefinitionIOError`` and ``OSError`` map to -32003. ``StorageUnavailableError``
maps to -32002 ``invalid_state`` with ``data.required`` ``storage``; it can come
from the first build of the definition configuration or from a version-store
operation, so only the four definition and version methods can answer it. The
profile methods read only ``services.profile_store``, which needs no storage.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from quicken_helper.categories.binding import StorageUnavailableError
from quicken_helper.categories.profile import FamilyProfile
from quicken_helper.categories.working_copy import DefinitionIOError
from quicken_helper.sidecar.foundation_services import storage_error_to_rpc
from quicken_helper.sidecar.framing import IO_ERROR, RpcError
from quicken_helper.sidecar.payloads import read_no_params
from quicken_helper.sidecar.payloads_categories import (
    profile_issue_error,
    read_profile_param,
    serialize_active,
    serialize_profile,
    serialize_validation,
    serialize_version,
)

if TYPE_CHECKING:
    from quicken_helper.categories.binding import CategoryServices
    from quicken_helper.sidecar.context import Handler, HandlerContext
    from quicken_helper.sidecar.framing import JsonObject


def category_services(context: HandlerContext) -> CategoryServices:
    """Return the cached category services, building them on first use.

    Args:
        context: The handler context whose state caches the services.

    Returns:
        The category services of this sidecar process.
    """
    state = context.state
    # Build once per process; later calls reuse the cached services.
    if state.categories is None:
        state.categories = context.services.open_category_services()
    return state.categories


def _io_reason(error: Exception) -> str:
    """Return a reason that names the failure without a host path.

    Args:
        error: A ``DefinitionIOError`` or an ``OSError``.

    Returns:
        The ``DefinitionIOError`` message, or the ``OSError`` type and strerror.
    """
    # OSError text can carry an absolute path, so only its type and strerror are used.
    if isinstance(error, OSError):
        return f"{type(error).__name__}: {error.strerror or 'file operation failed'}"
    return str(error)


def _with_services(
    context: HandlerContext, action: Callable[[CategoryServices], JsonObject]
) -> JsonObject:
    """Run ``action`` on the category services, mapping failures to RPC errors.

    Args:
        context: The handler context.
        action: Builds the result from the services.

    Returns:
        The result of ``action``.

    Raises:
        RpcError: -32003 when building the services or ``action`` raises
            ``DefinitionIOError`` or ``OSError``; -32002 with ``required``
            ``storage`` when the configuration build or a version-store
            operation raises ``StorageUnavailableError``.
    """
    try:
        return action(category_services(context))
    except StorageUnavailableError as error:
        raise storage_error_to_rpc(error) from None
    except (DefinitionIOError, OSError) as error:
        raise RpcError(IO_ERROR, data={"reason": _io_reason(error)}) from None


def _status(services: CategoryServices) -> JsonObject:
    """Return the ``categories.definition.status`` result."""
    configuration = services.configuration
    return {
        "active": serialize_active(configuration.active),
        "working_copy_path": configuration.working_copy_path.as_posix(),
        "last_validation": serialize_validation(configuration.last_validation),
    }


def _reload(services: CategoryServices) -> JsonObject:
    """Return the ``categories.definition.reload`` result."""
    outcome = services.configuration.reload()
    return {
        "accepted": outcome.accepted,
        "active": serialize_active(outcome.active),
        "validation": serialize_validation(outcome.validation),
    }


def _validation(services: CategoryServices) -> JsonObject:
    """Return the ``categories.definition.validation`` result."""
    return serialize_validation(services.configuration.last_validation)


def _versions(services: CategoryServices) -> JsonObject:
    """Return the ``categories.versions.list`` result, newest first."""
    # One definition_version per recorded version, in the store's order.
    versions = [
        serialize_version(record) for record in services.configuration.list_versions()
    ]
    return {"versions": versions}


def _profile_get(services: CategoryServices) -> JsonObject:
    """Return the ``categories.profile.get`` result."""
    result = services.profile_store.load()
    profile = result.profile or FamilyProfile.empty()
    return {
        "profile": serialize_profile(profile),
        "validation": serialize_validation(result.validation),
    }


def handle_definition_status(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return the active definition, the working copy path, and the last validation.

    Args:
        context: The handler context.
        params: The request params (none accepted).

    Returns:
        ``{"active", "working_copy_path", "last_validation"}``.

    Raises:
        RpcError: -32602 for any param; -32003 on a file failure; -32002
            with ``required`` ``storage`` while storage is not ready.
    """
    read_no_params(params)
    return _with_services(context, _status)


def handle_definition_reload(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Re-read the working copy; invalid content returns ``accepted`` false.

    Args:
        context: The handler context.
        params: The request params (none accepted).

    Returns:
        ``{"accepted", "active", "validation"}``.

    Raises:
        RpcError: -32602 for any param; -32003 on a file failure; -32002
            with ``required`` ``storage`` while storage is not ready.
    """
    read_no_params(params)
    return _with_services(context, _reload)


def handle_definition_validation(
    context: HandlerContext, params: JsonObject
) -> JsonObject:
    """Return the validation result of the last working-copy load.

    Args:
        context: The handler context.
        params: The request params (none accepted).

    Returns:
        The ``validation_result`` object.

    Raises:
        RpcError: -32602 for any param; -32003 on a file failure; -32002
            with ``required`` ``storage`` while storage is not ready.
    """
    read_no_params(params)
    return _with_services(context, _validation)


def handle_versions_list(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return the recorded definition versions, newest first.

    Args:
        context: The handler context.
        params: The request params (none accepted).

    Returns:
        ``{"versions": [definition_version]}``.

    Raises:
        RpcError: -32602 for any param; -32003 on a file failure; -32002
            with ``required`` ``storage`` while storage is not ready.
    """
    read_no_params(params)
    return _with_services(context, _versions)


def handle_profile_get(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return the stored family profile and its validation.

    Args:
        context: The handler context.
        params: The request params (none accepted).

    Returns:
        ``{"profile", "validation"}``; an invalid file yields the empty profile.

    Raises:
        RpcError: -32602 for any param; -32003 when the file cannot be read.
    """
    read_no_params(params)
    return _with_services(context, _profile_get)


def handle_profile_set(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Validate and save the family profile and return it as stored.

    Args:
        context: The handler context.
        params: ``{"profile": <family_profile>}``.

    Returns:
        ``{"profile"}``.

    Raises:
        RpcError: -32602 naming ``profile`` or ``profile.<first failing path>``;
            -32003 when the file cannot be written.
    """
    raw = read_profile_param(params)

    def save(services: CategoryServices) -> JsonObject:
        """Validate ``raw``, save it, and return the stored profile."""
        result = services.profile_store.parse(raw)
        # An invalid profile is rejected before anything is written.
        if result.profile is None:
            raise profile_issue_error(result.validation)
        services.profile_store.save(result.profile)
        return {"profile": serialize_profile(result.profile)}

    return _with_services(context, save)


CATEGORY_HANDLERS: dict[str, Handler] = {
    "categories.definition.reload": handle_definition_reload,
    "categories.definition.status": handle_definition_status,
    "categories.definition.validation": handle_definition_validation,
    "categories.profile.get": handle_profile_get,
    "categories.profile.set": handle_profile_set,
    "categories.versions.list": handle_versions_list,
}
