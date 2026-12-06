"""Tests for ``quicken_helper.sidecar.handlers_settings`` (fake services)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import replace
from datetime import date
from typing import Protocol, cast

import pytest
from jsonschema import Draft202012Validator
from sidecar_harness import (
    QueuedExecutor,
    bank_rows,
    load_schema_registry,
    make_dispatch_harness,
    make_handler_context,
    qif_loader_returning,
)

from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.settings.model import DEFAULT_SETTINGS
from quicken_helper.settings.store import SettingsIOError, SettingsSnapshot
from quicken_helper.settings.validation import FieldError, SettingsValidationError
from quicken_helper.sidecar.context import SidecarServices
from quicken_helper.sidecar.framing import (
    INVALID_PARAMS,
    IO_ERROR,
    JsonObject,
    RpcError,
)
from quicken_helper.sidecar.handlers_settings import (
    SETTINGS_HANDLERS,
    handle_settings_get,
    handle_settings_update,
    handle_storage_status,
    serialize_settings,
)
from quicken_helper.storage.migrations import SchemaVersion
from quicken_helper.storage.selection import StorageStatus

SECRET = "synthetic-secret-value"  # noqa: S105 - test fixture data
SNAPSHOT = SettingsSnapshot(DEFAULT_SETTINGS, "file", ())
STATUS = StorageStatus(
    "postgres",
    "unavailable",
    "connection refused at 127.0.0.1:55432",
    (SchemaVersion("quicken_helper.storage", 1),),
    "available",
)


class ServiceRecorder:
    """Fake settings and storage services that record their calls.

    Attributes:
        calls: ``(service, argument)`` per call.
        snapshot: The snapshot returned by the settings services.
        status: The status returned by ``storage_status``.
        error: Raised by every service when set.
    """

    def __init__(
        self,
        *,
        snapshot: SettingsSnapshot = SNAPSHOT,
        error: Exception | None = None,
    ) -> None:
        """Configure the canned result or error."""
        self.calls: list[tuple[str, object]] = []
        self.snapshot = snapshot
        self.status = STATUS
        self.error = error

    def _check(self) -> None:
        """Raise the configured error, if any."""
        if self.error is not None:
            raise self.error

    def read_settings(self) -> SettingsSnapshot:
        """Record the call and return the snapshot."""
        self.calls.append(("read_settings", None))
        self._check()
        return self.snapshot

    def update_settings(self, changes: Mapping[str, object]) -> SettingsSnapshot:
        """Record the call and return the snapshot."""
        self.calls.append(("update_settings", dict(changes)))
        self._check()
        return self.snapshot

    def storage_status(self, refresh: bool) -> StorageStatus:
        """Record the call and return the status."""
        self.calls.append(("storage_status", refresh))
        self._check()
        return self.status

    def services(self) -> SidecarServices:
        """Return ``SidecarServices`` wired to this recorder."""
        return SidecarServices(
            read_settings=self.read_settings,
            update_settings=self.update_settings,
            storage_status=self.storage_status,
        )


def _rpc_error(caught: pytest.ExceptionInfo[RpcError]) -> tuple[int, object]:
    """Return the code and data of a caught ``RpcError``."""
    return caught.value.code, caught.value.data


def test_settings_get_returns_snapshot_shape() -> None:
    """``settings.get`` returns the settings document, source, and errors."""
    # Arrange
    recorder = ServiceRecorder()
    context, _ = make_handler_context(recorder.services())

    # Act
    result = handle_settings_get(context, {})

    # Assert
    assert set(result) == {"settings", "source", "errors"}
    assert result["source"] == "file"
    assert result["errors"] == []
    settings = result["settings"]
    assert isinstance(settings, dict)
    assert settings["orders"] == {"sync_start_date": "2025-01-01"}
    assert recorder.calls == [("read_settings", None)]


def test_settings_get_reports_invalid_file_errors() -> None:
    """An invalid file reports ``invalid_file`` and every field error."""
    # Arrange
    snapshot = SettingsSnapshot(
        DEFAULT_SETTINGS,
        "invalid_file",
        (FieldError("storage.postgres.port", "must be between 1 and 65535"),),
    )
    context, _ = make_handler_context(ServiceRecorder(snapshot=snapshot).services())

    # Act
    result = handle_settings_get(context, {})

    # Assert
    assert result["source"] == "invalid_file"
    assert result["errors"] == [
        {"field": "storage.postgres.port", "reason": "must be between 1 and 65535"}
    ]


def test_settings_get_maps_io_error_to_32003() -> None:
    """A read failure becomes -32003 with ``data.reason``."""
    # Arrange
    error = SettingsIOError("Cannot read the settings file: simulated failure")
    context, _ = make_handler_context(ServiceRecorder(error=error).services())

    # Act
    with pytest.raises(RpcError) as caught:
        handle_settings_get(context, {})

    # Assert
    assert _rpc_error(caught) == (IO_ERROR, {"reason": str(error)})


def test_settings_update_returns_settings() -> None:
    """``settings.update`` forwards the changes and returns ``{"settings"}``."""
    # Arrange
    recorder = ServiceRecorder()
    context, _ = make_handler_context(recorder.services())
    changes: dict[str, object] = {"grocery": {"analysis_enabled": False}}

    # Act
    result = handle_settings_update(context, {"changes": changes})

    # Assert
    assert set(result) == {"settings"}
    assert recorder.calls == [("update_settings", changes)]


def test_settings_update_maps_validation_error_to_32602() -> None:
    """An invalid change names ``changes.<dotted key>`` in ``data.param``."""
    # Arrange
    error = SettingsValidationError(
        (FieldError("storage.postgres.port", "must be between 1 and 65535"),)
    )
    context, _ = make_handler_context(ServiceRecorder(error=error).services())

    # Act
    with pytest.raises(RpcError) as caught:
        handle_settings_update(
            context, {"changes": {"storage": {"postgres": {"port": 0}}}}
        )

    # Assert
    assert _rpc_error(caught) == (
        INVALID_PARAMS,
        {
            "param": "changes.storage.postgres.port",
            "reason": "must be between 1 and 65535",
        },
    )


@pytest.mark.parametrize("changes", [[], "text", 3, None])
def test_settings_update_rejects_non_object_changes(changes: object) -> None:
    """A ``changes`` value that is not an object is -32602 ``changes``."""
    # Arrange
    recorder = ServiceRecorder()
    context, _ = make_handler_context(recorder.services())

    # Act
    with pytest.raises(RpcError) as caught:
        handle_settings_update(context, {"changes": changes})

    # Assert
    assert _rpc_error(caught) == (
        INVALID_PARAMS,
        {"param": "changes", "reason": "must be an object"},
    )
    assert recorder.calls == []


def test_settings_update_rejects_unknown_params() -> None:
    """An unknown param or a missing ``changes`` is -32602 before any call."""
    # Arrange
    recorder = ServiceRecorder()
    context, _ = make_handler_context(recorder.services())

    # Act
    with pytest.raises(RpcError) as unknown:
        handle_settings_update(context, {"changes": {}, "extra": 1})
    with pytest.raises(RpcError) as missing:
        handle_settings_update(context, {})

    # Assert
    assert _rpc_error(unknown) == (
        INVALID_PARAMS,
        {"param": "extra", "reason": "unknown param"},
    )
    assert _rpc_error(missing) == (
        INVALID_PARAMS,
        {"param": "changes", "reason": "missing required param"},
    )
    assert recorder.calls == []


def test_settings_update_maps_write_failure_to_32003() -> None:
    """A write failure becomes -32003 with ``data.reason``."""
    # Arrange
    error = SettingsIOError("Cannot write the settings file: simulated failure")
    context, _ = make_handler_context(ServiceRecorder(error=error).services())

    # Act
    with pytest.raises(RpcError) as caught:
        handle_settings_update(context, {"changes": {}})

    # Assert
    assert _rpc_error(caught) == (IO_ERROR, {"reason": str(error)})


def test_storage_status_returns_status_shape() -> None:
    """``storage.status`` returns the five status fields."""
    # Arrange
    recorder = ServiceRecorder()
    context, _ = make_handler_context(recorder.services())

    # Act
    result = handle_storage_status(context, {"refresh": True})

    # Assert
    assert result == {
        "engine": "postgres",
        "state": "unavailable",
        "detail": "connection refused at 127.0.0.1:55432",
        "schema_versions": [{"package": "quicken_helper.storage", "version": 1}],
        "credential_store": "available",
    }
    assert recorder.calls == [("storage_status", True)]


def test_storage_status_refresh_defaults_to_false() -> None:
    """Without ``refresh`` the cached status is requested."""
    # Arrange
    recorder = ServiceRecorder()
    context, _ = make_handler_context(recorder.services())

    # Act
    handle_storage_status(context, {})

    # Assert
    assert recorder.calls == [("storage_status", False)]


def test_storage_status_rejects_non_boolean_refresh() -> None:
    """A non-boolean ``refresh`` is -32602 ``refresh``."""
    # Arrange
    recorder = ServiceRecorder()
    context, _ = make_handler_context(recorder.services())

    # Act
    with pytest.raises(RpcError) as caught:
        handle_storage_status(context, {"refresh": "yes"})

    # Assert
    assert _rpc_error(caught) == (
        INVALID_PARAMS,
        {"param": "refresh", "reason": "must be a boolean"},
    )
    assert recorder.calls == []


def test_settings_results_omit_preserved_extra_keys() -> None:
    """Preserved unknown top-level keys never reach the protocol."""
    # Arrange
    settings = replace(DEFAULT_SETTINGS, extra={"synthetic_future_key": {"a": 1}})
    recorder = ServiceRecorder(snapshot=SettingsSnapshot(settings, "file", ()))
    context, _ = make_handler_context(recorder.services())

    # Act
    got = handle_settings_get(context, {})
    updated = handle_settings_update(context, {"changes": {}})

    # Assert
    assert "synthetic_future_key" not in json.dumps(got)
    assert "synthetic_future_key" not in json.dumps(updated)


def test_results_and_errors_contain_no_secret() -> None:
    """No result or error text holds a secret value."""
    # Arrange
    settings = replace(
        DEFAULT_SETTINGS,
        orders=replace(DEFAULT_SETTINGS.orders, sync_start_date=date(2026, 1, 1)),
        extra={"synthetic_token": SECRET},
    )
    recorder = ServiceRecorder(snapshot=SettingsSnapshot(settings, "file", ()))
    context, _ = make_handler_context(recorder.services())
    failing = ServiceRecorder(error=SettingsIOError("Cannot read the settings file"))
    failing_context, _ = make_handler_context(failing.services())

    # Act
    texts = [
        json.dumps(handle_settings_get(context, {})),
        json.dumps(handle_settings_update(context, {"changes": {}})),
        json.dumps(handle_storage_status(context, {})),
    ]
    with pytest.raises(RpcError) as caught:
        handle_settings_get(failing_context, {})
    texts.append(json.dumps(caught.value.to_error_object()))

    # Assert
    assert all(SECRET not in text for text in texts)
    assert sorted(SETTINGS_HANDLERS) == [
        "settings.get",
        "settings.update",
        "storage.status",
    ]


class SchemaValidator(Protocol):
    """Typed view of the ``jsonschema`` validator method used here."""

    def is_valid(self, instance: object) -> bool:
        """Return whether ``instance`` validates."""
        ...


def test_settings_methods_busy_return_32007() -> None:
    """While a task is registered the three settings methods return -32007."""
    # Arrange
    recorder = ServiceRecorder()
    services = replace(
        recorder.services(),
        load_qif=qif_loader_returning(bank_rows()[:1], ParseStats()),
    )
    harness = make_dispatch_harness(services, QueuedExecutor())
    harness.send("session.load_qif", {"path": "a.qif"}, request_id=100)
    requests: list[tuple[str, JsonObject]] = [
        ("settings.get", {}),
        ("settings.update", {"changes": {}}),
        ("storage.status", {"refresh": True}),
    ]

    # Act
    # Send each settings method once, with distinct ids, and collect the answers.
    answers = [
        harness.send(method, params, request_id=i)
        for i, (method, params) in enumerate(requests)
    ]

    # Assert
    assert harness.context.tasks.is_busy
    assert [a["error"]["code"] for a in answers] == [-32007] * len(requests)
    assert recorder.calls == []


def test_settings_schemas_enforce_closed_objects_and_partial_changes() -> None:
    """``$defs/settings`` is closed at every level; ``$defs/settings_changes`` is partial."""
    # Arrange
    registry = load_schema_registry()
    common = "https://quicken-helper.invalid/contracts/sidecar-protocol/v1/common.schema.json"

    def validator(name: str) -> SchemaValidator:
        """Return a validator of ``common.schema.json#/$defs/<name>``."""
        return cast(
            "SchemaValidator",
            Draft202012Validator(
                {"$ref": f"{common}#/$defs/{name}"}, registry=registry
            ),
        )

    settings = validator("settings")
    changes = validator("settings_changes")
    document = serialize_settings(DEFAULT_SETTINGS)
    storage = cast("dict[str, object]", document["storage"])
    unknown_top = {**document, "synthetic_extra": 1}
    unknown_section = {**document, "storage": {**storage, "synthetic_extra": 1}}
    bad_date = {**document, "orders": {"sync_start_date": "2025/01/01"}}

    # Act
    results = (
        settings.is_valid(document),
        settings.is_valid(unknown_top),
        settings.is_valid(unknown_section),
        settings.is_valid(bad_date),
        changes.is_valid({"grocery": {"analysis_enabled": False}}),
        changes.is_valid({"orders": {"sync_start_date": "01-01-2025"}}),
    )

    # Assert
    assert results == (True, False, False, False, True, False)


def test_grocery_settings_schema_is_closed_and_partial() -> None:
    """Both ``grocery`` schema objects admit the new keys and reject unknown ones."""
    # Arrange
    registry = load_schema_registry()
    common = "https://quicken-helper.invalid/contracts/sidecar-protocol/v1/common.schema.json"

    def validator(name: str) -> SchemaValidator:
        """Return a validator of ``common.schema.json#/$defs/<name>``."""
        return cast(
            "SchemaValidator",
            Draft202012Validator(
                {"$ref": f"{common}#/$defs/{name}"}, registry=registry
            ),
        )

    settings = validator("settings")
    changes = validator("settings_changes")
    document = serialize_settings(DEFAULT_SETTINGS)
    grocery = cast("dict[str, object]", document["grocery"])
    unknown_key = {**document, "grocery": {**grocery, "synthetic_extra": 1}}
    unknown_bls_key = {
        **document,
        "grocery": {
            **grocery,
            "price_sources": {"bls": {"enabled": True, "synthetic_extra": 1}},
        },
    }
    area_code_only = {"grocery": {"price_sources": {"bls": {"area_code": "S100"}}}}

    # Act
    results = (
        settings.is_valid(document),
        settings.is_valid(unknown_key),
        settings.is_valid(unknown_bls_key),
        changes.is_valid(area_code_only),
        changes.is_valid({"grocery": {"synthetic_extra": 1}}),
    )

    # Assert
    assert set(grocery) == {
        "analysis_enabled",
        "lists_path",
        "overrides_path",
        "price_sources",
        "price_cache_refresh_days",
    }
    assert results == (True, False, False, True, False)
