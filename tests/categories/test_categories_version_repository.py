"""Unit tests for quicken_helper.categories.version_repository on in-memory SQLite.

The Postgres variant is integration-marked and runs only where the CI job sets
``QUICKEN_HELPER_TEST_POSTGRES_URL``.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from sqlalchemy import Engine, create_engine, inspect, text as sql_text
from sqlalchemy.pool import StaticPool

from quicken_helper.categories.version_repository import (
    CATEGORY_MIGRATIONS,
    VERSIONS_TABLE_NAME,
    CategoryVersionRepository,
    upgrade,
)
from quicken_helper.categories.versions import DefinitionSource, VersionRecord

POSTGRES_URL_ENV = "QUICKEN_HELPER_TEST_POSTGRES_URL"


def _record(
    digit: str, when: datetime, source: DefinitionSource = DefinitionSource.WORKING_COPY
) -> VersionRecord:
    """Return a record whose hash repeats ``digit`` 64 times."""
    return VersionRecord(
        content_hash=digit * 64,
        recorded_at=when,
        category_count=82,
        group_count=18,
        source=source,
        canonical_xml=f"<MECECategories><!-- {digit} --></MECECategories>",
    )


@pytest.fixture
def engine() -> Iterator[Engine]:
    """Yield an in-memory SQLite engine with the categories table created."""
    memory = create_engine("sqlite+pysqlite://", poolclass=StaticPool)
    with memory.begin() as connection:
        upgrade(connection)
    yield memory
    memory.dispose()


def test_upgrade_creates_table_idempotently(engine: Engine) -> None:
    """upgrade creates the stated columns, and a second call changes nothing."""
    # Arrange / Act
    with engine.begin() as connection:
        upgrade(connection)
    columns = inspect(engine).get_columns(VERSIONS_TABLE_NAME)

    # Assert
    assert [(column["name"], str(column["type"])) for column in columns] == [
        ("id", "INTEGER"),
        ("content_hash", "VARCHAR"),
        ("recorded_at", "VARCHAR"),
        ("category_count", "INTEGER"),
        ("group_count", "INTEGER"),
        ("source", "VARCHAR"),
        ("canonical_xml", "TEXT"),
    ]
    assert all(not column["nullable"] for column in columns if column["name"] != "id")
    assert inspect(engine).get_table_names() == [VERSIONS_TABLE_NAME]


def test_migration_registry_entry() -> None:
    """CATEGORY_MIGRATIONS holds the single categories migration identifier."""
    # Arrange / Act / Assert
    assert [m.identifier for m in CATEGORY_MIGRATIONS] == [
        "categories_0001_definition_versions"
    ]


def test_record_is_idempotent_by_hash(engine: Engine) -> None:
    """The first insert of a hash returns True; a repeat returns False."""
    # Arrange
    repository = CategoryVersionRepository(engine)
    record = _record("a", datetime(2025, 1, 1, tzinfo=UTC))

    # Act
    first = repository.record(record)
    second = repository.record(_record("a", datetime(2025, 2, 1, tzinfo=UTC)))

    # Assert
    assert (first, second) == (True, False)
    assert repository.list_versions() == (record,)


def test_list_versions_newest_first(engine: Engine) -> None:
    """Versions sort by recorded_at then id descending; latest is the first."""
    # Arrange
    repository = CategoryVersionRepository(engine)
    older = _record("a", datetime(2025, 1, 1, tzinfo=UTC))
    tie_first = _record("b", datetime(2025, 3, 1, tzinfo=UTC))
    tie_second = _record("c", datetime(2025, 3, 1, tzinfo=UTC))
    # Insert in an order unrelated to the expected output order.
    for record in (tie_first, older, tie_second):
        repository.record(record)

    # Act
    versions = repository.list_versions()

    # Assert
    assert versions == (tie_second, tie_first, older)
    assert repository.latest() == tie_second


def test_latest_none_when_empty(engine: Engine) -> None:
    """An empty history has no latest version."""
    # Arrange / Act / Assert
    assert CategoryVersionRepository(engine).latest() is None
    assert CategoryVersionRepository(engine).list_versions() == ()


def test_round_trip_preserves_fields(engine: Engine) -> None:
    """Every VersionRecord field survives a round trip, including microseconds."""
    # Arrange
    repository = CategoryVersionRepository(engine)
    record = _record(
        "d",
        datetime(2025, 4, 5, 6, 7, 8, 123456, tzinfo=UTC),
        DefinitionSource.SHIPPED_DEFAULT,
    )

    # Act
    repository.record(record)
    loaded = repository.latest()

    # Assert
    assert loaded == record
    assert loaded is not None and loaded.recorded_at.utcoffset() is not None


@pytest.mark.integration
def test_postgres_round_trip_preserves_fields() -> None:
    """On Postgres, upgrade and a round trip preserve every field (CI only)."""
    # Arrange
    url = os.environ.get(POSTGRES_URL_ENV, "")
    if not url:
        pytest.skip(f"{POSTGRES_URL_ENV} is not set; runs in the Postgres CI job")
    server = create_engine(url, pool_pre_ping=True)
    with server.begin() as connection:
        connection.execute(sql_text("DROP SCHEMA IF EXISTS public CASCADE"))
        connection.execute(sql_text("CREATE SCHEMA public"))
        upgrade(connection)
        upgrade(connection)
    repository = CategoryVersionRepository(server)
    record = _record("e", datetime(2025, 4, 5, 6, 7, 8, 123456, tzinfo=UTC))

    # Act
    inserted = repository.record(record)
    loaded = repository.latest()

    # Assert
    server.dispose()
    assert inserted
    assert loaded == record
