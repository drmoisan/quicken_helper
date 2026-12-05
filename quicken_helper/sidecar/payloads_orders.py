"""Param readers and payload serializers of the ``orders.*`` methods.

Both halves are pure and perform no I/O. Readers use ``ParamReader``, so an
unknown key, a missing key, or a wrong JSON type is -32602 with
``data = {"param", "reason"}``. Serializers produce the ``orders_`` shapes of
``common.schema.json``: amounts are ``format(value, "f")`` strings, so no
exponent text is produced, dates are ISO text or ``null``, and omitted amounts
are ``null``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from quicken_helper.orders.matching.service import OrderMatchStatus
from quicken_helper.orders.matching.targets import TargetKind, TargetRef
from quicken_helper.sidecar.framing import JsonObject
from quicken_helper.sidecar.payloads import ParamReader, invalid_param, read_no_params

if TYPE_CHECKING:
    from quicken_helper.orders.match_repository import MatchRow
    from quicken_helper.orders.matching.assign import ReviewItem
    from quicken_helper.orders.model import Order
    from quicken_helper.orders.transactions import SourceTransaction

__all__ = [
    "MATCH_STATUSES",
    "TARGET_KINDS",
    "PairParams",
    "read_match_list_params",
    "read_match_pair_params",
    "read_match_run_params",
    "read_match_unpair_params",
    "read_orders_get_params",
    "read_orders_list_params",
    "serialize_amount",
    "serialize_candidate",
    "serialize_match_row",
    "serialize_order_detail",
    "serialize_order_summary",
    "serialize_review_row",
]

MATCH_STATUSES: tuple[OrderMatchStatus, ...] = (
    "matched",
    "partial",
    "review",
    "unmatched",
    "excluded",
)
TARGET_KINDS: tuple[TargetKind, ...] = ("charge", "refund", "implied")
_TARGET_KEYS = ("retailer", "order_id", "target_kind", "target_position")


@dataclass(frozen=True)
class PairParams:
    """``orders.match.pair`` params: the target and the transaction key."""

    target: TargetRef
    transaction_key: str


def read_orders_list_params(params: JsonObject) -> OrderMatchStatus | None:
    """Read ``orders.list`` params: the optional ``match_status`` filter.

    Raises:
        RpcError: -32602 for an unknown key or a status outside the five.
    """
    reader = ParamReader(params, ("match_status",))
    if not reader.has("match_status"):
        return None
    status = reader.text("match_status")
    if status not in MATCH_STATUSES:
        raise invalid_param("match_status", "unknown match status")
    return status


def read_orders_get_params(params: JsonObject) -> tuple[str, str]:
    """Read ``orders.get`` params: ``(retailer, order_id)``.

    Raises:
        RpcError: -32602 for an unknown, missing, or non-string key.
    """
    reader = ParamReader(params, ("retailer", "order_id"))
    return reader.text("retailer"), reader.text("order_id")


def read_match_run_params(params: JsonObject) -> None:
    """Read ``orders.match.run`` params (none); -32602 for any key."""
    read_no_params(params)


def read_match_list_params(params: JsonObject) -> None:
    """Read ``orders.match.list`` params (none); -32602 for any key."""
    read_no_params(params)


def _read_target(reader: ParamReader) -> TargetRef:
    """Read the four target keys from ``reader``.

    Raises:
        RpcError: -32602 for a missing or mistyped key or an unknown kind.
    """
    kind = reader.text("target_kind")
    if kind not in TARGET_KINDS:
        raise invalid_param("target_kind", "unknown target kind")
    return TargetRef(
        reader.text("retailer"),
        reader.text("order_id"),
        kind,
        reader.integer("target_position"),
    )


def read_match_pair_params(params: JsonObject) -> PairParams:
    """Read ``orders.match.pair`` params: the target and ``transaction_key``.

    Raises:
        RpcError: -32602 for an unknown, missing, or invalid key.
    """
    reader = ParamReader(params, (*_TARGET_KEYS, "transaction_key"))
    return PairParams(_read_target(reader), reader.text("transaction_key"))


def read_match_unpair_params(params: JsonObject) -> TargetRef:
    """Read ``orders.match.unpair`` params: the target.

    Raises:
        RpcError: -32602 for an unknown, missing, or invalid key.
    """
    return _read_target(ParamReader(params, _TARGET_KEYS))


def serialize_amount(value: Decimal) -> str:
    """Return ``format(value, "f")``: positional text without an exponent."""
    return format(value, "f")


def _optional_amount(value: Decimal | None) -> str | None:
    """Return the positional text of an amount, or ``None``."""
    return None if value is None else serialize_amount(value)


def _optional_date(value: date | None) -> str | None:
    """Return the ISO text of a date, or ``None``."""
    return None if value is None else value.isoformat()


def _target_fields(target: TargetRef) -> JsonObject:
    """Return the four target fields of a row."""
    return {
        "retailer": target.retailer,
        "order_id": target.order_id,
        "target_kind": target.kind,
        "target_position": target.position,
    }


def serialize_order_summary(order: Order, status: OrderMatchStatus) -> JsonObject:
    """Return an ``orders_order_summary`` object.

    Args:
        order: The order.
        status: Its derived match status.

    Returns:
        JsonObject: The summary fields.
    """
    return {
        "retailer": order.retailer,
        "order_id": order.order_id,
        "order_date": order.order_date.isoformat(),
        "total": _optional_amount(order.total),
        "item_count": len(order.items),
        "match_status": status,
        "unverified_checks": list(order.unverified_checks),
    }


def serialize_order_detail(
    order: Order,
    status: OrderMatchStatus,
    *,
    matches: Sequence[MatchRow],
    reviews: Sequence[JsonObject],
) -> JsonObject:
    """Return an ``orders_order_detail`` object.

    Args:
        order: The order.
        status: Its derived match status.
        matches: The order's matches.
        reviews: The order's serialized review rows.

    Returns:
        JsonObject: The summary fields plus the amounts, child rows, matches,
        and reviews.
    """
    detail = serialize_order_summary(order, status)
    detail.update(
        {
            "subtotal": _optional_amount(order.subtotal),
            "tax": _optional_amount(order.tax),
            "shipping": _optional_amount(order.shipping),
            "fees": _optional_amount(order.fees),
            "discounts": _optional_amount(order.discounts),
            "charges_complete": order.charges_complete,
            # Child rows carry their tuple index as ``position``.
            "items": [
                {
                    "position": position,
                    "description": item.description,
                    "quantity": serialize_amount(item.quantity),
                    "unit_price": _optional_amount(item.unit_price),
                    "line_total": _optional_amount(item.line_total),
                    "item_tax": _optional_amount(item.item_tax),
                    "returned": item.returned,
                }
                for position, item in enumerate(order.items)
            ],
            "charges": [
                {
                    "position": position,
                    "amount": serialize_amount(charge.amount),
                    "charge_date": _optional_date(charge.charge_date),
                }
                for position, charge in enumerate(order.charges)
            ],
            "refunds": [
                {
                    "position": position,
                    "item_position": refund.item_position,
                    "amount": serialize_amount(refund.amount),
                    "refund_date": _optional_date(refund.refund_date),
                }
                for position, refund in enumerate(order.refunds)
            ],
            "matches": [serialize_match_row(row) for row in matches],
            "reviews": list(reviews),
        }
    )
    return detail


def serialize_match_row(row: MatchRow) -> JsonObject:
    """Return an ``orders_match_row`` object."""
    return {
        **_target_fields(row.target),
        "transaction_key": row.transaction_key,
        "account": row.account,
        "transaction_date": _optional_date(row.transaction_date),
        "transaction_amount": serialize_amount(row.transaction_amount),
        "status": row.status,
    }


def serialize_review_row(review: ReviewItem, expected_amount: Decimal) -> JsonObject:
    """Return an ``orders_review_row`` object.

    Args:
        review: The review.
        expected_amount: The target's expected (unsigned) amount.

    Returns:
        JsonObject: The review row.
    """
    return {
        **_target_fields(review.target),
        "expected_amount": serialize_amount(expected_amount),
        "reason": review.reason,
        "candidate_keys": list(review.candidate_keys),
    }


def serialize_candidate(txn: SourceTransaction) -> JsonObject:
    """Return an ``orders_candidate_transaction`` object."""
    return {
        "transaction_key": txn.key,
        "account": txn.account,
        "date": _optional_date(txn.date),
        "amount": serialize_amount(txn.amount),
        "payee": txn.payee,
    }
