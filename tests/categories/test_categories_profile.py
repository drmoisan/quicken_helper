"""Unit tests for quicken_helper.categories.profile."""

from __future__ import annotations

import copy
import json
from datetime import date

import pytest

from quicken_helper.categories.profile import (
    ChildProfile,
    FamilyProfile,
    Gender,
    LlmChild,
    MonthDay,
    ProfileParseResult,
    age_at,
    observed,
    project_for_llm,
    validate_profile,
)
from quicken_helper.categories.validator import ValidationIssue, ValidationResult

TODAY = date(2025, 6, 1)
CHILD = {"label": "child-1", "gender": "female", "birth_date": "2016-03-14"}
BASE: dict[str, object] = {
    "schema_version": 1,
    "children": [CHILD],
    "celebration_dates": [{"month": 9, "day": 10}],
}


def _with(**members: object) -> dict[str, object]:
    """Return a deep copy of BASE with top-level members replaced."""
    raw = copy.deepcopy(BASE)
    raw.update(members)
    return raw


def _child(**members: object) -> dict[str, object]:
    """Return a copy of CHILD with members replaced."""
    child: dict[str, object] = dict(CHILD)
    child.update(members)
    return child


def _children(count: int) -> list[object]:
    """Return ``count`` valid children with distinct labels."""
    # Labels child-1 .. child-N with one invented birth date each.
    return [_child(label=f"child-{index}") for index in range(1, count + 1)]


def _dates(count: int) -> list[object]:
    """Return ``count`` distinct valid celebration month-days."""
    # Walk months 1-12 and days 1-5 to get up to 60 distinct month-days.
    pairs = [(month, day) for month in range(1, 13) for day in range(1, 6)]
    return [{"month": month, "day": day} for month, day in pairs[:count]]


def _issues(raw: object) -> list[tuple[str, str]]:
    """Return the (code, path) pairs of validating ``raw`` at TODAY."""
    result = validate_profile(raw, today=TODAY)
    # Reduce each issue to its code and path for comparison.
    return [(issue.code, issue.element_path) for issue in result.validation.issues]


POSITIVE: dict[str, object] = {
    "profile_malformed": BASE,
    "schema_version_unsupported": _with(schema_version=1),
    "too_many_children": _with(children=_children(20)),
    "label_invalid": _with(children=[_child(label="child-999")]),
    "label_duplicate": _with(children=_children(2)),
    "gender_invalid": _with(children=[_child(gender="unspecified")]),
    "birth_date_invalid": _with(children=[_child(birth_date="2016-02-29")]),
    "birth_date_in_future": _with(children=[_child(birth_date="2025-06-01")]),
    "too_many_celebration_dates": _with(celebration_dates=_dates(50)),
    "month_day_invalid": _with(celebration_dates=[{"month": 2, "day": 29}]),
    "celebration_duplicate": _with(celebration_dates=_dates(2)),
}


@pytest.mark.parametrize("code", sorted(POSITIVE))
def test_profile_code_positive(code: str) -> None:
    """Input near each profile rule yields no issue with that code and is valid."""
    # Arrange
    raw = POSITIVE[code]

    # Act
    result = validate_profile(raw, today=TODAY)

    # Assert
    assert [issue for issue in result.validation.issues if issue.code == code] == []
    assert result.profile is not None


NEGATIVE: dict[str, tuple[object, str]] = {
    "profile_malformed": ([], ""),
    "schema_version_unsupported": (_with(schema_version=2), "schema_version"),
    "too_many_children": (_with(children=_children(21)), "children"),
    "label_invalid": (_with(children=[_child(label="Child-1")]), "children[0].label"),
    "label_duplicate": (
        _with(children=[CHILD, _child(birth_date="2018-01-01")]),
        "children[1].label",
    ),
    "gender_invalid": (_with(children=[_child(gender="other")]), "children[0].gender"),
    "birth_date_invalid": (
        _with(children=[_child(birth_date="2016-02-30")]),
        "children[0].birth_date",
    ),
    "birth_date_in_future": (
        _with(children=[_child(birth_date="2025-06-02")]),
        "children[0].birth_date",
    ),
    "too_many_celebration_dates": (
        _with(celebration_dates=_dates(51)),
        "celebration_dates",
    ),
    "month_day_invalid": (
        _with(celebration_dates=[{"month": 13, "day": 1}]),
        "celebration_dates[0]",
    ),
    "celebration_duplicate": (
        _with(celebration_dates=[{"month": 9, "day": 10}, {"month": 9, "day": 10}]),
        "celebration_dates[1]",
    ),
}


@pytest.mark.parametrize("code", sorted(NEGATIVE))
def test_profile_code_negative(code: str) -> None:
    """Each profile rule reports its code at its 0-based JSON path."""
    # Arrange
    raw, path = NEGATIVE[code]

    # Act
    result = validate_profile(raw, today=TODAY)

    # Assert
    assert result.profile is None
    assert [
        issue.element_path for issue in result.validation.issues if issue.code == code
    ] == [path]


@pytest.mark.parametrize(
    ("raw", "path"),
    [
        pytest.param(_with(children="none"), "children", id="children-not-array"),
        pytest.param(
            _with(celebration_dates={}), "celebration_dates", id="dates-not-array"
        ),
        pytest.param(_with(children=[7]), "children[0]", id="child-not-object"),
        pytest.param(
            _with(children=[_child(label=5)]), "children[0].label", id="label-type"
        ),
        pytest.param(
            _with(children=[_child(gender=None)]),
            "children[0].gender",
            id="gender-type",
        ),
        pytest.param(
            _with(children=[{"label": "child-1", "gender": "male"}]),
            "children[0].birth_date",
            id="birth-date-missing",
        ),
        pytest.param(
            _with(celebration_dates=["9-10"]), "celebration_dates[0]", id="date-type"
        ),
        pytest.param(
            _with(celebration_dates=[{"month": True, "day": 10}]),
            "celebration_dates[0]",
            id="month-bool",
        ),
        pytest.param(
            _with(celebration_dates=[{"month": 9}]),
            "celebration_dates[0]",
            id="day-missing",
        ),
    ],
)
def test_profile_malformed_member_paths(raw: object, path: str) -> None:
    """A member with the wrong JSON type is profile_malformed at its path."""
    # Arrange / Act
    issues = _issues(raw)

    # Assert
    assert ("profile_malformed", path) in issues


def test_schema_version_rejects_boolean_and_missing() -> None:
    """A boolean or absent schema_version is unsupported."""
    # Arrange
    missing = copy.deepcopy(BASE)
    del missing["schema_version"]

    # Act / Assert
    assert _issues(_with(schema_version=True)) == [
        ("schema_version_unsupported", "schema_version")
    ]
    assert _issues(missing) == [("schema_version_unsupported", "schema_version")]


@pytest.mark.parametrize("text", ["2016-3-14", "16-03-14", "2016/03/14", "2016-02-30"])
def test_birth_date_shape_and_calendar(text: str) -> None:
    """A birth date must be a YYYY-MM-DD calendar date."""
    # Arrange / Act
    issues = _issues(_with(children=[_child(birth_date=text)]))

    # Assert
    assert issues == [("birth_date_invalid", "children[0].birth_date")]


def test_child_limit_boundary() -> None:
    """20 children are valid; 21 yield too_many_children."""
    # Arrange / Act
    twenty = validate_profile(_with(children=_children(20)), today=TODAY)
    twenty_one = _issues(_with(children=_children(21)))

    # Assert
    assert twenty.profile is not None and len(twenty.profile.children) == 20
    assert twenty_one == [("too_many_children", "children")]


def test_celebration_limit_boundary() -> None:
    """50 celebration dates are valid; 51 yield too_many_celebration_dates."""
    # Arrange / Act
    fifty = validate_profile(_with(celebration_dates=_dates(50)), today=TODAY)
    fifty_one = _issues(_with(celebration_dates=_dates(51)))

    # Assert
    assert fifty.profile is not None and len(fifty.profile.celebration_dates) == 50
    assert fifty_one == [("too_many_celebration_dates", "celebration_dates")]


@pytest.mark.parametrize(
    ("label", "accepted"),
    [
        ("child-1", True),
        ("child-999", True),
        ("child-0", False),
        ("child-1000", False),
        ("Child-1", False),
        ("alpha", False),
        ("child-1\n", False),
    ],
)
def test_label_pattern(label: str, accepted: bool) -> None:
    """Labels must match child-N with N from 1 to 999."""
    # Arrange / Act
    issues = _issues(_with(children=[_child(label=label)]))

    # Assert
    assert issues == ([] if accepted else [("label_invalid", "children[0].label")])


@pytest.mark.parametrize(
    ("month", "day", "accepted"),
    [
        (2, 29, True),
        (2, 30, False),
        (13, 1, False),
        (0, 5, False),
        (4, 31, False),
        (12, 31, True),
    ],
)
def test_month_day_validity(month: int, day: int, accepted: bool) -> None:
    """Month-days are checked against a leap year."""
    # Arrange / Act
    issues = _issues(_with(celebration_dates=[{"month": month, "day": day}]))

    # Assert
    assert issues == (
        [] if accepted else [("month_day_invalid", "celebration_dates[0]")]
    )


@pytest.mark.parametrize(
    ("birth", "on", "age"),
    [
        (date(2016, 3, 14), date(2025, 3, 13), 8),
        (date(2016, 3, 14), date(2025, 3, 14), 9),
        (date(2016, 2, 29), date(2025, 2, 27), 8),
        (date(2016, 2, 29), date(2025, 2, 28), 9),
        (date(2016, 2, 29), date(2028, 2, 28), 11),
        (date(2016, 2, 29), date(2028, 2, 29), 12),
    ],
)
def test_age_boundaries(birth: date, on: date, age: int) -> None:
    """age_at returns the spec age boundaries, with Feb 29 observed on Feb 28."""
    # Arrange / Act / Assert
    assert age_at(birth, on) == age


def test_observed_feb_29() -> None:
    """Feb 29 is observed on Feb 28 in non-leap years only."""
    # Arrange
    leap_day = MonthDay(2, 29)

    # Act / Assert
    assert observed(leap_day, 2025) == date(2025, 2, 28)
    assert observed(leap_day, 2028) == date(2028, 2, 29)
    assert observed(MonthDay(9, 10), 2025) == date(2025, 9, 10)


def test_projection_sorted_and_omits_unborn() -> None:
    """The projection sorts by label and omits a child born after the purchase date."""
    # Arrange
    profile = FamilyProfile(
        schema_version=1,
        children=(
            ChildProfile("child-3", Gender.MALE, date(2019, 7, 1)),
            ChildProfile("child-1", Gender.FEMALE, date(2016, 3, 14)),
            ChildProfile("child-2", Gender.UNSPECIFIED, date(2025, 8, 1)),
        ),
        celebration_dates=(MonthDay(9, 10),),
    )

    # Act
    projected = project_for_llm(profile, date(2025, 7, 1))

    # Assert
    assert projected == (
        LlmChild("child-1", 9, Gender.FEMALE),
        LlmChild("child-3", 6, Gender.MALE),
    )


def test_projection_key_set() -> None:
    """Each projected object has exactly label, age, and gender; no date appears."""
    # Arrange
    profile = FamilyProfile(
        schema_version=1,
        children=(ChildProfile("child-1", Gender.FEMALE, date(2016, 3, 14)),),
        celebration_dates=(MonthDay(9, 10),),
    )

    # Act
    payload = [child.as_json() for child in project_for_llm(profile, date(2025, 7, 1))]
    text = json.dumps(payload)

    # Assert
    assert payload == [{"label": "child-1", "age": 9, "gender": "female"}]
    assert set(payload[0]) == {"label", "age", "gender"}
    assert "2016" not in text and "03-14" not in text and "9-10" not in text


def test_valid_profile_builds_model() -> None:
    """A valid raw profile becomes the equivalent model."""
    # Arrange / Act
    result = validate_profile(BASE, today=TODAY)

    # Assert
    assert result.profile is not None
    assert result.profile == FamilyProfile(
        schema_version=1,
        children=(ChildProfile("child-1", Gender.FEMALE, date(2016, 3, 14)),),
        celebration_dates=(MonthDay(9, 10),),
    )
    assert result.profile.children[0].birthday == MonthDay(3, 14)


def test_model_invariants() -> None:
    """Model constructors reject invalid values."""
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="month-day"):
        MonthDay(2, 30)
    with pytest.raises(ValueError, match="label"):
        ChildProfile("alpha", Gender.MALE, date(2016, 1, 1))
    with pytest.raises(ValueError, match="schema version"):
        FamilyProfile(schema_version=2, children=(), celebration_dates=())
    with pytest.raises(ValueError, match="present when validation is valid"):
        ProfileParseResult(None, ValidationResult(()))
    assert FamilyProfile.empty() == FamilyProfile(1, (), ())
    issue = ValidationIssue("profile_malformed", "", "not JSON")
    with_issues = ProfileParseResult(FamilyProfile.empty(), ValidationResult((issue,)))
    assert with_issues.profile == FamilyProfile.empty()
    assert not with_issues.validation.valid
