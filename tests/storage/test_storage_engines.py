"""Tests for ``quicken_helper.storage.engines`` (no file database and no server)."""

from __future__ import annotations

from pathlib import Path
from typing import NoReturn

import pytest
import sqlalchemy
from sqlalchemy import URL, Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool

from quicken_helper.settings.model import PostgresSettings
from quicken_helper.storage import engines
from quicken_helper.storage.engines import (
    DefaultEngineFactory,
    create_memory_engine,
    create_postgres_engine,
    create_sqlite_engine,
    postgres_url,
    pragma_listener,
)

SECRET = "synthetic-db-secret"  # noqa: S105 - test fixture data
PG_SETTINGS = PostgresSettings(
    host="db.example.invalid",
    port=55432,
    database="synthetic_db",
    user="synthetic_user",
    connect_timeout_seconds=7,
)


class CreateEngineRecorder:
    """Records ``create_engine`` calls and returns an unconnected in-memory engine.

    Attributes:
        calls: ``(url, kwargs)`` of each call.
    """

    def __init__(self) -> None:
        """Start with no calls."""
        self.calls: list[tuple[str | URL, dict[str, object]]] = []

    @staticmethod
    def _refuse_connection() -> NoReturn:
        """Fail the test if the engine under test ever opens a connection."""
        raise AssertionError("engine construction must not connect")

    def __call__(self, url: str | URL, **kwargs: object) -> Engine:
        """Record the call and return an engine whose connection attempt fails."""
        self.calls.append((url, kwargs))
        return sqlalchemy.create_engine(
            "sqlite+pysqlite://", creator=self._refuse_connection
        )


class FakeSqliteConnection:
    """A fake ``sqlite3`` connection that records each pragma with the autocommit flag.

    Attributes:
        autocommit: The current autocommit flag (transaction control starts on).
        events: The recorded statements, each with the flag at execution time.
    """

    def __init__(self) -> None:
        """Start with transaction control enabled (autocommit False)."""
        self.autocommit = False
        self.events: list[str] = []

    def execute(self, sql: str, /) -> object:
        """Record the statement and the autocommit flag in effect."""
        self.events.append(f"{sql} autocommit={self.autocommit}")
        return None


def test_memory_engine_enables_foreign_keys() -> None:
    """The in-memory engine enforces foreign keys."""
    # Arrange
    engine = create_memory_engine()

    # Act
    with engine.begin() as connection:
        enabled = connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one()
        connection.exec_driver_sql("CREATE TABLE parent (id INTEGER PRIMARY KEY)")
        connection.exec_driver_sql(
            "CREATE TABLE child (id INTEGER PRIMARY KEY, "
            "parent_id INTEGER REFERENCES parent(id))"
        )

    # Assert
    assert enabled == 1
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.exec_driver_sql("INSERT INTO child (id, parent_id) VALUES (1, 99)")


def test_memory_engine_uses_static_pool_and_transactional_connect_args(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The in-memory engine uses ``StaticPool`` and transactional connect arguments."""
    # Arrange
    recorder = CreateEngineRecorder()
    monkeypatch.setattr(engines, "create_engine", recorder)

    # Act
    create_memory_engine()

    # Assert
    url, kwargs = recorder.calls[0]
    assert url == "sqlite+pysqlite://"
    assert kwargs["poolclass"] is StaticPool
    assert kwargs["connect_args"] == {"check_same_thread": False, "autocommit": False}


@pytest.mark.parametrize(
    ("file_database", "expected"),
    [
        (
            True,
            [
                "PRAGMA foreign_keys=ON autocommit=True",
                "PRAGMA journal_mode=WAL autocommit=True",
            ],
        ),
        (False, ["PRAGMA foreign_keys=ON autocommit=True"]),
    ],
)
def test_pragma_listener_sets_wal_only_for_file_database(
    file_database: bool, expected: list[str]
) -> None:
    """WAL is set for file databases only; pragmas run outside a transaction."""
    # Arrange
    connection = FakeSqliteConnection()
    listener = pragma_listener(file_database=file_database)

    # Act
    listener(connection, object())

    # Assert
    assert connection.events == expected
    assert connection.autocommit is False


def test_create_sqlite_engine_builds_file_url_without_connecting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The file engine URL uses ``sqlite+pysqlite`` and the path; nothing connects."""
    # Arrange
    recorder = CreateEngineRecorder()
    monkeypatch.setattr(engines, "create_engine", recorder)
    path = Path("/synthetic/data/quicken_helper.sqlite3")

    # Act
    create_sqlite_engine(path)

    # Assert (the recorder's engine raises on any connection attempt)
    url, kwargs = recorder.calls[0]
    assert isinstance(url, URL)
    assert url.drivername == "sqlite+pysqlite"
    assert url.database == str(path)
    assert kwargs["connect_args"] == {"autocommit": False}


def test_postgres_url_uses_psycopg_driver_and_settings() -> None:
    """The URL carries the psycopg driver and every connection setting."""
    # Arrange / Act
    url = postgres_url(PG_SETTINGS, SECRET)

    # Assert
    assert url.drivername == "postgresql+psycopg"
    assert url.host == "db.example.invalid"
    assert url.port == 55432
    assert url.database == "synthetic_db"
    assert url.username == "synthetic_user"
    assert url.password == SECRET


def test_postgres_url_render_hides_password() -> None:
    """The rendered log form hides the password."""
    # Arrange
    url = postgres_url(PG_SETTINGS, SECRET)

    # Act
    rendered = url.render_as_string(hide_password=True)

    # Assert
    assert SECRET not in rendered
    assert "***" in rendered
    assert SECRET not in str(url)


def test_create_postgres_engine_sets_connect_timeout_and_pre_ping(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The PostgreSQL engine has the configured timeout and ``pool_pre_ping``."""
    # Arrange
    recorder = CreateEngineRecorder()
    monkeypatch.setattr(engines, "create_engine", recorder)

    # Act
    create_postgres_engine(PG_SETTINGS, SECRET)

    # Assert
    url, kwargs = recorder.calls[0]
    assert isinstance(url, URL)
    assert url.drivername == "postgresql+psycopg"
    assert kwargs == {"connect_args": {"connect_timeout": 7}, "pool_pre_ping": True}


def test_default_engine_factory_delegates(monkeypatch: pytest.MonkeyPatch) -> None:
    """The default factory calls the module functions with its arguments."""
    # Arrange
    calls: list[tuple[str, object]] = []
    sentinel = sqlalchemy.create_engine("sqlite+pysqlite://")

    def fake_sqlite(path: Path) -> Engine:
        """Record the SQLite call."""
        calls.append(("sqlite", path))
        return sentinel

    def fake_postgres(settings: PostgresSettings, password: str) -> Engine:
        """Record the PostgreSQL call."""
        calls.append(("postgres", (settings, password == SECRET)))
        return sentinel

    def fake_mkdir(path: Path, *, parents: bool, exist_ok: bool) -> None:
        """Record the directory creation without touching the disk."""
        calls.append(("mkdir", (path, parents, exist_ok)))

    monkeypatch.setattr(engines, "create_sqlite_engine", fake_sqlite)
    monkeypatch.setattr(engines, "create_postgres_engine", fake_postgres)
    monkeypatch.setattr(Path, "mkdir", fake_mkdir)
    factory = DefaultEngineFactory()

    # Act
    first = factory.sqlite(Path("/synthetic/db.sqlite3"))
    second = factory.postgres(PG_SETTINGS, SECRET)

    # Assert
    assert first is sentinel
    assert second is sentinel
    assert calls == [
        ("mkdir", (Path("/synthetic"), True, True)),
        ("sqlite", Path("/synthetic/db.sqlite3")),
        ("postgres", (PG_SETTINGS, True)),
    ]
