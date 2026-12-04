"""Tests for ``quicken_helper.storage.types.ExactDecimal`` (in-memory SQLite only)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from hypothesis import given, settings, strategies as st
from sqlalchemy import (
    Column,
    Engine,
    Integer,
    MetaData,
    Table,
    create_engine,
    func,
    insert,
    select,
    text,
)
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.exc import StatementError
from sqlalchemy.schema import CreateTable

from quicken_helper.storage.errors import InvalidMoneyValueError
from quicken_helper.storage.types import ExactDecimal

AMOUNT = ExactDecimal(10, 2)


def _engine_and_table() -> tuple[Engine, Table]:
    """Return a fresh in-memory SQLite engine with a created ``money`` table."""
    engine = create_engine("sqlite+pysqlite://")
    metadata = MetaData()
    table = Table(
        "money",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("amount", ExactDecimal(10, 2)),
    )
    metadata.create_all(engine)
    return engine, table


def _round_trip(engine: Engine, table: Table, value: Decimal | None) -> object:
    """Insert ``value`` and return the value read back through the column type."""
    with engine.begin() as connection:
        connection.execute(insert(table).values(amount=value))
        return connection.execute(select(table.c.amount)).scalar_one()


def _row_count(engine: Engine, table: Table) -> int:
    """Return the number of rows in ``table``."""
    with engine.connect() as connection:
        return connection.execute(select(func.count()).select_from(table)).scalar_one()


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("12.34"), Decimal("12.34")),
        (Decimal("-7.05"), Decimal("-7.05")),
        (Decimal("1.1"), Decimal("1.10")),
        (Decimal("0"), Decimal("0.00")),
        (Decimal("99999999.99"), Decimal("99999999.99")),
    ],
)
def test_exact_decimal_round_trips_on_sqlite(value: Decimal, expected: Decimal) -> None:
    """Values read back as equal ``Decimal`` values at the column scale."""
    # Arrange
    engine, table = _engine_and_table()

    # Act
    result = _round_trip(engine, table, value)

    # Assert
    assert isinstance(result, Decimal)
    assert result == expected
    assert str(result) == str(expected)


@settings(max_examples=60, deadline=None)
@given(
    st.decimals(
        min_value=Decimal("-99999999.99"),
        max_value=Decimal("99999999.99"),
        places=2,
        allow_nan=False,
        allow_infinity=False,
    )
)
def test_exact_decimal_round_trip_property(value: Decimal) -> None:
    """Every decimal within precision and scale round-trips exactly."""
    # Arrange
    engine, table = _engine_and_table()

    # Act
    result = _round_trip(engine, table, value)

    # Assert
    assert result == value


def test_exact_decimal_stores_fixed_point_text_on_sqlite() -> None:
    """SQLite stores fixed-point text; exponent input is stored without exponent."""
    # Arrange
    engine, table = _engine_and_table()

    # Act
    _round_trip(engine, table, Decimal("1E+2"))
    with engine.connect() as connection:
        raw = connection.execute(text("SELECT amount, typeof(amount) FROM money")).one()

    # Assert
    assert tuple(raw) == ("100.00", "text")


def test_exact_decimal_compiles_numeric_for_postgresql() -> None:
    """The PostgreSQL DDL declares ``NUMERIC(10, 2)``; SQLite declares text."""
    # Arrange
    _, table = _engine_and_table()

    # Act
    postgres_ddl = str(CreateTable(table).compile(dialect=postgresql.dialect()))
    sqlite_ddl = str(CreateTable(table).compile(dialect=sqlite.dialect()))

    # Assert
    assert "amount NUMERIC(10, 2)" in postgres_ddl
    assert "amount VARCHAR" in sqlite_ddl


def test_exact_decimal_postgresql_bind_returns_quantized_decimal() -> None:
    """PostgreSQL receives the quantized ``Decimal``; results stay ``Decimal``."""
    # Arrange
    dialect = postgresql.dialect()

    # Act
    bound = AMOUNT.process_bind_param(Decimal("1.1"), dialect)
    result = AMOUNT.process_result_value(Decimal("2.50"), dialect)

    # Assert
    assert isinstance(bound, Decimal)
    assert str(bound) == "1.10"
    assert result == Decimal("2.50")
    assert AMOUNT.process_result_value(None, dialect) is None


@pytest.mark.parametrize("value", [1.5, 2, True, "1.50"])
def test_exact_decimal_rejects_non_decimal_types(value: object) -> None:
    """``float``, ``int``, ``bool``, and ``str`` raise ``TypeError``; no row is written."""
    # Arrange
    engine, table = _engine_and_table()

    # Act
    with pytest.raises(TypeError, match="Decimal values only"):
        AMOUNT.process_bind_param(value, sqlite.dialect())
    with pytest.raises(StatementError) as caught, engine.begin() as connection:
        connection.execute(insert(table).values(amount=value))

    # Assert
    assert isinstance(caught.value.orig, TypeError)
    assert _row_count(engine, table) == 0


@pytest.mark.parametrize(
    "value",
    [
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
        Decimal("1.005"),
        Decimal("123456789.00"),
    ],
)
def test_exact_decimal_rejects_invalid_values(value: Decimal) -> None:
    """NaN, infinity, rounding, and precision overflow raise; no row is written."""
    # Arrange
    engine, table = _engine_and_table()

    # Act
    with pytest.raises(InvalidMoneyValueError):
        AMOUNT.process_bind_param(value, postgresql.dialect())
    with pytest.raises(StatementError) as caught, engine.begin() as connection:
        connection.execute(insert(table).values(amount=value))

    # Assert
    assert isinstance(caught.value.orig, InvalidMoneyValueError)
    assert _row_count(engine, table) == 0


def test_exact_decimal_binds_none_as_null() -> None:
    """``None`` binds as SQL ``NULL`` and reads back as ``None``."""
    # Arrange
    engine, table = _engine_and_table()

    # Act
    result = _round_trip(engine, table, None)

    # Assert
    assert result is None
    assert AMOUNT.process_bind_param(None, sqlite.dialect()) is None


@pytest.mark.parametrize(("precision", "scale"), [(0, 0), (4, 5), (4, -1)])
def test_exact_decimal_rejects_invalid_precision_or_scale(
    precision: int, scale: int
) -> None:
    """An impossible precision or scale is rejected at construction."""
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="precision"):
        ExactDecimal(precision, scale)
