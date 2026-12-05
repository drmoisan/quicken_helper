"""Tests of the grocery value types in ``quicken_helper.grocery.model``."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import cast

import pytest

from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineSource,
    ClassSource,
    GroceryClass,
    GroceryItem,
    GroceryLine,
    JudgmentRequest,
    JudgmentResult,
    LineBuckets,
    PriceCacheEntry,
    TransactionBuckets,
)

_ONE = Decimal("1.00")
_ZERO = Decimal("0")

_ITEM = GroceryItem(
    order_key="example-retailer:SYN-ORDER-0001",
    item_sequence=0,
    description="eggs 12 ct",
    merchant="Example Market",
    quantity=Decimal("1"),
    unit_price=_ONE,
    line_total=_ONE,
    returned=False,
    purchase_date=date(2026, 1, 15),
    transaction_key="txn-0001",
)
_LINE_BUCKETS = LineBuckets(
    actual=_ONE, necessary=_ONE, premium=_ZERO, discretionary=_ZERO
)
_TRANSACTION_BUCKETS = TransactionBuckets(
    subtotal=_ONE, necessary=_ONE, premium=_ZERO, discretionary=_ZERO, status="ok"
)
_PRICE = BaselinePrice(source=BaselineSource.OVERRIDE, unit_price=_ONE, unit="lb")
_LINE = GroceryLine(
    order_key="example-retailer:SYN-ORDER-0001",
    item_sequence=0,
    transaction_key="txn-0001",
    description="eggs 12 ct",
    normalized_description="eggs",
    canonical="eggs",
    classification=GroceryClass.NECESSARY,
    class_source=ClassSource.LIST,
    is_deposit=False,
    baseline_source=BaselineSource.OVERRIDE,
    baseline_unit_price=_ONE,
    baseline_unit="dozen",
    baseline_period=None,
    quantity=Decimal("1"),
    pack_size=Decimal("1"),
    pack_unit="ct",
    buckets=_LINE_BUCKETS,
    flags=(),
    list_version="v1",
)
_CACHE_ENTRY = PriceCacheEntry(
    source="bls",
    series_id="APU0000708111",
    area_code="0000",
    year=2026,
    period="M01",
    value=Decimal("3.989"),
    unit="dozen",
    fetched_at=datetime(2026, 1, 20, tzinfo=UTC),
)

# Each money field of each dataclass, as (valid instance, field name).
_MONEY_FIELDS: tuple[tuple[object, str], ...] = (
    (_ITEM, "quantity"),
    (_ITEM, "unit_price"),
    (_ITEM, "line_total"),
    (_LINE_BUCKETS, "actual"),
    (_LINE_BUCKETS, "necessary"),
    (_LINE_BUCKETS, "premium"),
    (_LINE_BUCKETS, "discretionary"),
    (_TRANSACTION_BUCKETS, "subtotal"),
    (_TRANSACTION_BUCKETS, "necessary"),
    (_TRANSACTION_BUCKETS, "premium"),
    (_TRANSACTION_BUCKETS, "discretionary"),
    (_PRICE, "unit_price"),
    (_LINE, "baseline_unit_price"),
    (_LINE, "quantity"),
    (_LINE, "pack_size"),
    (_CACHE_ENTRY, "value"),
)


def _rebuild(valid: object, field_name: str, value: object) -> object:
    """Construct a copy of ``valid`` with one field replaced, re-running checks."""
    arguments = dict(vars(valid))
    arguments[field_name] = value
    constructor = cast("Callable[..., object]", type(valid))
    return constructor(**arguments)


@pytest.mark.parametrize(("valid", "field_name"), _MONEY_FIELDS)
@pytest.mark.parametrize("bad_value", [1, "1.00", Decimal("-0.01")])
def test_model_rejects_non_decimal_or_negative_amount(
    valid: object, field_name: str, bad_value: object
) -> None:
    """Every money field rejects an ``int``, a ``str``, and a negative amount."""
    # Arrange
    expected = ValueError if isinstance(bad_value, Decimal) else TypeError

    # Act / Assert
    with pytest.raises(expected, match=field_name):
        _rebuild(valid, field_name, bad_value)


@pytest.mark.parametrize(("valid", "field_name"), _MONEY_FIELDS)
def test_model_accepts_the_valid_amount(valid: object, field_name: str) -> None:
    """The rebuild helper constructs an equal value from valid fields."""
    # Act
    rebuilt = _rebuild(valid, field_name, getattr(valid, field_name))

    # Assert
    assert rebuilt == valid


@pytest.mark.parametrize("bad_value", [Decimal("NaN"), Decimal("Infinity")])
def test_model_rejects_non_finite_amount(bad_value: Decimal) -> None:
    """A money field rejects a value that is not finite."""
    # Act / Assert
    with pytest.raises(ValueError, match="finite"):
        _rebuild(_LINE_BUCKETS, "actual", bad_value)


def test_grocery_item_accepts_none_unit_price_and_line_total() -> None:
    """An item with no unit price and no line total is constructed (D-R04)."""
    # Act
    item = dataclasses.replace(_ITEM, unit_price=None, line_total=None)

    # Assert
    assert item.unit_price is None
    assert item.line_total is None
    assert item.eligibility is None


def test_estimated_price_needs_no_unit_price_and_others_do() -> None:
    """Only an ``estimated`` baseline price may omit the unit price."""
    # Act
    estimated = BaselinePrice(source=BaselineSource.ESTIMATED)

    # Assert
    assert estimated.unit_price is None
    with pytest.raises(TypeError, match="unit_price"):
        BaselinePrice(source=BaselineSource.BLS, unit_price=None, unit="lb")


def test_transaction_buckets_reject_unknown_status() -> None:
    """The status of transaction buckets is ``ok`` or ``mismatch`` only."""
    # Act
    mismatch = dataclasses.replace(_TRANSACTION_BUCKETS, status="mismatch")

    # Assert
    assert mismatch.status == "mismatch"
    with pytest.raises(ValueError, match="status"):
        dataclasses.replace(_TRANSACTION_BUCKETS, status="other")


def test_judgment_request_has_exactly_description_and_merchant() -> None:
    """A judgment request carries the description and the merchant only."""
    # Act
    names = [f.name for f in dataclasses.fields(JudgmentRequest)]

    # Assert
    assert names == ["description", "merchant"]


def test_judgment_result_defaults() -> None:
    """A judgment result defaults to no generic name and normal confidence."""
    # Act
    result = JudgmentResult(classification=GroceryClass.NECESSARY)

    # Assert
    assert result.generic_name is None
    assert result.low_confidence is False


def test_enum_values_are_the_protocol_strings() -> None:
    """The enum values are the strings stored and sent across the protocol."""
    # Assert
    assert [member.value for member in GroceryClass] == ["necessary", "discretionary"]
    assert [member.value for member in ClassSource] == ["List", "Judgment"]
    assert [member.value for member in BaselineSource] == [
        "override",
        "bls",
        "estimated",
    ]


def test_value_types_are_frozen() -> None:
    """A value type rejects assignment to a field."""
    # Arrange
    field_name = "actual"

    # Act / Assert
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(_LINE_BUCKETS, field_name, Decimal("2.00"))
