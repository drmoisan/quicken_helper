"""Unit tests for quicken_helper.categories.profile_store.FamilyProfileStore."""

from __future__ import annotations

import json
from datetime import date, timedelta

import pytest
from categories_support import DATA_DIR, FIXED_NOW, MemoryFileStore, SettableClock

from quicken_helper.categories.profile import (
    ChildProfile,
    FamilyProfile,
    Gender,
    MonthDay,
)
from quicken_helper.categories.profile_store import FamilyProfileStore

PROFILE_PATH = DATA_DIR / "family-profile.json"
ONE_CHILD = FamilyProfile(
    schema_version=1,
    children=(ChildProfile("child-1", Gender.FEMALE, date(2016, 3, 14)),),
    celebration_dates=(MonthDay(9, 10),),
)


def _store(files: MemoryFileStore) -> FamilyProfileStore:
    """Return a profile store over ``files`` with the fixed clock."""
    return FamilyProfileStore(
        data_dir=lambda: DATA_DIR, file_store=files, clock=SettableClock()
    )


def test_profile_path() -> None:
    """The profile path is <data_dir>/family-profile.json."""
    # Arrange / Act / Assert
    assert _store(MemoryFileStore()).profile_path == PROFILE_PATH


def test_absent_file_loads_empty_valid() -> None:
    """An absent file loads as the empty profile with a valid result."""
    # Arrange / Act
    result = _store(MemoryFileStore()).load()

    # Assert
    assert result.profile == FamilyProfile.empty()
    assert result.validation.valid


@pytest.mark.parametrize(
    ("content", "code"),
    [
        pytest.param(b"{not json", "profile_malformed", id="not-json"),
        pytest.param(b"\xff\xfe", "profile_malformed", id="not-utf8"),
        pytest.param(
            b'{"schema_version": 2, "children": [], "celebration_dates": []}',
            "schema_version_unsupported",
            id="schema",
        ),
    ],
)
def test_invalid_file_loads_empty_with_issues(content: bytes, code: str) -> None:
    """An invalid file loads as the empty profile carrying its issues."""
    # Arrange
    files = MemoryFileStore({PROFILE_PATH: content})

    # Act
    result = _store(files).load()

    # Assert
    assert result.profile == FamilyProfile.empty()
    assert [issue.code for issue in result.validation.issues][:1] == [code]


def test_save_load_round_trip() -> None:
    """A saved profile loads back equal and valid."""
    # Arrange
    store = _store(MemoryFileStore())

    # Act
    store.save(ONE_CHILD)
    result = store.load()

    # Assert
    assert result.profile == ONE_CHILD
    assert result.validation.valid


def test_save_writes_only_through_store() -> None:
    """save makes one write at profile_path with the exact documented bytes."""
    # Arrange
    files = MemoryFileStore()

    # Act
    _store(files).save(ONE_CHILD)

    # Assert
    assert files.writes == [
        (
            PROFILE_PATH,
            b'{"schema_version": 1, "children": [{"label": "child-1", "gender": '
            b'"female", "birth_date": "2016-03-14"}], "celebration_dates": '
            b'[{"month": 9, "day": 10}]}\n',
        )
    ]


def test_parse_uses_injected_clock() -> None:
    """A birth date one day after the clock's date is reported in the future."""
    # Arrange
    tomorrow = FIXED_NOW.date() + timedelta(days=1)
    document = {
        "schema_version": 1,
        "children": [
            {"label": "child-1", "gender": "male", "birth_date": tomorrow.isoformat()}
        ],
        "celebration_dates": [],
    }

    # Act
    result = _store(MemoryFileStore()).parse(json.loads(json.dumps(document)))

    # Assert
    assert result.profile is None
    assert [issue.code for issue in result.validation.issues] == [
        "birth_date_in_future"
    ]
    assert result.validation.issues[0].element_path == "children[0].birth_date"
