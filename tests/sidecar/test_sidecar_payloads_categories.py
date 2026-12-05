"""Tests for ``quicken_helper.sidecar.payloads_categories``."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from quicken_helper.categories.model import Category, CategoryDefinition, CategoryGroup
from quicken_helper.categories.profile import (
    ChildProfile,
    FamilyProfile,
    Gender,
    MonthDay,
)
from quicken_helper.categories.validator import ValidationIssue, ValidationResult
from quicken_helper.categories.versions import DefinitionSource, VersionRecord
from quicken_helper.categories.working_copy import ActiveDefinition
from quicken_helper.sidecar.framing import INVALID_PARAMS, JsonObject, RpcError
from quicken_helper.sidecar.payloads_categories import (
    profile_issue_error,
    read_profile_param,
    serialize_active,
    serialize_profile,
    serialize_validation,
    serialize_version,
)

WHEN = datetime(2025, 6, 1, 12, 0, tzinfo=UTC)
HASH = "c" * 64


def test_serialize_validation_lists_issues() -> None:
    """A validation result becomes {valid, issues} with every issue field."""
    # Arrange
    issue = ValidationIssue("label_invalid", "children[0].label", "bad label")

    # Act
    valid = serialize_validation(ValidationResult())
    invalid = serialize_validation(ValidationResult((issue,)))

    # Assert
    assert valid == {"valid": True, "issues": []}
    assert invalid == {
        "valid": False,
        "issues": [
            {
                "code": "label_invalid",
                "element_path": "children[0].label",
                "reason": "bad label",
            }
        ],
    }


def test_serialize_version_omits_xml() -> None:
    """A recorded version serializes its five fields and no XML."""
    # Arrange
    record = VersionRecord(HASH, WHEN, 82, 18, DefinitionSource.SHIPPED_DEFAULT, "<x/>")

    # Act
    result = serialize_version(record)

    # Assert
    assert result == {
        "content_hash": HASH,
        "recorded_at": "2025-06-01T12:00:00+00:00",
        "category_count": 82,
        "group_count": 18,
        "source": "shipped_default",
    }


def test_serialize_active_reports_history_source() -> None:
    """The active definition serializes its counts and may carry ``history``."""
    # Arrange
    group = CategoryGroup("Sample", (Category("Sample: One", "d", "r"),))
    active = ActiveDefinition(
        CategoryDefinition((group,)), HASH, DefinitionSource.HISTORY, WHEN
    )

    # Act
    result = serialize_active(active)

    # Assert
    assert result == {
        "content_hash": HASH,
        "recorded_at": "2025-06-01T12:00:00+00:00",
        "category_count": 1,
        "group_count": 1,
        "source": "history",
    }


def test_serialize_profile_uses_stored_form() -> None:
    """A profile serializes to the stored JSON form."""
    # Arrange
    profile = FamilyProfile(
        1,
        (ChildProfile("child-2", Gender.UNSPECIFIED, date(2019, 7, 4)),),
        (MonthDay(2, 29),),
    )

    # Act
    result = serialize_profile(profile)

    # Assert
    assert result == {
        "schema_version": 1,
        "children": [
            {"label": "child-2", "gender": "unspecified", "birth_date": "2019-07-04"}
        ],
        "celebration_dates": [{"month": 2, "day": 29}],
    }


def test_read_profile_param_returns_object() -> None:
    """A profile object is returned unvalidated."""
    # Arrange
    document: JsonObject = {"schema_version": 1}

    # Act / Assert
    assert read_profile_param({"profile": document}) == document


@pytest.mark.parametrize(
    ("params", "reason"),
    [
        pytest.param({}, "missing required param", id="missing"),
        pytest.param({"profile": []}, "must be an object", id="list"),
        pytest.param({"profile": "x"}, "must be an object", id="string"),
    ],
)
def test_read_profile_param_rejects_wrong_shape(
    params: JsonObject, reason: str
) -> None:
    """A missing or non-object profile is -32602 naming ``profile``."""
    # Arrange / Act
    with pytest.raises(RpcError) as caught:
        read_profile_param(params)

    # Assert
    assert caught.value.code == INVALID_PARAMS
    assert caught.value.data == {"param": "profile", "reason": reason}


def test_read_profile_param_rejects_unknown_param() -> None:
    """An unknown param is -32602."""
    # Arrange / Act
    with pytest.raises(RpcError) as caught:
        read_profile_param({"profile": {}, "extra": 1})

    # Assert
    assert caught.value.code == INVALID_PARAMS


@pytest.mark.parametrize(
    ("element_path", "param"),
    [
        pytest.param("children[1].birth_date", "profile.children[1].birth_date"),
        pytest.param("", "profile", id="root"),
    ],
)
def test_profile_issue_error_names_first_path(element_path: str, param: str) -> None:
    """The first issue's path is prefixed with ``profile.``; the root is ``profile``."""
    # Arrange
    first = ValidationIssue("birth_date_invalid", element_path, "not a date")
    second = ValidationIssue("label_invalid", "children[0].label", "bad")

    # Act
    error = profile_issue_error(ValidationResult((first, second)))

    # Assert
    assert error.code == INVALID_PARAMS
    assert error.data == {"param": param, "reason": "not a date"}
