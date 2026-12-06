"""Hypothesis properties of ``quicken_helper.splits.builder.build_splits``.

Every generated order is synthetic and reconciles by construction: the order
total is the sum of the item line totals, the tax, the shipping, and the fee
lines, and the transaction amount is the negated total.
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

from hypothesis import given, settings, strategies as st

from quicken_helper.splits.allocation import from_cents
from quicken_helper.splits.builder import build_splits
from quicken_helper.splits.flags import NO_SPLIT_REASONS, FlagReason, SplitMode
from quicken_helper.splits.model import BuildInput, FeeKind, SplitFeeLine
from tests.splits.split_factories import build_input, categories, item, order

PROPERTY_SETTINGS = settings(derandomize=True, database=None, deadline=None)

_CATEGORY_NAMES = ["Groceries", "Household", "Toys"]
_TAGS = ["", "Trip"]
_POSITIVE_KINDS = [FeeKind.FEE, FeeKind.TIP, FeeKind.UNKNOWN, FeeKind.DEPOSIT]


@st.composite
def reconciling_inputs(draw: st.DrawFn) -> BuildInput:
    """Draw a synthetic purchase that reconciles exactly."""
    count = draw(st.integers(min_value=1, max_value=6))
    lines = draw(st.lists(st.integers(0, 5000), min_size=count, max_size=count))
    taxes = draw(
        st.lists(
            st.one_of(st.none(), st.integers(0, 300)), min_size=count, max_size=count
        )
    )
    # One synthetic item per drawn line, with an optional listed tax.
    items = [
        item(
            index,
            str(from_cents(line)),
            tax=None if tax is None else str(from_cents(tax)),
        )
        for index, (line, tax) in enumerate(zip(lines, taxes, strict=True))
    ]
    listed = sum(tax or 0 for tax in taxes)
    tax_total = listed + draw(st.integers(0, 500))
    shipping = draw(st.integers(0, 1000))
    fee_amounts = draw(
        st.lists(
            st.tuples(st.sampled_from(_POSITIVE_KINDS), st.integers(0, 400)), max_size=3
        )
    )
    discount = draw(st.integers(0, sum(lines) // 10))
    # Positive fee lines of every kind plus one bounded discount line.
    fee_lines = [
        SplitFeeLine(kind=kind, amount=from_cents(amount))
        for kind, amount in fee_amounts
    ]
    fee_lines.append(SplitFeeLine(kind=FeeKind.DISCOUNT, amount=from_cents(-discount)))
    total = sum(lines) + tax_total + shipping + sum(amount for _, amount in fee_amounts)
    total -= discount
    split_order = order(
        items,
        tax=str(from_cents(tax_total)),
        shipping=str(from_cents(shipping)),
        total=str(from_cents(total)),
        fee_lines=fee_lines,
    )
    names = draw(
        st.lists(st.sampled_from(_CATEGORY_NAMES), min_size=count, max_size=count)
    )
    tags = draw(st.lists(st.sampled_from(_TAGS), min_size=count, max_size=count))
    keys = [entry.item_key for entry in items]
    item_categories = categories(
        dict(zip(keys, names, strict=True)), tags=dict(zip(keys, tags, strict=True))
    )
    mode = draw(st.sampled_from(list(SplitMode)))
    return build_input(str(from_cents(-total)), split_order, item_categories, mode=mode)


@PROPERTY_SETTINGS
@given(build=reconciling_inputs())
def test_reconciling_splits_sum_to_signed_amount(build: BuildInput) -> None:
    """For every reconciling purchase, the splits sum to the signed amount."""
    result = build_splits(build)

    if result.has_splits:
        assert sum(split.amount for split in result.splits) == build.transaction.amount
        assert all(split.amount != 0 for split in result.splits)
    else:
        assert build.transaction.amount == Decimal("0.00")
        assert NO_SPLIT_REASONS.intersection(result.flags) == {FlagReason.ZERO_AMOUNT}


@PROPERTY_SETTINGS
@given(build=reconciling_inputs())
def test_build_is_deterministic(build: BuildInput) -> None:
    """Building the same input twice yields the same result."""
    assert build_splits(build) == build_splits(build)


@PROPERTY_SETTINGS
@given(build=reconciling_inputs(), data=st.data())
def test_build_invariant_under_item_permutation(
    build: BuildInput, data: st.DataObject
) -> None:
    """Permuting the item input order does not change the result."""
    permuted_items = data.draw(st.permutations(build.order.items))
    permuted = replace(build, order=replace(build.order, items=tuple(permuted_items)))

    assert build_splits(permuted) == build_splits(build)
