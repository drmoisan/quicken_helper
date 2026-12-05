"""Tests for ``quicken_helper.sidecar.handlers_categories`` (in-memory services)."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import cast

import pytest
from categories_fakes import (
    FAKE_NOW,
    PROFILE_PATH,
    WORKING_COPY_PATH,
    CategoryServicesFactory,
)
from sidecar_harness import make_handler_context

from quicken_helper.sidecar.context import HandlerContext, SidecarServices
from quicken_helper.sidecar.framing import (
    INVALID_PARAMS,
    IO_ERROR,
    JsonObject,
    RpcError,
)
from quicken_helper.sidecar.handlers_categories import (
    CATEGORY_HANDLERS,
    handle_definition_reload,
    handle_definition_status,
    handle_definition_validation,
    handle_profile_get,
    handle_profile_set,
    handle_versions_list,
)

VALID_PROFILE: JsonObject = {
    "schema_version": 1,
    "children": [
        {"label": "child-1", "gender": "female", "birth_date": "2016-03-14"},
        {"label": "child-2", "gender": "male", "birth_date": "2019-12-28"},
    ],
    "celebration_dates": [{"month": 9, "day": 10}],
}


def _context() -> tuple[HandlerContext, CategoryServicesFactory]:
    """Return a handler context whose category services come from a fake factory."""
    factory = CategoryServicesFactory()
    context, _ = make_handler_context(SidecarServices(open_category_services=factory))
    return context, factory


def _active_keys() -> set[str]:
    """Return the keys of a ``definition_version_active`` object."""
    return {"content_hash", "recorded_at", "category_count", "group_count", "source"}


def test_handler_table_lists_six_methods() -> None:
    """CATEGORY_HANDLERS maps exactly the six categories methods."""
    # Arrange / Act / Assert
    assert sorted(CATEGORY_HANDLERS) == [
        "categories.definition.reload",
        "categories.definition.status",
        "categories.definition.validation",
        "categories.profile.get",
        "categories.profile.set",
        "categories.versions.list",
    ]


def test_definition_status_result_shape() -> None:
    """status returns the active version, the POSIX working copy path, and validation."""
    # Arrange
    context, _ = _context()

    # Act
    result = handle_definition_status(context, {})

    # Assert
    assert set(result) == {"active", "working_copy_path", "last_validation"}
    active = cast("JsonObject", result["active"])
    assert set(active) == _active_keys()
    assert active["source"] == "working_copy"
    assert active["recorded_at"] == FAKE_NOW.isoformat()
    assert result["working_copy_path"] == (
        "C:/Users/user/AppData/Roaming/quicken_helper/categories-definition.xml"
    )
    assert result["last_validation"] == {"valid": True, "issues": []}


def test_definition_reload_valid_is_accepted() -> None:
    """Reloading the unchanged valid working copy is accepted."""
    # Arrange
    context, _ = _context()

    # Act
    result = handle_definition_reload(context, {})

    # Assert
    assert result["accepted"] is True
    assert result["validation"] == {"valid": True, "issues": []}


def test_reload_invalid_returns_not_accepted() -> None:
    """Invalid content is a normal result: accepted false, issues, active kept."""
    # Arrange
    context, factory = _context()
    before = handle_definition_status(context, {})["active"]
    factory.files.contents[WORKING_COPY_PATH] = b"<MECECategories>"

    # Act
    result = handle_definition_reload(context, {})

    # Assert
    assert result["accepted"] is False
    assert result["active"] == before
    validation = result["validation"]
    assert isinstance(validation, dict) and validation["valid"] is False
    assert handle_definition_validation(context, {}) == validation


def test_definition_validation_result_shape() -> None:
    """validation returns the last validation_result."""
    # Arrange
    context, _ = _context()

    # Act / Assert
    assert handle_definition_validation(context, {}) == {"valid": True, "issues": []}


def test_versions_list_result_shape() -> None:
    """versions.list returns the recorded versions without XML."""
    # Arrange
    context, _ = _context()

    # Act
    result = handle_versions_list(context, {})

    # Assert
    versions = cast("list[JsonObject]", result["versions"])
    assert len(versions) == 1
    assert set(versions[0]) == _active_keys()
    assert "canonical_xml" not in json.dumps(result)


def test_profile_get_absent_returns_empty_valid() -> None:
    """profile.get returns the empty profile and a valid result for no file."""
    # Arrange
    context, _ = _context()

    # Act
    result = handle_profile_get(context, {})

    # Assert
    assert result == {
        "profile": {"schema_version": 1, "children": [], "celebration_dates": []},
        "validation": {"valid": True, "issues": []},
    }


def test_profile_get_invalid_file_returns_empty_with_issues() -> None:
    """profile.get of an invalid file returns the empty profile and the issues."""
    # Arrange
    context, factory = _context()
    factory.files.contents[PROFILE_PATH] = b"{broken"

    # Act
    result = handle_profile_get(context, {})

    # Assert
    assert result["profile"] == {
        "schema_version": 1,
        "children": [],
        "celebration_dates": [],
    }
    validation = result["validation"]
    assert isinstance(validation, dict) and validation["valid"] is False


def test_profile_set_saves_and_returns_profile() -> None:
    """profile.set saves a valid profile and returns it; get reads it back."""
    # Arrange
    context, factory = _context()

    # Act
    result = handle_profile_set(context, {"profile": VALID_PROFILE})

    # Assert
    assert result == {"profile": VALID_PROFILE}
    assert PROFILE_PATH in factory.files.contents
    assert handle_profile_get(context, {})["profile"] == VALID_PROFILE


def test_profile_set_invalid_names_first_path() -> None:
    """An invalid profile is -32602 naming the first failing path; nothing is written."""
    # Arrange
    context, factory = _context()
    profile = json.loads(json.dumps(VALID_PROFILE))
    profile["children"][1]["birth_date"] = "2019-02-30"
    profile["children"][0]["label"] = "first"

    # Act
    with pytest.raises(RpcError) as caught:
        handle_profile_set(context, {"profile": profile})

    # Assert
    assert caught.value.code == INVALID_PARAMS
    data = caught.value.data
    assert isinstance(data, dict)
    assert data["param"] == "profile.children[0].label"
    assert PROFILE_PATH not in factory.files.contents


def test_profile_set_wrong_type_names_profile() -> None:
    """A non-object profile is -32602 naming ``profile`` before services are built."""
    # Arrange
    context, factory = _context()

    # Act
    with pytest.raises(RpcError) as caught:
        handle_profile_set(context, {"profile": [1]})

    # Assert
    assert caught.value.code == INVALID_PARAMS
    assert caught.value.data == {"param": "profile", "reason": "must be an object"}
    assert factory.calls == 0


@pytest.mark.parametrize(
    "handler",
    [
        handle_definition_status,
        handle_definition_reload,
        handle_definition_validation,
        handle_versions_list,
        handle_profile_get,
    ],
)
def test_empty_param_methods_reject_params(
    handler: Callable[[HandlerContext, JsonObject], JsonObject],
) -> None:
    """Every parameterless method rejects a param with -32602."""
    # Arrange
    context, _ = _context()

    # Act
    with pytest.raises(RpcError) as caught:
        handler(context, {"extra": True})

    # Assert
    assert caught.value.code == INVALID_PARAMS


def test_definition_io_error_maps_to_io_error() -> None:
    """A DefinitionIOError from the working copy is -32003 without a host path."""
    # Arrange
    context, factory = _context()
    handle_definition_status(context, {})
    factory.files.read_error = PermissionError(13, "Permission denied", "C:/x/y.xml")

    # Act
    with pytest.raises(RpcError) as caught:
        handle_definition_reload(context, {})

    # Assert
    assert caught.value.code == IO_ERROR
    assert caught.value.data == {"reason": "cannot read categories-definition.xml"}


def test_definition_io_error_at_construction_maps_to_io_error() -> None:
    """A write failure during the first-run copy is -32003; the build is retried."""
    # Arrange
    context, factory = _context()
    factory.files.write_error = OSError(28, "No space left on device")

    # Act
    with pytest.raises(RpcError) as caught:
        handle_definition_status(context, {})
    factory.files.write_error = None
    result = handle_definition_status(context, {})

    # Assert
    assert caught.value.code == IO_ERROR
    assert set(result) == {"active", "working_copy_path", "last_validation"}
    assert factory.configuration_calls == 2


def test_profile_io_error_maps_to_io_error() -> None:
    """An OSError from the profile store is -32003 naming only type and strerror."""
    # Arrange
    context, factory = _context()
    handle_profile_get(context, {})
    factory.files.write_error = PermissionError(13, "Permission denied", "C:/x/p.json")

    # Act
    with pytest.raises(RpcError) as caught:
        handle_profile_set(context, {"profile": VALID_PROFILE})

    # Assert
    assert caught.value.code == IO_ERROR
    assert caught.value.data == {"reason": "PermissionError: Permission denied"}


def test_profile_io_error_without_strerror_uses_fallback_reason() -> None:
    """An OSError without strerror still yields a path-free reason."""
    # Arrange
    context, factory = _context()
    handle_profile_get(context, {})
    factory.files.read_error = OSError("C:/x/p.json")

    # Act
    with pytest.raises(RpcError) as caught:
        handle_profile_get(context, {})

    # Assert
    assert caught.value.data == {"reason": "OSError: file operation failed"}


def test_services_constructed_once() -> None:
    """The first categories call builds the services; later calls reuse them."""
    # Arrange
    context, factory = _context()
    assert context.state.categories is None

    # Act
    handle_definition_status(context, {})
    handle_versions_list(context, {})
    handle_profile_get(context, {})

    # Assert
    assert factory.calls == 1
    assert context.state.categories is not None
