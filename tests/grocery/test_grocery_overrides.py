"""Tests of the baseline override table in ``quicken_helper.grocery.overrides``."""

from __future__ import annotations

import json
import logging
from decimal import Decimal

import pytest

from quicken_helper.grocery.baseline import BaselineResolver
from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineQuery,
    BaselineSource,
    GroceryClass,
)
from quicken_helper.grocery.overrides import OverrideTable, parse_override_table
from tests.grocery.grocery_fakes import PURCHASE_DATE, FakePriceSource

_PATH = "synthetic-data/grocery/baseline-overrides.json"
_BLS_PRICE = BaselinePrice(
    source=BaselineSource.BLS,
    unit_price=Decimal("3.989"),
    unit="lb",
    period="2026-01",
)


def _table_text(*entries: dict[str, object], version: object = 1) -> str:
    """Return the JSON text of a table with the given entries."""
    return json.dumps({"schema_version": version, "entries": list(entries)})


def _entry(price: object = "4.10", **replaced: object) -> dict[str, object]:
    """Return one synthetic entry, with fields replaced."""
    entry: dict[str, object] = {
        "canonical": "Chicken Breast,  Boneless",
        "unit": "lb",
        "price": price,
        "note": "synthetic",
    }
    entry.update(replaced)
    return entry


class _Files:
    """Read seam over an in-memory mapping that records each read."""

    def __init__(self, files: dict[str, str]) -> None:
        """Hold the files by path."""
        self.files = files
        self.reads: list[str] = []

    def read(self, path: str) -> str | None:
        """Return the text at ``path``, or ``None`` when absent."""
        self.reads.append(path)
        return self.files.get(path)


def _table(text: str | None) -> tuple[OverrideTable, _Files]:
    """Return a table over one in-memory file (or no file)."""
    files = _Files({} if text is None else {_PATH: text})
    return OverrideTable(lambda: _PATH, files.read), files


def _query(name: str) -> BaselineQuery:
    """Return a query by name with no BLS mapping."""
    return BaselineQuery(
        name=name, bls_item=None, unit=None, purchase_date=PURCHASE_DATE
    )


def test_construction_reads_nothing() -> None:
    """Constructing the table does not call the read seam."""
    # Act
    _, files = _table(_table_text(_entry()))

    # Assert
    assert files.reads == []


def test_missing_table_means_no_overrides() -> None:
    """A missing table is valid, absent, and has no entries."""
    # Arrange
    table, _ = _table(None)

    # Act
    status = table.status()

    # Assert
    assert status.path == _PATH
    assert status.present is False
    assert status.valid is True
    assert status.entry_count == 0
    assert status.errors == ()
    assert table.lookup(_query("chicken breast, boneless")) is None


def test_valid_table_status_and_lookup() -> None:
    """A valid table reports its entries and serves a price by name."""
    # Arrange
    table, _ = _table(
        _table_text(_entry(), {"canonical": "eggs", "unit": " dozen ", "price": "3"})
    )

    # Act
    status = table.status()
    price = table.lookup(_query("chicken  breast, BONELESS"))
    eggs = table.lookup(_query("eggs"))

    # Assert
    assert (status.present, status.valid, status.entry_count) == (True, True, 2)
    assert price == BaselinePrice(
        source=BaselineSource.OVERRIDE, unit_price=Decimal("4.10"), unit="lb"
    )
    assert eggs is not None
    assert eggs.unit == "dozen"
    assert table.lookup(_query("lettuce")) is None


def test_price_string_read_as_decimal() -> None:
    """A decimal-string price is read as the exact ``Decimal``."""
    # Arrange
    table, _ = _table(_table_text(_entry("1.000001")))

    # Act
    price = table.lookup(_query("chicken breast, boneless"))

    # Assert
    assert price is not None
    assert isinstance(price.unit_price, Decimal)
    assert price.unit_price == Decimal("1.000001")
    assert str(price.unit_price) == "1.000001"


_INVALID_TABLES = [
    _table_text(_entry(), version=2),
    json.dumps({"schema_version": 1}),
    _table_text(_entry(4.10)),
    _table_text(_entry("abc")),
    _table_text(_entry("1.0000001")),
    _table_text(_entry("-1.00")),
    _table_text(_entry("1e2")),
    "{not json",
    json.dumps([1]),
    json.dumps({"schema_version": 1, "entries": [], "extra": 1}),
    _table_text(_entry(), version=True),
    json.dumps({"schema_version": 1, "entries": ["eggs"]}),
    _table_text(_entry(other="x")),
    _table_text(_entry(canonical=" ")),
    _table_text(_entry(unit=3)),
    _table_text(_entry(note=3)),
    _table_text(_entry(), _entry()),
]


@pytest.mark.parametrize("text", _INVALID_TABLES)
def test_invalid_table_reported_and_ignored(text: str) -> None:
    """An invalid table is reported with one error and resolution uses BLS."""
    # Arrange
    table, _ = _table(text)
    bls = FakePriceSource(prices={"chicken breast, boneless": _BLS_PRICE})
    resolver = BaselineResolver([table, bls])

    # Act
    status = table.status()
    resolved = resolver.resolve(
        GroceryClass.NECESSARY, _query("chicken breast, boneless")
    )

    # Assert
    assert status.present is True
    assert status.valid is False
    assert status.entry_count == 0
    assert len(status.errors) == 1
    assert resolved == _BLS_PRICE


def test_each_defect_is_reported() -> None:
    """A table with two defective entries reports two errors."""
    # Act
    entries, errors = parse_override_table(
        _table_text(_entry("abc"), _entry(canonical=""))
    )

    # Assert
    assert entries == {}
    assert len(errors) == 2
    assert "entries[0].price" in errors[0]
    assert "entries[1].canonical" in errors[1]


def test_invalid_table_logs_warning_without_path_or_price(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An invalid table logs one warning that holds no path and no price."""
    # Arrange
    table, _ = _table(_table_text(_entry("4.1234567")))

    # Act
    with caplog.at_level(logging.DEBUG, logger="quicken_helper.grocery.overrides"):
        table.status()
        table.status()
        table.lookup(_query("chicken breast, boneless"))

    # Assert
    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert _PATH not in message
    assert "4.1234567" not in message
    assert "4.12" not in message


def test_edited_table_takes_effect_on_next_call() -> None:
    """A changed file is parsed again; a removed file means no overrides."""
    # Arrange
    table, files = _table(_table_text(_entry("abc")))
    first = table.status()

    # Act
    files.files[_PATH] = _table_text(_entry("4.10"))
    second = table.status()
    price = table.lookup(_query("chicken breast, boneless"))
    del files.files[_PATH]
    third = table.status()

    # Assert
    assert first.valid is False
    assert (second.valid, second.entry_count) == (True, 1)
    assert price is not None
    assert (third.present, third.valid, third.entry_count) == (False, True, 0)
    assert table.lookup(_query("chicken breast, boneless")) is None
