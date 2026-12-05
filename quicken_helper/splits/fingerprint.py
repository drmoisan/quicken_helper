"""The input fingerprint of a split build (SB22).

``compute_input_fingerprint`` hashes a canonical JSON document of every input
that can change the output of ``build_splits``, plus the memo limit, so an
unchanged fingerprint lets the repository skip a rebuild and keep the review
state. Item, category, tag, and fee-line entries are sorted, so the
fingerprint does not depend on input order. The module performs no I/O.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from decimal import Decimal

from quicken_helper.splits.memo import SPLIT_MEMO_MAX_LENGTH
from quicken_helper.splits.model import BuildInput, SplitOrder

__all__ = ["FINGERPRINT_VERSION", "compute_input_fingerprint"]

FINGERPRINT_VERSION = 1
"""The version of the canonical document; a change invalidates every fingerprint."""

# Read-only container types keep the alias covariant, so ``list[str]`` and
# ``dict[str, str]`` values are accepted where a JSON value is expected.
type JsonValue = (
    str | int | bool | None | Sequence[JsonValue] | Mapping[str, JsonValue]
)


def _money(value: Decimal | None) -> str | None:
    """Return a canonical text of a money value, independent of its exponent.

    Args:
        value: The amount, or ``None`` when omitted.

    Returns:
        The normalized fixed-point text (``Decimal("1.50")`` and
        ``Decimal("1.5")`` both yield ``"1.5"``), or ``None``.
    """
    return None if value is None else format(value.normalize(), "f")


def _order_document(order: SplitOrder) -> Mapping[str, JsonValue]:
    """Return the canonical document of an order.

    Args:
        order: The order.

    Returns:
        A JSON-compatible mapping with sorted items, fee lines, and charges in
        their position order (a charge position is an input).
    """
    # Items in sequence order, each with every field the builder reads.
    items: Sequence[JsonValue] = [
        {
            "item_key": entry.item_key,
            "sequence": entry.sequence,
            "description": entry.description,
            "line_total": _money(entry.line_total),
            "item_tax": _money(entry.item_tax),
            "taxable": entry.taxable,
        }
        for entry in order.sorted_items()
    ]
    # Fee lines sorted, because their order does not change the allocation.
    fee_lines: Sequence[JsonValue] = sorted(
        (
            {
                "kind": line.kind.value,
                "amount": _money(line.amount),
                "item_key": line.item_key,
            }
            for line in order.fee_lines
        ),
        key=lambda line: json.dumps(line, sort_keys=True),
    )
    # Charges keep their order, because the match target names a position.
    charges: Sequence[JsonValue] = [
        {
            "amount": _money(entry.amount),
            "item_keys": None if entry.item_keys is None else sorted(entry.item_keys),
        }
        for entry in order.charges
    ]
    return {
        "retailer": order.retailer,
        "order_id": order.order_id,
        "subtotal": _money(order.subtotal),
        "tax": _money(order.tax),
        "shipping": _money(order.shipping),
        "total": _money(order.total),
        "items": items,
        "fee_lines": fee_lines,
        "charges": charges,
    }


def compute_input_fingerprint(build_input: BuildInput) -> str:
    """Return the SHA-256 hex digest of the canonical build input (SB22).

    The document holds the transaction key, signed amount, date, and payee;
    the order; the category, tag, and flags of each item; the tag overrides;
    the split mode; the charge or refund target; ``SPLIT_MEMO_MAX_LENGTH``; and
    ``FINGERPRINT_VERSION``.

    Args:
        build_input: The build input.

    Returns:
        The 64-character lowercase hexadecimal digest.
    """
    transaction = build_input.transaction
    # One entry per categorized item, keyed by item key so the order is fixed.
    categories: Mapping[str, JsonValue] = {
        key: {
            "category": result.category,
            "tag": result.tag,
            "flags": sorted(flag.value for flag in result.flags),
        }
        for key, result in build_input.categories.items()
    }
    refund_keys = build_input.refund_item_keys
    document: Mapping[str, JsonValue] = {
        "version": FINGERPRINT_VERSION,
        "memo_max_length": SPLIT_MEMO_MAX_LENGTH,
        "transaction": {
            "key": transaction.key,
            "amount": _money(transaction.amount),
            "date": None if transaction.date is None else transaction.date.isoformat(),
            "payee": transaction.payee,
        },
        "order": _order_document(build_input.order),
        "categories": categories,
        "tag_overrides": dict(build_input.tag_overrides),
        "mode": build_input.mode.value,
        "charge_position": build_input.charge_position,
        "refund_item_keys": None if refund_keys is None else sorted(refund_keys),
    }
    text = json.dumps(
        document, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
