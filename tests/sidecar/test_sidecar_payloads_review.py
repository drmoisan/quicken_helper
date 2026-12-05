"""Tests for ``quicken_helper.sidecar.payloads_review``.

The readers are called with literal params objects and the serializers with
hand-built review records; no storage, file, or network is used. Every value
is synthetic (payee ``Example Store``, amount ``-42.10``).
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from quicken_helper.sidecar.framing import RpcError
from quicken_helper.sidecar.payloads_review import (
    read_approve_params,
    read_build_params,
    read_no_review_params,
    read_set_category_params,
    read_set_tag_params,
    read_split_mode_params,
    serialize_amount,
    serialize_row,
    serialize_rows,
)
from quicken_helper.splits.flags import SplitMode
from quicken_helper.splits.review_records import (
    ReviewItemView,
    ReviewRow,
    SplitBuildRecord,
    StoredItemAllocation,
    StoredSplit,
)

DECIMAL_TEXT = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
WIDGET_REF = "example-retailer:SYN-ORDER-0001:item:0"


def _record(*, day: date | None) -> SplitBuildRecord:
    """Return a stored build with one split of one item."""
    split = StoredSplit(
        position=0,
        category="Groceries",
        tag="",
        memo="Example Widget",
        amount=Decimal("-42.1"),
        items=(StoredItemAllocation(item_key=WIDGET_REF, amount=Decimal("-42.10")),),
    )
    return SplitBuildRecord(
        transaction_key="txn-0001",
        retailer="example-retailer",
        order_id="SYN-ORDER-0001",
        transaction_amount=Decimal("-42.10"),
        transaction_date=day,
        payee="Example Store",
        split_mode="per_category_tag",
        input_fingerprint="0" * 64,
        review_state="pending",
        flag_reasons=("fee_kinds_unknown",),
        built_at="2025-06-01T12:00:00+00:00",
        approved_at=None,
        splits=(split,),
    )


def _rpc_error(reader: Any, params: dict[str, Any]) -> RpcError:
    """Return the ``RpcError`` that ``reader(params)`` raises."""
    with pytest.raises(RpcError) as caught:
        reader(params)
    return caught.value


@pytest.mark.parametrize(
    ("reader", "params"),
    [
        (read_build_params, {"transaction_keys": "txn-0001"}),
        (read_build_params, {"transaction_keys": [1]}),
        (read_build_params, {"other": True}),
        (read_no_review_params, {"x": 1}),
        (read_approve_params, {}),
        (read_approve_params, {"transaction_key": 7}),
        (read_set_category_params, {"transaction_key": "txn-0001", "item_key": "k"}),
        (
            read_set_tag_params,
            {"transaction_key": "txn-0001", "position": -1, "tag": ""},
        ),
        (read_set_tag_params, {"transaction_key": "txn-0001", "position": 0}),
        (read_split_mode_params, {"split_mode": 1}),
        (read_split_mode_params, {"split_mode": "per_item", "extra": 1}),
    ],
)
def test_malformed_params_rejected(reader: Any, params: dict[str, Any]) -> None:
    """A missing, extra, or wrongly typed param is -32602."""
    # Arrange / Act
    error = _rpc_error(reader, params)

    # Assert
    assert error.code == -32602


def test_unknown_split_mode_rejected() -> None:
    """A split mode outside the settings literal is -32602 naming ``split_mode``."""
    # Arrange / Act
    error = _rpc_error(read_split_mode_params, {"split_mode": "category_tag"})

    # Assert
    assert error.code == -32602
    assert error.data == {"param": "split_mode", "reason": "unknown split mode"}


def test_readers_return_their_values() -> None:
    """Each reader returns the typed values of well-formed params."""
    # Arrange / Act
    built = read_build_params({"transaction_keys": ["txn-0001", "txn-0002"]})
    every = read_build_params({})
    approve = read_approve_params({"transaction_key": "txn-0001"})
    category = read_set_category_params(
        {"transaction_key": "txn-0001", "item_key": WIDGET_REF, "category": "Garden"}
    )
    tag = read_set_tag_params(
        {"transaction_key": "txn-0001", "position": 2, "tag": "x"}
    )
    mode = read_split_mode_params({"split_mode": "per_item"})
    read_no_review_params({})

    # Assert
    assert built == ("txn-0001", "txn-0002")
    assert every is None
    assert approve == "txn-0001"
    assert category == ("txn-0001", WIDGET_REF, "Garden")
    assert tag == ("txn-0001", 2, "x")
    assert mode is SplitMode.PER_ITEM


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("-42.1"), "-42.10"),
        (Decimal("5"), "5.00"),
        (Decimal("1E+2"), "100.00"),
        (Decimal("0.00"), "0.00"),
    ],
)
def test_serialize_amount_quantizes_to_two_places(
    value: Decimal, expected: str
) -> None:
    """Amounts are two-place positional text without an exponent."""
    # Arrange / Act
    text = serialize_amount(value)

    # Assert
    assert text == expected
    assert DECIMAL_TEXT.match(text)


def test_serialize_row_writes_every_field() -> None:
    """A row carries its date, amounts as decimal text, splits, and items."""
    # Arrange
    items = (
        ReviewItemView(
            item_key=WIDGET_REF,
            description="Example Widget",
            category="Groceries",
            amount=Decimal("-42.10"),
            flags=("item_review",),
        ),
    )
    row = ReviewRow(record=_record(day=date(2025, 3, 4)), items=items)

    # Act
    payload = serialize_row(row)

    # Assert
    assert payload == {
        "transaction_key": "txn-0001",
        "date": "2025-03-04",
        "payee": "Example Store",
        "amount": "-42.10",
        "review_state": "pending",
        "flag_reasons": ["fee_kinds_unknown"],
        "splits": [
            {
                "position": 0,
                "category": "Groceries",
                "tag": "",
                "memo": "Example Widget",
                "amount": "-42.10",
                "item_keys": [WIDGET_REF],
            }
        ],
        "items": [
            {
                "item_key": WIDGET_REF,
                "description": "Example Widget",
                "category": "Groceries",
                "amount": "-42.10",
                "flags": ["item_review"],
            }
        ],
    }


def test_serialize_row_writes_null_date_category_and_amount() -> None:
    """An undated row and an item without category or allocation use ``null``."""
    # Arrange
    item = ReviewItemView(
        item_key=WIDGET_REF,
        description="Example Widget",
        category=None,
        amount=None,
        flags=(),
    )
    row = ReviewRow(record=_record(day=None), items=(item,))

    # Act
    payload = serialize_row(row)

    # Assert
    assert payload["date"] is None
    assert payload["items"][0]["category"] is None
    assert payload["items"][0]["amount"] is None


def test_serialize_rows_holds_mode_and_rows() -> None:
    """The list result holds the split mode value and one object per row."""
    # Arrange
    row = ReviewRow(record=_record(day=None), items=())

    # Act
    payload = serialize_rows(SplitMode.PER_CATEGORY_TAG, [row, row])

    # Assert
    assert payload["split_mode"] == "per_category_tag"
    assert len(payload["rows"]) == 2
