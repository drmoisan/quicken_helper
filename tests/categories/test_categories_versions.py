"""Unit tests for quicken_helper.categories.versions.VersionRecord invariants."""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime, timedelta, timezone

import pytest

from quicken_helper.categories.versions import DefinitionSource, VersionRecord

HASH = "a" * 64
WHEN = datetime(2025, 1, 2, 3, 4, 5, tzinfo=UTC)


BASE = VersionRecord(
    content_hash=HASH,
    recorded_at=WHEN,
    category_count=82,
    group_count=18,
    source=DefinitionSource.WORKING_COPY,
    canonical_xml="<MECECategories/>",
)


def _record(**changes: object) -> VersionRecord:
    """Return BASE with ``changes`` applied (invariants re-checked)."""
    return dataclasses.replace(BASE, **changes)


def test_valid_record() -> None:
    """A record with valid fields is created unchanged."""
    # Arrange / Act
    record = _record(source=DefinitionSource.SHIPPED_DEFAULT, category_count=0)

    # Assert
    assert (record.content_hash, record.source, record.category_count) == (
        HASH,
        DefinitionSource.SHIPPED_DEFAULT,
        0,
    )


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        pytest.param({"content_hash": "A" * 64}, "content_hash", id="uppercase-hash"),
        pytest.param({"content_hash": "a" * 63}, "content_hash", id="short-hash"),
        pytest.param({"recorded_at": datetime(2025, 1, 2)}, "UTC", id="naive-time"),
        pytest.param(
            {"recorded_at": datetime(2025, 1, 2, tzinfo=timezone(timedelta(hours=1)))},
            "UTC",
            id="offset-time",
        ),
        pytest.param({"category_count": -1}, "non-negative", id="negative-categories"),
        pytest.param({"group_count": -1}, "non-negative", id="negative-groups"),
        pytest.param(
            {"source": DefinitionSource.HISTORY}, "cannot be recorded", id="history"
        ),
    ],
)
def test_invalid_record_rejected(changes: dict[str, object], message: str) -> None:
    """Each invariant violation raises ValueError."""
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match=message):
        _record(**changes)


def test_source_values() -> None:
    """The source enum has the three spec values."""
    # Arrange / Act / Assert
    assert [source.value for source in DefinitionSource] == [
        "working_copy",
        "history",
        "shipped_default",
    ]
