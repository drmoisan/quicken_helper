"""Tests for ``quicken_helper.grocery.item_source``.

Every test runs the adapter over the real upstream repositories on an
in-memory database built from the upstream registry builder. Orders, matches,
categorizer results, and corrections are synthetic; no file is created.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.categorization.exclusion import EligibleItem
from quicken_helper.categorization.matched_items import item_ref, refund_ref
from quicken_helper.categorization.records import ItemResult
from quicken_helper.grocery.item_source import GROCERY_CATEGORY, GroceryEligibility
from tests.categorization.categorization_storage_support import (
    VERSION_ONE,
    VERSION_TWO,
)
from tests.categorization.fakes import txn
from tests.grocery.grocery_item_source_support import (
    DATE_FROM,
    DATE_TO,
    ONE_DAY,
    ORDER_DATE,
    OTHER_CATEGORY,
    RETAILER,
    make_item,
    make_order,
    make_storage,
)


def test_item_source_returns_only_grocery_items_in_range_in_sequence() -> None:
    """Grocery items of the range are returned in order and item sequence."""
    # Arrange
    storage = make_storage()
    storage.add_order(
        make_order(
            "SYN-0001",
            make_item("Synthetic apples"),
            make_item("Synthetic sponge"),
            make_item("Synthetic bread"),
        )
    )
    storage.add_order(
        make_order(
            "SYN-0002", make_item("Synthetic milk"), order_date=date(2026, 1, 12)
        )
    )
    storage.add_order(
        make_order("SYN-0003", make_item("Synthetic eggs"), order_date=date(2026, 2, 1))
    )
    storage.match("SYN-0001", "key-1")
    storage.match("SYN-0002", "key-2")
    storage.match("SYN-0003", "key-3")
    storage.categorize("SYN-0001", 0)
    storage.categorize("SYN-0001", 1, OTHER_CATEGORY)
    storage.categorize("SYN-0001", 2)
    storage.categorize("SYN-0002", 0, key="key-2")
    storage.categorize("SYN-0003", 0, key="key-3")

    # Act
    items = storage.source().grocery_items(DATE_FROM, DATE_TO, {})

    # Assert
    # Compare the order key, sequence, and description of each returned item.
    assert [
        (item.order_key, item.item_sequence, item.description) for item in items
    ] == [
        ("example-grocer:SYN-0001", 0, "Synthetic apples"),
        ("example-grocer:SYN-0001", 2, "Synthetic bread"),
        ("example-grocer:SYN-0002", 0, "Synthetic milk"),
    ]


def test_item_source_maps_every_field() -> None:
    """Each field of a returned item has the value of its upstream source."""
    # Arrange
    storage = make_storage()
    storage.add_order(
        make_order(
            "SYN-0001",
            make_item("Synthetic filler"),
            make_item(
                "Synthetic cheese 8 oz",
                quantity="3",
                unit_price="2.25",
                line_total="6.75",
                returned=True,
            ),
        )
    )
    storage.match("SYN-0001", "key-mapped")
    storage.categorize("SYN-0001", 1, key="key-mapped")

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    assert len(items) == 1
    item = items[0]
    assert item.order_key == "example-grocer:SYN-0001"
    assert item.item_sequence == 1
    assert item.description == "Synthetic cheese 8 oz"
    assert item.merchant == RETAILER
    assert item.quantity == Decimal("3")
    assert isinstance(item.quantity, Decimal)
    assert item.unit_price == Decimal("2.25")
    assert isinstance(item.unit_price, Decimal)
    assert item.line_total == Decimal("6.75")
    assert isinstance(item.line_total, Decimal)
    assert item.returned is True
    assert item.purchase_date == ORDER_DATE
    assert item.transaction_key == "key-mapped"


def test_item_source_date_boundaries_are_inclusive() -> None:
    """Orders dated on either end are returned; one day outside is not."""
    # Arrange
    storage = make_storage()
    dates = {
        "SYN-BEFORE": DATE_FROM - ONE_DAY,
        "SYN-FROM": DATE_FROM,
        "SYN-TO": DATE_TO,
        "SYN-AFTER": DATE_TO + ONE_DAY,
    }
    # Store one matched grocery order per boundary date.
    for order_id, order_date in dates.items():
        storage.add_order(make_order(order_id, order_date=order_date))
        storage.match(order_id, f"key-{order_id}")
        storage.categorize(order_id, 0, key=f"key-{order_id}")

    # Act
    items = storage.source().grocery_items(DATE_FROM, DATE_TO, {})

    # Assert
    # Collect the order keys of the returned items.
    assert sorted(item.order_key for item in items) == [
        "example-grocer:SYN-FROM",
        "example-grocer:SYN-TO",
    ]


def test_item_source_without_dates_is_unbounded() -> None:
    """An omitted end of the range excludes no order on that side."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001", order_date=date(2020, 1, 1)))
    storage.add_order(make_order("SYN-0002", order_date=date(2030, 1, 1)))
    storage.match("SYN-0001", "key-1")
    storage.match("SYN-0002", "key-2")
    storage.categorize("SYN-0001", 0)
    storage.categorize("SYN-0002", 0, key="key-2")

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    assert len(items) == 2


def test_unmatched_order_yields_no_item() -> None:
    """A grocery-categorized order without a match contributes nothing."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001"))
    storage.categorize("SYN-0001", 0)

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    assert list(items) == []


def test_items_carry_transaction_of_lowest_position_charge_target() -> None:
    """Every item carries the transaction of the first matched charge."""
    # Arrange
    storage = make_storage()
    storage.add_order(
        make_order(
            "SYN-0001",
            make_item("Synthetic apples"),
            make_item("Synthetic bread"),
            charge_count=2,
        )
    )
    storage.match("SYN-0001", "key-later", position=1)
    storage.match("SYN-0001", "key-first", position=0)
    storage.categorize("SYN-0001", 0, key="key-first")
    storage.categorize("SYN-0001", 1, key="key-first")

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    # Every item of the order names the lowest-position charge transaction.
    assert [item.transaction_key for item in items] == ["key-first", "key-first"]


@pytest.mark.parametrize(
    ("stored", "corrected", "expected_count"),
    [
        (GROCERY_CATEGORY, OTHER_CATEGORY, 0),
        (OTHER_CATEGORY, GROCERY_CATEGORY, 1),
    ],
)
def test_user_correction_overrides_stored_category(
    stored: str, corrected: str, expected_count: int
) -> None:
    """The manual correction of an item replaces its stored category."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001"))
    storage.match("SYN-0001", "key-1")
    storage.categorize("SYN-0001", 0, stored)
    storage.categorization.record_correction(
        item_ref(RETAILER, "SYN-0001", 0), "Synthetic apples", RETAILER, corrected
    )

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    assert len(items) == expected_count


def test_correction_without_stored_result_is_used() -> None:
    """A correction to groceries returns an item that has no stored result."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001"))
    storage.match("SYN-0001", "key-1")
    storage.categorization.record_correction(
        item_ref(RETAILER, "SYN-0001", 0),
        "Synthetic apples",
        RETAILER,
        GROCERY_CATEGORY,
    )

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    assert len(items) == 1


def test_refund_references_are_ignored() -> None:
    """A matched refund adds no item, even with a grocery category stored."""
    # Arrange
    storage = make_storage()
    storage.add_order(
        make_order("SYN-0001", make_item(returned=True), refunds=(0,)),
    )
    storage.match("SYN-0001", "key-charge")
    storage.match("SYN-0001", "key-refund", kind="refund")
    storage.categorize("SYN-0001", 0, key="key-charge")
    storage.categorization.save_item_results(
        [
            ItemResult(
                refund_ref(RETAILER, "SYN-0001", 0),
                VERSION_ONE,
                "run-synthetic-1",
                "key-refund",
                category=GROCERY_CATEGORY,
            )
        ]
    )

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    # Only the purchase line is returned, on the charge transaction.
    assert [(item.item_sequence, item.transaction_key) for item in items] == [
        (0, "key-charge")
    ]


def test_refund_only_match_yields_no_item() -> None:
    """An order whose only match is a refund target contributes nothing."""
    # Arrange
    storage = make_storage()
    storage.add_order(
        make_order("SYN-0001", make_item(returned=True), refunds=(0,)),
    )
    storage.match("SYN-0001", "key-refund", kind="refund")
    storage.categorize("SYN-0001", 0, key="key-refund")

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    assert list(items) == []


def test_results_of_another_definition_version_are_ignored() -> None:
    """Results stored under another version yield no item."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001"))
    storage.match("SYN-0001", "key-1")
    storage.categorize("SYN-0001", 0, version=VERSION_TWO)

    # Act
    items = storage.source(VERSION_ONE).grocery_items(None, None, {})

    # Assert
    assert list(items) == []
    assert storage.version_calls == [VERSION_ONE]


def test_item_with_none_amounts_is_passed_through() -> None:
    """An item without a unit price and a line total keeps ``None`` for both."""
    # Arrange
    storage = make_storage()
    storage.add_order(
        make_order("SYN-0001", make_item(unit_price=None, line_total=None))
    )
    storage.match("SYN-0001", "key-1")
    storage.categorize("SYN-0001", 0)

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    assert len(items) == 1
    assert items[0].unit_price is None
    assert items[0].line_total is None


def test_eligibility_is_built_by_classify_item_for_a_loaded_transaction() -> None:
    """A loaded outflow gives the item an eligibility handle."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001", make_item("Synthetic apples")))
    storage.match("SYN-0001", "key-1")
    storage.categorize("SYN-0001", 0)

    # Act
    items = storage.source().grocery_items(None, None, {"key-1": txn("-10.00")})

    # Assert
    handle = items[0].eligibility
    assert isinstance(handle, GroceryEligibility)
    assert isinstance(handle.item, EligibleItem)
    assert handle.item.item_ref == "example-grocer:SYN-0001:item:0"
    assert handle.item.description == "Synthetic apples"
    assert handle.item.merchant == RETAILER
    assert handle.purchase_date == ORDER_DATE


def test_eligibility_is_built_from_the_stored_result_without_a_loaded_transaction() -> (
    None
):
    """With no loaded transaction the stored result gives the handle."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001", make_item("Synthetic apples")))
    storage.match("SYN-0001", "key-1")
    storage.categorize("SYN-0001", 0)

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    assert len(items) == 1
    handle = items[0].eligibility
    assert isinstance(handle, GroceryEligibility)
    assert isinstance(handle.item, EligibleItem)
    assert handle.item.item_ref == "example-grocer:SYN-0001:item:0"
    assert handle.item.description == "Synthetic apples"
    assert handle.item.merchant == RETAILER
    assert handle.purchase_date == ORDER_DATE


def test_eligibility_is_none_for_a_stored_exclusion() -> None:
    """A stored exclusion gives no handle, even for an item corrected to groceries."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001"))
    storage.match("SYN-0001", "key-1")
    reference = item_ref(RETAILER, "SYN-0001", 0)
    storage.categorization.save_item_results(
        [
            ItemResult(
                reference,
                VERSION_ONE,
                "run-synthetic-1",
                "key-1",
                excluded_reason="transfer",
            )
        ]
    )
    storage.categorization.record_correction(
        reference, "Synthetic apples", RETAILER, GROCERY_CATEGORY
    )

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    assert len(items) == 1
    assert items[0].eligibility is None


def test_eligibility_is_none_for_a_correction_without_a_stored_result() -> None:
    """A corrected item without a stored result and a loaded transaction has no handle."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001"))
    storage.match("SYN-0001", "key-1")
    storage.categorization.record_correction(
        item_ref(RETAILER, "SYN-0001", 0),
        "Synthetic apples",
        RETAILER,
        GROCERY_CATEGORY,
    )

    # Act
    items = storage.source().grocery_items(None, None, {})

    # Assert
    assert len(items) == 1
    assert items[0].eligibility is None


def test_eligibility_is_none_when_classify_item_excludes() -> None:
    """A loaded inflow is excluded as income; the item is still returned."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001"))
    storage.match("SYN-0001", "key-1")
    storage.categorize("SYN-0001", 0)

    # Act
    items = storage.source().grocery_items(None, None, {"key-1": txn("25.00")})

    # Assert
    assert len(items) == 1
    assert items[0].eligibility is None


def test_foreign_mapping_value_counts_as_not_loaded() -> None:
    """A mapping value that is no transaction leaves the stored result in charge."""
    # Arrange
    storage = make_storage()
    storage.add_order(make_order("SYN-0001"))
    storage.match("SYN-0001", "key-1")
    storage.categorize("SYN-0001", 0)

    # Act
    items = storage.source().grocery_items(None, None, {"key-1": object()})

    # Assert
    assert len(items) == 1
    handle = items[0].eligibility
    assert isinstance(handle, GroceryEligibility)
    assert handle.item.item_ref == "example-grocer:SYN-0001:item:0"


def test_construction_calls_no_accessor() -> None:
    """The accessors are called by ``grocery_items``, not by the constructor."""
    # Arrange
    storage = make_storage()

    # Act
    storage.source()

    # Assert
    assert storage.version_calls == []
