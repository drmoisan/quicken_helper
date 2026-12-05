"""Fixtures of the orders tests: a new in-memory database per test and a clock."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fake_clock import FIXED_TIME, FakeClock

from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import Database, create_memory_database


@pytest.fixture
def clock() -> FakeClock:
    """Return a new fixed clock."""
    return FakeClock()


@pytest.fixture
def database() -> Iterator[Database]:
    """Yield a new in-memory database with every migration applied; dispose it after."""
    database = create_memory_database(build_registry(), clock=lambda: FIXED_TIME)
    yield database
    database.engine.dispose()
