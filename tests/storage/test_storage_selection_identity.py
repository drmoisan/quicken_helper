"""Tests for the storage identity check of ``StorageSelector`` (decisions D1, D10)."""

from __future__ import annotations

import pytest
from selection_fakes import (
    FIXED_TIME,
    SETTINGS_PATH,
    RecordingEngineFactory,
    make_selector,
)
from sqlalchemy import Engine, text

from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import create_memory_database

EXISTING_ID = "synthetic-existing-id"
OTHER_ID = "synthetic-other-id"


def _identity_rows(engine: Engine) -> list[tuple[str, str, str]]:
    """Return every ``storage_identity`` row as ``(id, engine, created_at)``.

    Args:
        engine: The engine of the database to read.

    Returns:
        list[tuple[str, str, str]]: The rows ordered by identifier.
    """
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT id, engine, created_at FROM storage_identity ORDER BY id")
        )
        # Convert each row into a plain tuple for equality assertions.
        return [(row[0], row[1], row[2]) for row in result]


def _kept_engine(monkeypatch: pytest.MonkeyPatch, *, with_row: bool) -> Engine:
    """Build a migrated in-memory engine that survives ``dispose``.

    The selector disposes the engine of a failed probe; replacing ``dispose``
    keeps the in-memory database readable after the call under test.

    Args:
        monkeypatch: The pytest monkeypatch fixture.
        with_row: Insert the identity row ``EXISTING_ID`` when true.

    Returns:
        Engine: The engine of the prepared database.
    """
    engine = create_memory_database(build_registry(), clock=lambda: FIXED_TIME).engine
    # Seed the identity row only for the scenarios that model an existing database.
    if with_row:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO storage_identity (id, engine, created_at) "
                    "VALUES (:id, 'sqlite', 'synthetic-time')"
                ),
                {"id": EXISTING_ID},
            )
    monkeypatch.setattr(engine, "dispose", lambda: None)
    return engine


def test_first_probe_writes_identity_and_saves_setting() -> None:
    """The first probe writes one identity row and saves its identifier."""
    # Arrange
    selector, factory, settings, file_system = make_selector()

    # Act
    status = selector.status()

    # Assert
    assert status.state == "ready"
    assert _identity_rows(factory.sqlite_engine) == [
        ("synthetic-id-1", "sqlite", FIXED_TIME.isoformat())
    ]
    assert settings.current().storage.database_id == "synthetic-id-1"
    assert '"database_id": "synthetic-id-1"' in file_system.files[SETTINGS_PATH]


def test_identity_mismatch_when_ids_differ(monkeypatch: pytest.MonkeyPatch) -> None:
    """A set identifier that differs from the row reports ``identity_mismatch``."""
    # Arrange
    engine = _kept_engine(monkeypatch, with_row=True)
    selector, _, _, _ = make_selector(
        settings_document={"storage": {"database_id": OTHER_ID}},
        factory=RecordingEngineFactory(sqlite_engine=engine),
    )

    # Act
    status = selector.status()

    # Assert
    assert status.state == "identity_mismatch"
    assert status.detail == "database identity differs from storage.database_id"
    assert status.schema_versions != ()


def test_identity_mismatch_when_database_empty_but_setting_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An empty identity table with a set identifier reports ``identity_mismatch``."""
    # Arrange
    engine = _kept_engine(monkeypatch, with_row=False)
    selector, _, _, _ = make_selector(
        settings_document={"storage": {"database_id": OTHER_ID}},
        factory=RecordingEngineFactory(sqlite_engine=engine),
    )

    # Act
    status = selector.status()

    # Assert
    assert status.state == "identity_mismatch"
    assert (
        status.detail == "database has no identity row but storage.database_id is set"
    )
    assert _identity_rows(engine) == []


def test_mismatch_writes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """A mismatch writes no identity row and no settings file."""
    # Arrange
    engine = _kept_engine(monkeypatch, with_row=True)
    selector, _, settings, file_system = make_selector(
        settings_document={"storage": {"database_id": OTHER_ID}},
        factory=RecordingEngineFactory(sqlite_engine=engine),
    )

    # Act
    selector.status()

    # Assert
    assert _identity_rows(engine) == [(EXISTING_ID, "sqlite", "synthetic-time")]
    assert file_system.writes == []
    assert settings.current().storage.database_id == OTHER_ID


def test_clearing_database_id_adopts_existing_identity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Setting ``storage.database_id`` to ``null`` and re-probing adopts the row."""
    # Arrange
    engine = _kept_engine(monkeypatch, with_row=True)
    selector, _, settings, _ = make_selector(
        settings_document={"storage": {"database_id": OTHER_ID}},
        factory=RecordingEngineFactory(sqlite_engine=engine),
    )
    assert selector.status().state == "identity_mismatch"
    settings.update({"storage": {"database_id": None}})
    selector.invalidate()

    # Act
    status = selector.status()

    # Assert
    assert status.state == "ready"
    assert settings.current().storage.database_id == EXISTING_ID
    assert _identity_rows(engine) == [(EXISTING_ID, "sqlite", "synthetic-time")]


def test_settings_write_failure_reports_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A settings write failure while adopting reports ``unavailable``."""
    # Arrange
    engine = _kept_engine(monkeypatch, with_row=True)
    selector, _, _, file_system = make_selector(
        factory=RecordingEngineFactory(sqlite_engine=engine)
    )
    file_system.fail_writes = True

    # Act
    status = selector.status()

    # Assert
    assert status.state == "unavailable"
    assert status.detail == "settings file cannot be written"
