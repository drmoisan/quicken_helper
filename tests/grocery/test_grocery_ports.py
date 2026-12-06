"""Tests that in-memory fakes satisfy the Protocols of ``grocery.ports``."""

from __future__ import annotations

from decimal import Decimal

from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineQuery,
    BaselineSource,
    GroceryClass,
    GroceryCorrection,
    GroceryLists,
    JudgmentRequest,
    JudgmentResult,
    ListEntry,
)
from quicken_helper.grocery.ports import (
    BaselinePriceSource,
    GroceryItemSource,
    GroceryJudge,
    GroceryListStore,
    GroceryRepository,
)
from tests.grocery.grocery_fakes import (
    PURCHASE_DATE,
    FakeItemSource,
    FakeJudge,
    FakeListStore,
    FakePriceSource,
    FakeRepository,
    make_item,
)

_LISTS = GroceryLists(
    necessary=(ListEntry(canonical="eggs"),),
    discretionary=(ListEntry(canonical="candy"),),
)


def test_fakes_satisfy_each_protocol() -> None:
    """Each fake is assignable to its Protocol and answers through it.

    The typed assignments are the Pyright strict proof; the calls show that
    each Protocol method is usable through the Protocol type.
    """
    # Arrange
    item = make_item("eggs 12 ct")
    price = BaselinePrice(
        source=BaselineSource.OVERRIDE, unit_price=Decimal("4.10"), unit="lb"
    )
    judgment = JudgmentResult(classification=GroceryClass.NECESSARY)
    source: GroceryItemSource = FakeItemSource(items=(item,))
    judge: GroceryJudge = FakeJudge(default=judgment)
    prices: BaselinePriceSource = FakePriceSource(prices={"eggs": price})
    repository: GroceryRepository = FakeRepository()
    store: GroceryListStore = FakeListStore(lists=_LISTS)
    query = BaselineQuery(
        name="eggs", bls_item=None, unit=None, purchase_date=PURCHASE_DATE
    )
    correction = GroceryCorrection(
        normalized_description="eggs",
        classification=GroceryClass.NECESSARY,
        canonical=None,
    )

    # Act
    items = source.grocery_items(None, None, {})
    answer = judge.judge(
        JudgmentRequest(description="eggs 12 ct", merchant="Example Market"), None
    )
    found = prices.lookup(query)
    repository.put_judgment("eggs", "Example Market", "v1", judgment)
    repository.add_correction(correction)
    store.save(_LISTS)

    # Assert
    assert tuple(items) == (item,)
    assert answer == judgment
    assert found == price
    assert repository.get_judgment("eggs", "Example Market", "v1") == judgment
    assert repository.get_judgment("eggs", "Example Market", "v2") is None
    assert tuple(repository.corrections()) == (correction,)
    assert tuple(repository.item_lines()) == ()
    assert tuple(repository.transaction_summaries()) == ()
    assert tuple(repository.cached_prices("bls", "APU0000708111")) == ()
    assert store.load().lists == _LISTS
    assert store.load().error is None
