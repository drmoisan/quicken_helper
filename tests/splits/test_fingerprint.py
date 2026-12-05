"""Tests for ``quicken_helper.splits.fingerprint.compute_input_fingerprint`` (SB22)."""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import pytest

from quicken_helper.splits.fingerprint import compute_input_fingerprint
from quicken_helper.splits.flags import FlagReason, SplitMode
from quicken_helper.splits.model import BuildInput, FeeKind, SplitTransaction
from tests.splits.split_factories import (
    build_input,
    categories,
    charge,
    fee,
    item,
    order,
)

_CATEGORIES = categories({"item-1": "Groceries", "item-2": "Household"})


def _input(**changes: object) -> BuildInput:
    """Return the base synthetic input, optionally with replaced fields."""
    split_order = order(
        [item(1, "10.00"), item(2, "30.00")],
        total="40.10",
        fee_lines=[fee(FeeKind.FEE, "0.05"), fee(FeeKind.DEPOSIT, "0.05", "item-1")],
        charges=[charge("40.10")],
    )
    base = build_input("-40.10", split_order, _CATEGORIES)
    return replace(base, **changes) if changes else base


def test_fingerprint_is_sha256_hex() -> None:
    """The fingerprint is a 64-character lowercase hex digest."""
    fingerprint = compute_input_fingerprint(_input())

    assert len(fingerprint) == 64
    assert fingerprint == fingerprint.lower()
    int(fingerprint, 16)


def test_equal_inputs_have_equal_fingerprints() -> None:
    """Equal inputs, including permuted items and fee lines, hash equally."""
    base = _input()
    permuted_order = replace(
        base.order,
        items=tuple(reversed(base.order.items)),
        fee_lines=tuple(reversed(base.order.fee_lines)),
    )

    assert compute_input_fingerprint(base) == compute_input_fingerprint(_input())
    assert compute_input_fingerprint(base) == compute_input_fingerprint(
        replace(base, order=permuted_order)
    )


def test_fingerprint_ignores_decimal_exponent() -> None:
    """``-40.1`` and ``-40.10`` are the same amount and hash equally."""
    transaction = SplitTransaction(
        key="txn-0001",
        amount=Decimal("-40.1"),
        date=_input().transaction.date,
        payee="Example Store",
    )

    assert compute_input_fingerprint(
        _input(transaction=transaction)
    ) == compute_input_fingerprint(_input())


@pytest.mark.parametrize(
    "changes",
    [
        {"mode": SplitMode.PER_ITEM},
        {"tag_overrides": {"item-1": "Trip"}},
        {"categories": categories({"item-1": "Toys", "item-2": "Household"})},
        {
            "categories": categories(
                {"item-1": "Groceries", "item-2": "Household"},
                flags={"item-1": frozenset({FlagReason.ITEM_REVIEW})},
            )
        },
        {"charge_position": 0},
        {"refund_item_keys": ("item-1",)},
    ],
)
def test_changed_input_changes_fingerprint(changes: dict[str, object]) -> None:
    """A change of mode, tag, category, flags, or target changes the fingerprint."""
    assert compute_input_fingerprint(_input(**changes)) != compute_input_fingerprint(
        _input()
    )


def test_changed_amount_or_payee_changes_fingerprint() -> None:
    """A changed transaction amount or payee changes the fingerprint."""
    base = _input()
    other_amount = replace(base.transaction, amount=Decimal("-40.11"))
    other_payee = replace(base.transaction, payee="Example Market", date=None)

    assert compute_input_fingerprint(
        replace(base, transaction=other_amount)
    ) != compute_input_fingerprint(base)
    assert compute_input_fingerprint(
        replace(base, transaction=other_payee)
    ) != compute_input_fingerprint(base)


def test_memo_limit_is_part_of_fingerprint(monkeypatch: pytest.MonkeyPatch) -> None:
    """A change of ``SPLIT_MEMO_MAX_LENGTH`` changes the fingerprint."""
    import quicken_helper.splits.fingerprint as fingerprint_module

    before = compute_input_fingerprint(_input())
    monkeypatch.setitem(vars(fingerprint_module), "SPLIT_MEMO_MAX_LENGTH", 65)

    assert compute_input_fingerprint(_input()) != before
