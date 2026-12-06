"""Tests of baseline resolution in ``quicken_helper.grocery.baseline``."""

from __future__ import annotations

import json
from decimal import Decimal

from quicken_helper.grocery.baseline import (
    BaselineResolver,
    baseline_query,
    necessary_buckets,
)
from quicken_helper.grocery.model import (
    BaselineMapping,
    BaselinePrice,
    BaselineSource,
    GroceryClass,
    ListEntry,
)
from quicken_helper.grocery.overrides import OverrideTable
from tests.grocery.grocery_fakes import PURCHASE_DATE, FakePriceSource

_NUGGETS = ListEntry(
    canonical="chicken nuggets",
    baseline=BaselineMapping(
        equivalent="chicken breast, boneless", bls_item="FF1101", unit="lb"
    ),
)
_LETTUCE = ListEntry(canonical="lettuce")
_EGGS = ListEntry(
    canonical="eggs", baseline=BaselineMapping(bls_item="708111", unit="dozen")
)
_BLS_CHICKEN = BaselinePrice(
    source=BaselineSource.BLS,
    unit_price=Decimal("4.123"),
    unit="lb",
    period="2025-12",
)


def _overrides(*entries: tuple[str, str, str]) -> OverrideTable:
    """Return an override table over in-memory text with the given entries."""
    # Build one table entry per (canonical, unit, price) tuple.
    document = {
        "schema_version": 1,
        "entries": [
            {"canonical": canonical, "unit": unit, "price": price}
            for canonical, unit, price in entries
        ],
    }
    text = json.dumps(document)
    return OverrideTable(lambda: "synthetic-overrides.json", lambda _path: text)


def test_override_wins_over_bls() -> None:
    """With an override and a BLS value for one item, the override is used."""
    # Arrange
    overrides = _overrides(("chicken breast, boneless", "lb", "4.10"))
    bls = FakePriceSource(prices={"chicken breast, boneless": _BLS_CHICKEN})
    resolver = BaselineResolver([overrides, bls])

    # Act
    price = resolver.resolve(
        GroceryClass.NECESSARY, baseline_query(_NUGGETS, "unused", PURCHASE_DATE)
    )

    # Assert
    assert price == BaselinePrice(
        source=BaselineSource.OVERRIDE, unit_price=Decimal("4.10"), unit="lb"
    )
    assert bls.queries == []
    assert resolver.sources == (overrides, bls)


def test_bls_used_without_override() -> None:
    """With no override for the item, the BLS value is used."""
    # Arrange
    overrides = _overrides(("lettuce", "each", "1.50"))
    bls = FakePriceSource(prices={"chicken breast, boneless": _BLS_CHICKEN})
    resolver = BaselineResolver([overrides, bls])

    # Act
    price = resolver.resolve(
        GroceryClass.NECESSARY, baseline_query(_NUGGETS, "unused", PURCHASE_DATE)
    )

    # Assert
    assert price == _BLS_CHICKEN
    assert len(bls.queries) == 1
    assert bls.queries[0].bls_item == "FF1101"
    assert bls.queries[0].unit == "lb"
    assert bls.queries[0].purchase_date == PURCHASE_DATE


def test_bls_result_records_period() -> None:
    """A ``bls`` result carries its source and published period."""
    # Arrange
    resolver = BaselineResolver(
        [FakePriceSource(), FakePriceSource(prices={"eggs": _BLS_CHICKEN})]
    )

    # Act
    price = resolver.resolve(
        GroceryClass.NECESSARY, baseline_query(_EGGS, "unused", PURCHASE_DATE)
    )

    # Assert
    assert price is not None
    assert price.source is BaselineSource.BLS
    assert price.period == "2025-12"


def test_estimated_when_no_price() -> None:
    """With no price from any source the line is estimated at price paid."""
    # Arrange
    override = FakePriceSource()
    bls = FakePriceSource()
    resolver = BaselineResolver([override, bls])

    # Act
    price = resolver.resolve(
        GroceryClass.NECESSARY, baseline_query(_LETTUCE, "unused", PURCHASE_DATE)
    )
    assert price is not None
    line = necessary_buckets(
        price, Decimal("2.49"), quantity=Decimal("1"), pack_size=Decimal("1")
    )

    # Assert
    assert price == BaselinePrice(source=BaselineSource.ESTIMATED)
    assert price.period is None
    assert len(override.queries) == 1
    assert len(bls.queries) == 1
    assert line.necessary == Decimal("2.49")
    assert line.premium == Decimal("0")
    assert line.discretionary == Decimal("0")


def test_override_lookup_by_baseline_equivalent() -> None:
    """A chicken nuggets line uses the entry of its baseline equivalent."""
    # Arrange
    overrides = _overrides(
        ("chicken breast, boneless", "lb", "4.10"), ("chicken nuggets", "lb", "9.99")
    )
    resolver = BaselineResolver([overrides])

    # Act
    query = baseline_query(_NUGGETS, "unused", PURCHASE_DATE)
    price = resolver.resolve(GroceryClass.NECESSARY, query)

    # Assert
    assert query.name == "chicken breast, boneless"
    assert price is not None
    assert price.unit_price == Decimal("4.10")


def test_override_lookup_by_canonical_without_equivalent() -> None:
    """An entry with no equivalent is looked up by its canonical name."""
    # Arrange
    resolver = BaselineResolver([_overrides(("lettuce", "each", "1.50"))])

    # Act
    lettuce = baseline_query(_LETTUCE, "unused", PURCHASE_DATE)
    eggs = baseline_query(_EGGS, "unused", PURCHASE_DATE)
    price = resolver.resolve(GroceryClass.NECESSARY, lettuce)

    # Assert
    assert lettuce.name == "lettuce"
    assert (lettuce.bls_item, lettuce.unit) == (None, None)
    assert (eggs.name, eggs.bls_item, eggs.unit) == ("eggs", "708111", "dozen")
    assert price is not None
    assert (price.unit_price, price.unit) == (Decimal("1.50"), "each")


def test_query_without_entry_uses_fallback_name() -> None:
    """An item with no list entry is queried by the fallback name."""
    # Act
    query = baseline_query(None, "oat drink", PURCHASE_DATE)

    # Assert
    assert query.name == "oat drink"
    assert (query.bls_item, query.unit) == (None, None)


def test_discretionary_requests_no_baseline() -> None:
    """A discretionary item has no baseline and causes no lookup."""
    # Arrange
    override = FakePriceSource(prices={"candy": _BLS_CHICKEN})
    bls = FakePriceSource(prices={"candy": _BLS_CHICKEN})
    resolver = BaselineResolver([override, bls])

    # Act
    price = resolver.resolve(
        GroceryClass.DISCRETIONARY,
        baseline_query(ListEntry(canonical="candy"), "unused", PURCHASE_DATE),
    )

    # Assert
    assert price is None
    assert override.queries == []
    assert bls.queries == []


def test_necessary_buckets_use_price_and_pack_size() -> None:
    """A priced line is capped at the baseline; no pack size means estimated."""
    # Arrange
    price = BaselinePrice(
        source=BaselineSource.OVERRIDE, unit_price=Decimal("4.10"), unit="lb"
    )

    # Act
    priced = necessary_buckets(
        price, Decimal("7.99"), quantity=Decimal("1"), pack_size=Decimal("1.5")
    )
    unsized = necessary_buckets(
        price, Decimal("7.99"), quantity=Decimal("1"), pack_size=None
    )

    # Assert
    assert (priced.necessary, priced.premium) == (Decimal("6.15"), Decimal("1.84"))
    assert (unsized.necessary, unsized.premium) == (Decimal("7.99"), Decimal("0"))
