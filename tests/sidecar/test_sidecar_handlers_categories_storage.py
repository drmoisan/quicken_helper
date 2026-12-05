"""Tests for the storage-outage behavior of ``quicken_helper.sidecar.handlers_categories``.

The definition and version methods answer -32002 ``invalid_state`` with
``data.required`` ``storage`` while storage is not ready; the profile methods
do not depend on storage. Storage failures come from the in-memory fakes of
``categories_fakes``.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import pytest
from categories_fakes import (
    PROFILE_PATH,
    CategoryServicesFactory,
    storage_unavailable_error,
)
from sidecar_harness import make_dispatch_harness, make_handler_context

from quicken_helper.sidecar.context import HandlerContext, SidecarServices
from quicken_helper.sidecar.framing import INVALID_STATE, JsonObject, RpcError
from quicken_helper.sidecar.handlers_categories import (
    handle_definition_reload,
    handle_definition_status,
    handle_definition_validation,
    handle_profile_get,
    handle_profile_set,
    handle_versions_list,
)

Handler = Callable[[HandlerContext, JsonObject], JsonObject]

VALID_PROFILE: JsonObject = {
    "schema_version": 1,
    "children": [
        {"label": "child-1", "gender": "female", "birth_date": "2016-03-14"},
    ],
    "celebration_dates": [],
}


def _outage_context() -> tuple[HandlerContext, CategoryServicesFactory]:
    """Return a handler context whose configuration build raises a storage outage."""
    factory = CategoryServicesFactory()
    factory.storage_error = storage_unavailable_error()
    context, _ = make_handler_context(SidecarServices(open_category_services=factory))
    return context, factory


def _assert_storage_invalid_state(error: RpcError) -> None:
    """Assert that ``error`` is -32002 requiring storage."""
    assert error.code == INVALID_STATE
    assert error.data == {"required": "storage"}


@pytest.mark.parametrize(
    "handler",
    [
        handle_definition_status,
        handle_definition_reload,
        handle_definition_validation,
        handle_versions_list,
    ],
)
def test_definition_methods_answer_invalid_state_while_storage_unavailable(
    handler: Handler,
) -> None:
    """Each definition and version method answers -32002 requiring storage."""
    # Arrange
    context, _ = _outage_context()

    # Act
    with pytest.raises(RpcError) as caught:
        handler(context, {})

    # Assert
    _assert_storage_invalid_state(caught.value)


def test_profile_get_succeeds_while_storage_unavailable() -> None:
    """profile.get returns the empty profile while storage is not ready."""
    # Arrange
    context, factory = _outage_context()

    # Act
    result = handle_profile_get(context, {})

    # Assert
    assert result["validation"] == {"valid": True, "issues": []}
    assert factory.configuration_calls == 0


def test_profile_set_succeeds_while_storage_unavailable() -> None:
    """profile.set saves the profile to the file store while storage is not ready."""
    # Arrange
    context, factory = _outage_context()

    # Act
    result = handle_profile_set(context, {"profile": VALID_PROFILE})

    # Assert
    assert result == {"profile": VALID_PROFILE}
    assert PROFILE_PATH in factory.files.contents
    assert factory.configuration_calls == 0


@pytest.mark.parametrize("handler", [handle_definition_reload, handle_versions_list])
def test_version_store_failure_after_build_answers_invalid_state(
    handler: Handler,
) -> None:
    """A storage outage in the version store after a successful build is -32002."""
    # Arrange
    factory = CategoryServicesFactory()
    context, _ = make_handler_context(SidecarServices(open_category_services=factory))
    handle_definition_status(context, {})
    factory.versions.error = storage_unavailable_error()

    # Act
    with pytest.raises(RpcError) as caught:
        handler(context, {})

    # Assert
    _assert_storage_invalid_state(caught.value)


def test_definition_recovers_after_storage_returns() -> None:
    """status answers -32002, then succeeds once storage is ready again."""
    # Arrange
    context, factory = _outage_context()
    with pytest.raises(RpcError) as caught:
        handle_definition_status(context, {})
    factory.storage_error = None

    # Act
    result = handle_definition_status(context, {})

    # Assert
    _assert_storage_invalid_state(caught.value)
    assert set(result) == {"active", "working_copy_path", "last_validation"}
    assert factory.calls == 1
    assert factory.configuration_calls == 2


def test_dispatcher_answers_invalid_state_without_error_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Through the dispatcher, the outage is -32002 and no ERROR record is logged."""
    # Arrange
    factory = CategoryServicesFactory()
    factory.storage_error = storage_unavailable_error()
    harness = make_dispatch_harness(SidecarServices(open_category_services=factory))
    caplog.set_level(logging.INFO)

    # Act
    status = harness.send("categories.definition.status", request_id=1)
    profile = harness.send("categories.profile.get", request_id=2)

    # Assert
    error = status["error"]
    assert isinstance(error, dict)
    assert error["code"] == INVALID_STATE
    assert error["data"] == {"required": "storage"}
    assert "result" in profile
    assert [r for r in caplog.records if r.levelno >= logging.ERROR] == []
