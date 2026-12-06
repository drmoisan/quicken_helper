"""Unit tests for quicken_helper.categories.working_copy (spec §4, W1 to W6)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from categories_support import (
    DATA_DIR,
    FIXED_NOW,
    MemoryFileStore,
    MemoryVersionStore,
    SettableClock,
    edited_bytes,
    shipped_bytes,
)

from quicken_helper.categories.content_hash import compute_content_hash
from quicken_helper.categories.parser import serialize_definition
from quicken_helper.categories.validator import load_definition
from quicken_helper.categories.versions import VersionRecord
from quicken_helper.categories.working_copy import (
    CategoryConfiguration,
    DefinitionIOError,
    DefinitionSource,
)

WORKING_COPY = DATA_DIR / "categories-definition.xml"
INVALID = b"<MECECategories>"


def _configuration(
    store: MemoryFileStore,
    versions: MemoryVersionStore | None = None,
    clock: SettableClock | None = None,
    shipped: bytes | None = None,
) -> CategoryConfiguration:
    """Build a configuration over the fakes (construction performs the load)."""
    shipped_data = shipped_bytes() if shipped is None else shipped
    return CategoryConfiguration(
        data_dir=lambda: DATA_DIR,
        file_store=store,
        shipped_default=lambda: shipped_data,
        versions=versions or MemoryVersionStore(),
        clock=clock or SettableClock(),
    )


def _history_record(data: bytes, when: datetime) -> VersionRecord:
    """Return a version record of the valid definition in ``data``."""
    definition = load_definition(data).definition
    assert definition is not None
    return VersionRecord(
        content_hash=compute_content_hash(definition),
        recorded_at=when,
        category_count=definition.category_count,
        group_count=definition.group_count,
        source=DefinitionSource.WORKING_COPY,
        canonical_xml=serialize_definition(definition),
    )


def test_w1_first_run_copies_shipped_default() -> None:
    """With no working copy, the shipped bytes are written once and activated."""
    # Arrange
    store = MemoryFileStore()
    versions = MemoryVersionStore()

    # Act
    configuration = _configuration(store, versions)

    # Assert
    assert store.writes == [(WORKING_COPY, shipped_bytes())]
    assert configuration.working_copy_path == WORKING_COPY
    assert configuration.active.source is DefinitionSource.WORKING_COPY
    assert configuration.active.recorded_at == FIXED_NOW
    assert configuration.last_validation.valid
    assert [record.source for record in versions.records] == [
        DefinitionSource.WORKING_COPY
    ]


def test_w2_valid_reload_records_once() -> None:
    """A valid edit is accepted and recorded once; a repeat records nothing."""
    # Arrange
    store = MemoryFileStore({WORKING_COPY: shipped_bytes()})
    versions = MemoryVersionStore()
    configuration = _configuration(store, versions)
    shipped_hash = configuration.active.content_hash
    store.files[WORKING_COPY] = edited_bytes()

    # Act
    first = configuration.reload()
    second = configuration.reload()

    # Assert
    assert (first.accepted, second.accepted) == (True, True)
    assert first.validation.valid
    assert first.active.content_hash != shipped_hash
    assert first.active.source is DefinitionSource.WORKING_COPY
    assert configuration.active == second.active
    assert len(versions.records) == 2
    assert store.writes == []


def test_w2_reload_keeps_first_recorded_at() -> None:
    """Reloading already-recorded content keeps the first recording time."""
    # Arrange
    store = MemoryFileStore({WORKING_COPY: shipped_bytes()})
    versions = MemoryVersionStore()
    clock = SettableClock()
    configuration = _configuration(store, versions, clock)
    store.files[WORKING_COPY] = edited_bytes()
    configuration.reload()
    first_time = clock.now
    clock.advance(timedelta(hours=1))

    # Act
    outcome = configuration.reload()

    # Assert
    assert outcome.accepted
    assert outcome.active.recorded_at == first_time
    assert configuration.active.recorded_at == first_time
    assert len(versions.records) == 2


def test_w3_invalid_reload_keeps_active() -> None:
    """An invalid edit is rejected with issues; the active definition stays."""
    # Arrange
    store = MemoryFileStore({WORKING_COPY: shipped_bytes()})
    configuration = _configuration(store)
    before = configuration.active
    store.files[WORKING_COPY] = INVALID

    # Act
    outcome = configuration.reload()

    # Assert
    assert not outcome.accepted
    assert outcome.validation.issues
    assert outcome.active == before
    assert configuration.active == before
    assert configuration.last_validation == outcome.validation
    assert store.files[WORKING_COPY] == INVALID
    assert store.writes == []


def test_w3_deleted_working_copy_reload_keeps_active() -> None:
    """A working copy deleted after start is reported invalid and not recreated."""
    # Arrange
    store = MemoryFileStore({WORKING_COPY: shipped_bytes()})
    configuration = _configuration(store)
    before = configuration.active
    del store.files[WORKING_COPY]

    # Act
    outcome = configuration.reload()

    # Assert
    assert not outcome.accepted
    assert configuration.active == before
    assert store.writes == []


def test_w4_history_fallback() -> None:
    """An invalid initial working copy activates the newest history version."""
    # Arrange
    history_time = datetime(2025, 1, 15, 8, 30, tzinfo=UTC)
    record = _history_record(edited_bytes(), history_time)
    store = MemoryFileStore({WORKING_COPY: INVALID})
    versions = MemoryVersionStore((record,))

    # Act
    configuration = _configuration(store, versions)

    # Assert
    active = configuration.active
    assert active.source is DefinitionSource.HISTORY
    assert active.content_hash == record.content_hash
    assert active.recorded_at == history_time
    assert active.recorded_at != FIXED_NOW
    assert not configuration.last_validation.valid
    assert versions.records == [record]
    assert store.writes == []


def test_w5_shipped_default_fallback() -> None:
    """An invalid initial working copy with no history activates the default."""
    # Arrange
    store = MemoryFileStore({WORKING_COPY: INVALID})
    versions = MemoryVersionStore()

    # Act
    configuration = _configuration(store, versions)

    # Assert
    active = configuration.active
    assert active.source is DefinitionSource.SHIPPED_DEFAULT
    assert active.recorded_at == FIXED_NOW
    assert not configuration.last_validation.valid
    assert [r.source for r in versions.records] == [DefinitionSource.SHIPPED_DEFAULT]
    assert versions.records[0].content_hash == active.content_hash
    assert store.files[WORKING_COPY] == INVALID


def test_w5_unloadable_history_falls_back_to_shipped_default() -> None:
    """History whose stored XML no longer loads is skipped for the default."""
    # Arrange
    broken = VersionRecord(
        content_hash="b" * 64,
        recorded_at=datetime(2025, 1, 1, tzinfo=UTC),
        category_count=1,
        group_count=1,
        source=DefinitionSource.WORKING_COPY,
        canonical_xml="<MECECategories>",
    )
    store = MemoryFileStore({WORKING_COPY: INVALID})

    # Act
    configuration = _configuration(store, MemoryVersionStore((broken,)))

    # Assert
    assert configuration.active.source is DefinitionSource.SHIPPED_DEFAULT


def test_invalid_shipped_default_without_history_raises() -> None:
    """With nothing valid anywhere, construction raises ValueError."""
    # Arrange
    store = MemoryFileStore({WORKING_COPY: INVALID})

    # Act / Assert
    with pytest.raises(ValueError, match="shipped default"):
        _configuration(store, shipped=INVALID)


@pytest.mark.parametrize("failing", ["read", "write"])
def test_w6_io_failure_raises(failing: str) -> None:
    """A read or write OSError at construction raises DefinitionIOError."""
    # Arrange
    store = MemoryFileStore()
    # Choose which file-store call fails; the write case needs an absent file.
    if failing == "read":
        store.read_error = PermissionError("locked")
    else:
        store.write_error = OSError("disk full")

    # Act / Assert
    with pytest.raises(DefinitionIOError, match=failing):
        _configuration(store)


def test_w6_reload_read_failure_keeps_active() -> None:
    """A read failure during reload raises and leaves the active definition."""
    # Arrange
    store = MemoryFileStore({WORKING_COPY: shipped_bytes()})
    configuration = _configuration(store)
    before = configuration.active
    validation = configuration.last_validation
    store.read_error = PermissionError("locked")

    # Act
    with pytest.raises(DefinitionIOError):
        configuration.reload()

    # Assert
    assert configuration.active == before
    assert configuration.last_validation == validation


def test_list_versions_delegates() -> None:
    """list_versions returns the version store's records newest first."""
    # Arrange
    store = MemoryFileStore({WORKING_COPY: shipped_bytes()})
    versions = MemoryVersionStore()
    clock = SettableClock()
    configuration = _configuration(store, versions, clock)
    clock.advance(timedelta(minutes=5))
    store.files[WORKING_COPY] = edited_bytes()
    configuration.reload()

    # Act
    listed = configuration.list_versions()

    # Assert
    assert listed == versions.list_versions()
    assert [record.recorded_at for record in listed] == [
        FIXED_NOW + timedelta(minutes=5),
        FIXED_NOW,
    ]
