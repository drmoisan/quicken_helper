"""Deterministic storage helpers shared by the categorization tests.

Every value is synthetic. The clock advances one minute per call and the id
factory counts from 1, so a test can assert the exact stored timestamps and
identifiers.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from quicken_helper.categorization.repository import CategorizationRepository
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import Database, create_memory_database

FIXED_TIME = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
VERSION_ONE = "definition-version-1"
VERSION_TWO = "definition-version-2"


def stepping_clock() -> Callable[[], datetime]:
    """Return a clock that starts at ``FIXED_TIME`` and adds a minute per call.

    Returns:
        Callable[[], datetime]: The clock.
    """
    calls: list[int] = []

    def clock() -> datetime:
        """Return the next synthetic instant."""
        calls.append(1)
        return FIXED_TIME + timedelta(minutes=len(calls) - 1)

    return clock


def tick(count: int) -> datetime:
    """Return the instant of clock call ``count`` (zero-based).

    Args:
        count: The zero-based call index.

    Returns:
        datetime: ``FIXED_TIME`` plus ``count`` minutes.
    """
    return FIXED_TIME + timedelta(minutes=count)


def counting_ids() -> Callable[[], str]:
    """Return an id factory that yields ``id-1``, ``id-2``, and so on.

    Returns:
        Callable[[], str]: The factory.
    """
    issued: list[int] = []

    def next_id() -> str:
        """Return the next synthetic identifier."""
        issued.append(1)
        return f"id-{len(issued)}"

    return next_id


def memory_database() -> Database:
    """Return an in-memory database built from the upstream registry builder.

    Returns:
        Database: A database holding every registered table.
    """
    return create_memory_database(build_registry(), clock=lambda: FIXED_TIME)


def make_repository(
    database: Database | None = None,
) -> tuple[CategorizationRepository, Database]:
    """Return a repository over an in-memory database with deterministic sources.

    Args:
        database: An existing database, or ``None`` for a new one.

    Returns:
        tuple[CategorizationRepository, Database]: The repository and its database.
    """
    target = database if database is not None else memory_database()
    repository = CategorizationRepository(
        target, clock=stepping_clock(), id_factory=counting_ids()
    )
    return repository, target
