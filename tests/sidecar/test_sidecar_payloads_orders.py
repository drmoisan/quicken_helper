"""Tests of ``quicken_helper.sidecar.payloads_orders``."""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any, cast

import pytest
from sidecar_harness import CONTRACT_ROOT, read_json

from quicken_helper.orders.match_repository import MatchRow
from quicken_helper.orders.matching.assign import ReviewItem
from quicken_helper.orders.matching.targets import TargetRef
from quicken_helper.orders.model import Order, OrderItem
from quicken_helper.sidecar.framing import INVALID_PARAMS, JsonObject, RpcError
from quicken_helper.sidecar.payloads_orders import (
    read_match_list_params,
    read_match_pair_params,
    read_match_run_params,
    read_match_unpair_params,
    read_orders_get_params,
    read_orders_list_params,
    serialize_candidate,
    serialize_match_row,
    serialize_order_detail,
    serialize_order_summary,
    serialize_review_row,
)
from tests.orders.strategies import matching_order, source_txn

EXP = Decimal("1E+2")
ZERO_EXP = Decimal("0E+2")
TARGET = TargetRef("example-retailer", "SYN-ORDER-0001", "charge", 0)
KEY = "ab" * 32


def match_row(amount: Decimal = Decimal("-40.00")) -> MatchRow:
    """Return a manual match of the synthetic charge target."""
    return MatchRow(
        target=TARGET,
        transaction_key=KEY,
        account="Card",
        transaction_date=date(2025, 3, 4),
        transaction_amount=amount,
        status="manual",
    )


def item_order(**fields: Decimal | None) -> Order:
    """Return a one-item order whose item has the given amount fields."""
    values: dict[str, Any] = {
        "description": "Synthetic widget",
        "quantity": Decimal("1"),
        "unit_price": None,
        "line_total": None,
        "item_tax": None,
    }
    values.update(fields)
    return dataclasses.replace(matching_order(), items=(OrderItem(**values),))


def detail(order: Order) -> JsonObject:
    """Return the detail of ``order`` with no matches or reviews."""
    return serialize_order_detail(order, "unmatched", matches=(), reviews=())


def first_row(payload: JsonObject, key: str) -> JsonObject:
    """Return the first row of the list ``payload[key]``."""
    return cast("list[JsonObject]", payload[key])[0]


# Each case: the exponent-form input and a getter of its serialized string.
AMOUNT_CASES: dict[str, tuple[Decimal, Callable[[], object]]] = {
    "summary.total": (
        EXP,
        lambda: serialize_order_summary(matching_order(total="1E+2"), "unmatched")[
            "total"
        ],
    ),
    **{
        f"detail.{name}": (
            ZERO_EXP,
            lambda name=name: detail(
                dataclasses.replace(matching_order(), **{name: ZERO_EXP})
            )[name],
        )
        for name in ("subtotal", "tax", "shipping", "fees", "discounts")
    },
    "item.quantity": (
        EXP,
        lambda: first_row(detail(item_order(quantity=EXP)), "items")["quantity"],
    ),
    "item.unit_price": (
        EXP,
        lambda: first_row(detail(item_order(unit_price=EXP, line_total=EXP)), "items")[
            "unit_price"
        ],
    ),
    "item.line_total": (
        EXP,
        lambda: first_row(detail(item_order(unit_price=EXP, line_total=EXP)), "items")[
            "line_total"
        ],
    ),
    "item.item_tax": (
        ZERO_EXP,
        lambda: first_row(detail(item_order(item_tax=ZERO_EXP)), "items")["item_tax"],
    ),
    "charge.amount": (
        EXP,
        lambda: first_row(detail(matching_order(charges=("1E+2",))), "charges")[
            "amount"
        ],
    ),
    "refund.amount": (
        EXP,
        lambda: first_row(detail(matching_order(refunds=(("1E+2", None),))), "refunds")[
            "amount"
        ],
    ),
    "match.transaction_amount": (
        -EXP,
        lambda: serialize_match_row(match_row(-EXP))["transaction_amount"],
    ),
    "review.expected_amount": (
        EXP,
        lambda: serialize_review_row(ReviewItem(TARGET, "no_candidate", ()), EXP)[
            "expected_amount"
        ],
    ),
    "candidate.amount": (
        -EXP,
        lambda: serialize_candidate(
            dataclasses.replace(source_txn("-1.00"), amount=-EXP)
        )["amount"],
    ),
}


@pytest.mark.parametrize("case", list(AMOUNT_CASES))
def test_decimal_serialization_has_no_exponent(case: str) -> None:
    """Every amount field serializes an exponent-form Decimal without an exponent."""
    # Arrange
    defs = cast("dict[str, Any]", read_json(CONTRACT_ROOT / "common.schema.json"))
    pattern = cast("str", defs["$defs"]["decimal"]["pattern"])
    raw, getter = AMOUNT_CASES[case]
    assert "E" in str(raw)

    # Act
    text = getter()

    # Assert
    assert isinstance(text, str)
    assert re.fullmatch(pattern, text), text
    assert "E" not in text


SUMMARY_KEYS = {
    "retailer",
    "order_id",
    "order_date",
    "total",
    "item_count",
    "match_status",
    "unverified_checks",
}
DETAIL_KEYS = SUMMARY_KEYS | {
    "subtotal",
    "tax",
    "shipping",
    "fees",
    "discounts",
    "charges_complete",
    "items",
    "charges",
    "refunds",
    "matches",
    "reviews",
}


def test_summary_and_detail_fields() -> None:
    """Summary and detail carry exactly the spec property names and values."""
    # Arrange
    order = matching_order(charges=("40.00",), refunds=(("5.00", None),))
    review = serialize_review_row(
        ReviewItem(TARGET, "ambiguous", (KEY,)), Decimal("40.00")
    )

    # Act
    summary = serialize_order_summary(order, "partial")
    full = serialize_order_detail(
        order, "partial", matches=(match_row(),), reviews=(review,)
    )

    # Assert
    assert set(summary) == SUMMARY_KEYS
    assert set(full) == DETAIL_KEYS
    assert summary == {
        "retailer": "example-retailer",
        "order_id": "SYN-ORDER-0001",
        "order_date": "2025-03-04",
        "total": None,
        "item_count": 1,
        "match_status": "partial",
        "unverified_checks": list(order.unverified_checks),
    }
    assert isinstance(summary["unverified_checks"], list)
    assert full["subtotal"] is None
    assert full["charges_complete"] is False
    assert full["items"] == [
        {
            "position": 0,
            "description": "Synthetic widget",
            "quantity": "1",
            "unit_price": None,
            "line_total": None,
            "item_tax": None,
            "returned": True,
        }
    ]
    assert full["charges"] == [{"position": 0, "amount": "40.00", "charge_date": None}]
    assert full["refunds"] == [
        {"position": 0, "item_position": 0, "amount": "5.00", "refund_date": None}
    ]
    assert full["matches"] == [
        {
            "retailer": "example-retailer",
            "order_id": "SYN-ORDER-0001",
            "target_kind": "charge",
            "target_position": 0,
            "transaction_key": KEY,
            "account": "Card",
            "transaction_date": "2025-03-04",
            "transaction_amount": "-40.00",
            "status": "manual",
        }
    ]
    assert full["reviews"] == [review]
    assert review["candidate_keys"] == [KEY]


TARGET_PARAMS: JsonObject = {
    "retailer": "example-retailer",
    "order_id": "SYN-ORDER-0001",
    "target_kind": "charge",
    "target_position": 0,
}
READER_CASES: list[tuple[str, Callable[[JsonObject], object], JsonObject, str]] = [
    ("orders.list", read_orders_list_params, {"bogus": 1}, "bogus"),
    (
        "orders.list status",
        read_orders_list_params,
        {"match_status": "other"},
        "match_status",
    ),
    (
        "orders.get",
        read_orders_get_params,
        {"retailer": "r", "order_id": "o", "bogus": 1},
        "bogus",
    ),
    ("orders.match.run", read_match_run_params, {"bogus": 1}, "bogus"),
    ("orders.match.list", read_match_list_params, {"bogus": 1}, "bogus"),
    (
        "orders.match.pair",
        read_match_pair_params,
        {**TARGET_PARAMS, "transaction_key": KEY, "bogus": 1},
        "bogus",
    ),
    (
        "orders.match.unpair",
        read_match_unpair_params,
        {**TARGET_PARAMS, "bogus": 1},
        "bogus",
    ),
    (
        "orders.match.unpair kind",
        read_match_unpair_params,
        {**TARGET_PARAMS, "target_kind": "other"},
        "target_kind",
    ),
]


@pytest.mark.parametrize(
    ("reader", "params", "param"),
    [case[1:] for case in READER_CASES],
    ids=[case[0] for case in READER_CASES],
)
def test_readers_reject_unknown_and_invalid_params(
    reader: Callable[[JsonObject], object], params: JsonObject, param: str
) -> None:
    """Each reader rejects an unknown key or an invalid value with -32602."""
    # Act
    with pytest.raises(RpcError) as raised:
        reader(params)

    # Assert
    assert raised.value.code == INVALID_PARAMS
    assert raised.value.data is not None
    assert raised.value.data["param"] == param


def test_readers_accept_valid_params() -> None:
    """Valid params read back as typed values."""
    # Act / Assert
    assert read_orders_list_params({}) is None
    assert read_orders_list_params({"match_status": "review"}) == "review"
    assert read_orders_get_params({"retailer": "r", "order_id": "o"}) == ("r", "o")
    pair = read_match_pair_params({**TARGET_PARAMS, "transaction_key": KEY})
    assert (pair.target, pair.transaction_key) == (TARGET, KEY)
    assert read_match_unpair_params(TARGET_PARAMS) == TARGET
