"""Integration tests of the storage package against a real Postgres 16 server.

These tests run only in the ``postgres-integration`` CI job, which starts a
``postgres:16`` service container and sets ``QUICKEN_HELPER_TEST_POSTGRES_URL``
to a password-free URL. Without that variable the module is skipped with a
reason. Each test starts from an empty ``public`` schema.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from decimal import Decimal

import pytest
from selection_fakes import (
    FIXED_TIME,
    POSTGRES_DOCUMENT,
    RecordingEngineFactory,
    make_selector,
)
from sqlalchemy import (
    Column,
    Engine,
    MetaData,
    String,
    Table,
    create_engine,
    select,
    text as sql_text,
)

from quicken_helper.storage.catalog import CORE_PACKAGE, build_registry
from quicken_helper.storage.database import Database
from quicken_helper.storage.migrations import MigrationRunner, SchemaVersion
from quicken_helper.storage.types import ExactDecimal
from quicken_helper.storage.upsert import upsert

pytestmark = pytest.mark.integration

URL_ENV = "QUICKEN_HELPER_TEST_POSTGRES_URL"
POSTGRES_URL = os.environ.get(URL_ENV, "")
if not POSTGRES_URL:
    pytest.skip(
        f"{URL_ENV} is not set; the Postgres lane runs in the postgres-integration CI job",
        allow_module_level=True,
    )

OTHER_ID = "synthetic-other-id"


def money_table(metadata: MetaData) -> Table:
    """Return a two-column table keyed by ``id`` with an ``ExactDecimal`` amount.

    Args:
        metadata: The metadata that owns the table.

    Returns:
        Table: ``integration_money(id TEXT PRIMARY KEY, amount NUMERIC(12, 2))``.
    """
    return Table(
        "integration_money",
        metadata,
        Column("id", String, primary_key=True),
        Column("amount", ExactDecimal(12, 2), nullable=False),
    )


@pytest.fixture
def engine() -> Iterator[Engine]:
    """Yield an engine of the test server whose ``public`` schema was recreated.

    Yields:
        Engine: The engine; it is disposed after the test.
    """
    server = create_engine(POSTGRES_URL, pool_pre_ping=True)
    with server.begin() as connection:
        connection.execute(sql_text("DROP SCHEMA IF EXISTS public CASCADE"))
        connection.execute(sql_text("CREATE SCHEMA public"))
    yield server
    server.dispose()


def test_postgres_migrations_apply_once(engine: Engine) -> None:
    """Every registered migration applies once on Postgres; a rerun applies nothing.

    The run order is core version 1 first, then the downstream packages by name;
    the applied versions read back sorted, so core version 1 is last.
    """
    # Arrange
    database = Database(engine)
    runner = MigrationRunner(clock=lambda: FIXED_TIME)

    # Act
    first = runner.apply(database, build_registry())
    second = runner.apply(database, build_registry())

    # Assert
    assert database.dialect_name == "postgresql"
    assert [(m.package, m.version) for m in first] == [
        (CORE_PACKAGE, 1),
        ("quicken_helper.categorization", 1),
        ("quicken_helper.grocery", 1),
        ("quicken_helper.orders", 1),
        ("quicken_helper.orders.adapters", 1),
        ("quicken_helper.splits", 1),
    ]
    assert second == ()
    assert runner.applied(database) == (
        SchemaVersion("quicken_helper.categorization", 1),
        SchemaVersion("quicken_helper.grocery", 1),
        SchemaVersion("quicken_helper.orders", 1),
        SchemaVersion("quicken_helper.orders.adapters", 1),
        SchemaVersion("quicken_helper.splits", 1),
        SchemaVersion(CORE_PACKAGE, 1),
    )


def test_postgres_exact_decimal_round_trip(engine: Engine) -> None:
    """``ExactDecimal`` stores ``NUMERIC`` and reads back the quantized ``Decimal``."""
    # Arrange
    metadata = MetaData()
    table = money_table(metadata)
    metadata.create_all(engine)
    database = Database(engine)

    # Act
    with database.transaction() as connection:
        connection.execute(
            table.insert(),
            [
                {"id": "a", "amount": Decimal("1.1")},
                {"id": "b", "amount": Decimal("-12345.67")},
            ],
        )
    with database.transaction() as connection:
        rows = connection.execute(select(table).order_by(table.c.id)).all()

    # Assert
    assert [(row.id, row.amount) for row in rows] == [
        ("a", Decimal("1.10")),
        ("b", Decimal("-12345.67")),
    ]
    assert all(isinstance(row.amount, Decimal) for row in rows)


def test_postgres_upsert_inserts_and_updates(engine: Engine) -> None:
    """``upsert`` inserts new keys and updates existing keys with ``ON CONFLICT``."""
    # Arrange
    metadata = MetaData()
    table = money_table(metadata)
    metadata.create_all(engine)
    database = Database(engine)
    with database.transaction() as connection:
        upsert(
            connection,
            table,
            [{"id": "a", "amount": Decimal("1.00")}],
            key_columns=["id"],
        )

    # Act
    with database.transaction() as connection:
        upsert(
            connection,
            table,
            [
                {"id": "a", "amount": Decimal("2.50")},
                {"id": "b", "amount": Decimal("3.00")},
            ],
            key_columns=["id"],
        )
    with database.transaction() as connection:
        rows = connection.execute(select(table).order_by(table.c.id)).all()

    # Assert
    assert [(row.id, row.amount) for row in rows] == [
        ("a", Decimal("2.50")),
        ("b", Decimal("3.00")),
    ]


def test_postgres_identity_adopted_then_mismatch(engine: Engine) -> None:
    """The first probe adopts a new identity; a different setting then mismatches."""
    # Arrange
    first, _, settings, _ = make_selector(
        settings_document=POSTGRES_DOCUMENT,
        factory=RecordingEngineFactory(postgres_engines=[engine]),
    )
    second_engine = create_engine(POSTGRES_URL, pool_pre_ping=True)
    second, _, _, _ = make_selector(
        settings_document={
            "storage": {"engine": "postgres", "database_id": OTHER_ID},
        },
        factory=RecordingEngineFactory(postgres_engines=[second_engine]),
    )

    # Act
    adopted = first.status()
    mismatched = second.status()

    # Assert
    assert adopted.state == "ready"
    assert adopted.engine == "postgres"
    assert settings.current().storage.database_id == "synthetic-id-1"
    assert mismatched.state == "identity_mismatch"
    second_engine.dispose()
