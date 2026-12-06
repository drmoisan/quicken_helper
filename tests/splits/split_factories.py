"""Synthetic factories for split builder tests.

Every value is synthetic: retailer ``example``, order ``order-0001``, item keys
``item-<n>``, transaction key ``txn-0001``, payee ``Example Store``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal

from quicken_helper.splits.flags import FlagReason, SplitMode
from quicken_helper.splits.model import (
    BuildInput,
    FeeKind,
    ItemCategory,
    SplitCharge,
    SplitFeeLine,
    SplitOrder,
    SplitOrderItem,
    SplitTransaction,
)


def item(
    sequence: int,
    line_total: str | None,
    *,
    tax: str | None = None,
    taxable: bool | None = None,
    description: str | None = None,
) -> SplitOrderItem:
    """Return a synthetic item keyed ``item-<sequence>``."""
    return SplitOrderItem(
        item_key=f"item-{sequence}",
        sequence=sequence,
        description=description or f"Example Item {sequence}",
        line_total=None if line_total is None else Decimal(line_total),
        item_tax=None if tax is None else Decimal(tax),
        taxable=taxable,
    )


def fee(kind: FeeKind, amount: str, item_key: str | None = None) -> SplitFeeLine:
    """Return a synthetic fee line."""
    return SplitFeeLine(kind=kind, amount=Decimal(amount), item_key=item_key)


def charge(amount: str, item_keys: Sequence[str] | None = None) -> SplitCharge:
    """Return a synthetic charge."""
    return SplitCharge(
        amount=Decimal(amount),
        item_keys=None if item_keys is None else tuple(item_keys),
    )


def _decimal(value: str | None) -> Decimal | None:
    """Return a ``Decimal`` for a string, or ``None``."""
    return None if value is None else Decimal(value)


def order(
    items: Sequence[SplitOrderItem],
    *,
    subtotal: str | None = None,
    tax: str | None = None,
    shipping: str | None = None,
    total: str | None = None,
    fee_lines: Sequence[SplitFeeLine] = (),
    charges: Sequence[SplitCharge] = (),
) -> SplitOrder:
    """Return a synthetic order of retailer ``example``."""
    return SplitOrder(
        retailer="example",
        order_id="order-0001",
        items=tuple(items),
        subtotal=_decimal(subtotal),
        tax=_decimal(tax),
        shipping=_decimal(shipping),
        total=_decimal(total),
        fee_lines=tuple(fee_lines),
        charges=tuple(charges),
    )


def transaction(amount: str, *, key: str = "txn-0001") -> SplitTransaction:
    """Return a synthetic transaction of payee ``Example Store``."""
    return SplitTransaction(
        key=key, amount=Decimal(amount), date=date(2026, 1, 15), payee="Example Store"
    )


def categories(
    mapping: Mapping[str, str],
    *,
    tags: Mapping[str, str] | None = None,
    flags: Mapping[str, frozenset[FlagReason]] | None = None,
) -> dict[str, ItemCategory]:
    """Return item categories keyed by item key, with optional tags and flags."""
    tag_map = tags or {}
    flag_map = flags or {}
    # Build one categorization per listed item key.
    return {
        key: ItemCategory(
            category=category,
            tag=tag_map.get(key),
            flags=flag_map.get(key, frozenset()),
        )
        for key, category in mapping.items()
    }


def build_input(
    amount: str,
    split_order: SplitOrder,
    item_categories: Mapping[str, ItemCategory],
    *,
    mode: SplitMode = SplitMode.PER_CATEGORY_TAG,
    tag_overrides: Mapping[str, str] | None = None,
    charge_position: int | None = None,
    refund_item_keys: Sequence[str] | None = None,
) -> BuildInput:
    """Return a synthetic build input for transaction ``txn-0001``."""
    return BuildInput(
        transaction=transaction(amount),
        order=split_order,
        categories=item_categories,
        mode=mode,
        tag_overrides=dict(tag_overrides or {}),
        charge_position=charge_position,
        refund_item_keys=None if refund_item_keys is None else tuple(refund_item_keys),
    )
