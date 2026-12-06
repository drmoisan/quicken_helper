"""Param readers and payload serializers of the ``review.*`` methods (SB27).

Both halves are pure and perform no I/O. Readers use ``ParamReader``, so an
unknown key, a missing key, or a wrong JSON type is -32602 with
``data = {"param", "reason"}``. Serializers produce the shapes of
``contracts/sidecar-protocol/v1/review.schema.json``:

- every amount is quantized to two places and written with
  ``format(value, "f")``, so it matches ``common.schema.json#/$defs/decimal``
  and no binary floating-point value is produced;
- ``date`` is an ISO date string or ``null`` for an undated transaction;
- an item without a category or without an allocation has ``null`` there.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from quicken_helper.sidecar.payloads import ParamReader, invalid_param, read_no_params
from quicken_helper.splits.flags import SplitMode

if TYPE_CHECKING:
    from collections.abc import Sequence

    from quicken_helper.sidecar.framing import JsonObject
    from quicken_helper.splits.review_records import (
        ReviewItemView,
        ReviewRow,
        StoredSplit,
    )

__all__ = [
    "read_approve_params",
    "read_build_params",
    "read_no_review_params",
    "read_set_category_params",
    "read_set_tag_params",
    "read_split_mode_params",
    "serialize_amount",
    "serialize_row",
    "serialize_rows",
]

_CENT = Decimal("0.01")


def read_build_params(params: JsonObject) -> tuple[str, ...] | None:
    """Read ``review.splits.build`` params: the optional ``transaction_keys`` list.

    Args:
        params: The request params.

    Returns:
        The listed transaction keys, or ``None`` when the key is omitted
        (every matched transaction is built).

    Raises:
        RpcError: -32602 for an unknown key or a value that is not a list of
            strings.
    """
    reader = ParamReader(params, ("transaction_keys",))
    if not reader.has("transaction_keys"):
        return None
    return reader.text_list("transaction_keys")


def read_no_review_params(params: JsonObject) -> None:
    """Read the params of a method that takes none; -32602 for any key.

    Args:
        params: The request params.

    Returns:
        None.
    """
    read_no_params(params)


def read_approve_params(params: JsonObject) -> str:
    """Read ``review.rows.approve`` params: ``transaction_key``.

    Args:
        params: The request params.

    Returns:
        The transaction key.

    Raises:
        RpcError: -32602 for an unknown, missing, or non-string key.
    """
    return ParamReader(params, ("transaction_key",)).text("transaction_key")


def read_set_category_params(params: JsonObject) -> tuple[str, str, str]:
    """Read ``review.items.set_category`` params.

    Args:
        params: The request params.

    Returns:
        ``(transaction_key, item_key, category)``.

    Raises:
        RpcError: -32602 for an unknown, missing, or non-string key.
    """
    reader = ParamReader(params, ("transaction_key", "item_key", "category"))
    return (
        reader.text("transaction_key"),
        reader.text("item_key"),
        reader.text("category"),
    )


def read_set_tag_params(params: JsonObject) -> tuple[str, int, str]:
    """Read ``review.splits.set_tag`` params.

    The tag characters are validated by the review service (SB20), which
    raises a validation error that the handler maps to -32602.

    Args:
        params: The request params.

    Returns:
        ``(transaction_key, position, tag)``.

    Raises:
        RpcError: -32602 for an unknown or missing key, a non-string key or
            tag, or a position that is not a non-negative integer.
    """
    reader = ParamReader(params, ("transaction_key", "position", "tag"))
    return (
        reader.text("transaction_key"),
        reader.integer("position"),
        reader.text("tag"),
    )


def read_split_mode_params(params: JsonObject) -> SplitMode:
    """Read ``review.settings.set_split_mode`` params: ``split_mode``.

    Args:
        params: The request params.

    Returns:
        The split mode.

    Raises:
        RpcError: -32602 for an unknown, missing, or non-string key, or a value
            that is not a split mode.
    """
    value = ParamReader(params, ("split_mode",)).text("split_mode")
    # Only the two values of the settings literal are split modes.
    if value not in {mode.value for mode in SplitMode}:
        raise invalid_param("split_mode", "unknown split mode")
    return SplitMode(value)


def serialize_amount(value: Decimal) -> str:
    """Return the two-place positional text of an amount.

    Args:
        value: The exact amount.

    Returns:
        The amount quantized to two places, formatted without an exponent.
    """
    return format(value.quantize(_CENT), "f")


def _serialize_split(split: StoredSplit) -> JsonObject:
    """Return one ``review_split`` object.

    Args:
        split: The stored split.

    Returns:
        The position, category, tag, memo, amount, and item keys.
    """
    return {
        "position": split.position,
        "category": split.category,
        "tag": split.tag,
        "memo": split.memo,
        "amount": serialize_amount(split.amount),
        "item_keys": list(split.item_keys),
    }


def _serialize_item(item: ReviewItemView) -> JsonObject:
    """Return one ``review_item`` object.

    Args:
        item: The item of a review row.

    Returns:
        The item key, description, category or ``null``, amount or ``null``,
        and flag codes.
    """
    return {
        "item_key": item.item_key,
        "description": item.description,
        "category": item.category,
        "amount": None if item.amount is None else serialize_amount(item.amount),
        "flags": list(item.flags),
    }


def serialize_row(row: ReviewRow) -> JsonObject:
    """Return one ``review_row`` object.

    Args:
        row: The stored build with its items.

    Returns:
        The transaction key, date or ``null``, payee, amount, review state,
        flag reasons, splits, and items.
    """
    record = row.record
    day = record.transaction_date
    return {
        "transaction_key": record.transaction_key,
        "date": None if day is None else day.isoformat(),
        "payee": record.payee,
        "amount": serialize_amount(record.transaction_amount),
        "review_state": record.review_state,
        "flag_reasons": list(record.flag_reasons),
        # One object per stored split, in position order.
        "splits": [_serialize_split(split) for split in record.splits],
        # One object per item in scope, in order-line sequence.
        "items": [_serialize_item(item) for item in row.items],
    }


def serialize_rows(mode: SplitMode, rows: Sequence[ReviewRow]) -> JsonObject:
    """Return the ``review.rows.list`` result.

    Args:
        mode: The current split mode setting.
        rows: The review rows in the SB24 order.

    Returns:
        ``{"split_mode", "rows"}``.
    """
    return {
        "split_mode": mode.value,
        # One object per row, in the order the service returned.
        "rows": [serialize_row(row) for row in rows],
    }
