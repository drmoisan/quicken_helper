"""SQLAlchemy engine construction for SQLite and PostgreSQL.

- SQLite file engine: ``sqlite+pysqlite`` with the connect argument
  ``autocommit=False`` (Python 3.12+ transaction control, so DDL is
  transactional) and a ``connect`` listener that sets ``foreign_keys=ON`` and,
  for file databases only, ``journal_mode=WAL``.
- SQLite in-memory engine (tests): ``StaticPool`` with
  ``check_same_thread=False``, so every thread sees one database.
- PostgreSQL engine: a ``postgresql+psycopg`` URL with a bounded
  ``connect_timeout`` and ``pool_pre_ping``.

No function here connects: an engine connects on its first use. The
PostgreSQL driver is loaded only when ``create_postgres_engine`` runs.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Protocol

from sqlalchemy import URL, create_engine, event
from sqlalchemy.pool import StaticPool

if TYPE_CHECKING:
    from pathlib import Path

    from sqlalchemy import Engine

    from quicken_helper.settings.model import PostgresSettings

SQLITE_DRIVER = "sqlite+pysqlite"
POSTGRES_DRIVER = "postgresql+psycopg"


class _SqliteConnection(Protocol):
    """The part of a ``sqlite3.Connection`` the pragma listener uses."""

    autocommit: bool

    def execute(self, sql: str, /) -> object:
        """Execute one SQL statement."""
        ...


def pragma_listener(
    *, file_database: bool
) -> Callable[[_SqliteConnection, object], None]:
    """Return the ``connect`` listener that sets the SQLite pragmas.

    Args:
        file_database: Whether the engine opens a file (WAL applies to files only).

    Returns:
        Callable: The listener ``(dbapi_connection, connection_record) -> None``.
    """

    def on_connect(
        dbapi_connection: _SqliteConnection, connection_record: object
    ) -> None:
        """Set ``foreign_keys=ON`` (and WAL for files) outside a transaction.

        With ``autocommit=False`` a transaction is always open, and SQLite
        ignores ``PRAGMA foreign_keys`` inside a transaction, so the pragmas run
        with autocommit switched on and transaction control is then restored.

        Args:
            dbapi_connection: The new ``sqlite3`` connection.
            connection_record: The pool record (unused).
        """
        previous = dbapi_connection.autocommit
        dbapi_connection.autocommit = True
        try:
            dbapi_connection.execute("PRAGMA foreign_keys=ON")
            if file_database:
                dbapi_connection.execute("PRAGMA journal_mode=WAL")
        finally:
            dbapi_connection.autocommit = previous

    return on_connect


def create_sqlite_engine(path: Path) -> Engine:
    """Return an engine for the SQLite file at ``path`` (no connection is opened).

    Args:
        path: The database file.

    Returns:
        Engine: The file engine with foreign keys and WAL enabled on connect.
    """
    url = URL.create(SQLITE_DRIVER, database=str(path))
    engine = create_engine(url, connect_args={"autocommit": False})
    event.listen(engine, "connect", pragma_listener(file_database=True))
    return engine


def create_memory_engine() -> Engine:
    """Return an in-memory SQLite engine shared by every thread (tests).

    Returns:
        Engine: The engine; one database lives as long as the engine.
    """
    engine = create_engine(
        f"{SQLITE_DRIVER}://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False, "autocommit": False},
    )
    event.listen(engine, "connect", pragma_listener(file_database=False))
    return engine


def postgres_url(settings: PostgresSettings, password: str) -> URL:
    """Return the ``postgresql+psycopg`` URL for the configured server.

    Args:
        settings: The Postgres connection settings.
        password: The database password from the credential store.

    Returns:
        URL: The URL; log it only with ``render_as_string(hide_password=True)``.
    """
    return URL.create(
        POSTGRES_DRIVER,
        username=settings.user,
        password=password,
        host=settings.host,
        port=settings.port,
        database=settings.database,
    )


def create_postgres_engine(settings: PostgresSettings, password: str) -> Engine:
    """Return a PostgreSQL engine with a bounded connect timeout (no connection is opened).

    Args:
        settings: The Postgres connection settings.
        password: The database password from the credential store.

    Returns:
        Engine: The engine with ``connect_timeout`` and ``pool_pre_ping``.
    """
    return create_engine(
        postgres_url(settings, password),
        connect_args={"connect_timeout": settings.connect_timeout_seconds},
        pool_pre_ping=True,
    )


class EngineFactory(Protocol):
    """Creates engines for the storage selector."""

    def sqlite(self, path: Path) -> Engine:
        """Return a SQLite file engine for ``path``."""
        ...

    def postgres(self, settings: PostgresSettings, password: str) -> Engine:
        """Return a PostgreSQL engine for ``settings`` and ``password``."""
        ...


class DefaultEngineFactory:
    """``EngineFactory`` that delegates to the module functions."""

    def sqlite(self, path: Path) -> Engine:
        """Create the file's directory, then return ``create_sqlite_engine(path)``.

        SQLite creates a missing database file but not its directory, so a
        first run in a new data directory needs the directory created here.

        Args:
            path: The database file.

        Returns:
            Engine: The SQLite file engine.

        Raises:
            OSError: When the directory cannot be created.
        """
        path.parent.mkdir(parents=True, exist_ok=True)
        return create_sqlite_engine(path)

    def postgres(self, settings: PostgresSettings, password: str) -> Engine:
        """Return ``create_postgres_engine(settings, password)``.

        Args:
            settings: The Postgres connection settings.
            password: The database password.

        Returns:
            Engine: The PostgreSQL engine.
        """
        return create_postgres_engine(settings, password)
