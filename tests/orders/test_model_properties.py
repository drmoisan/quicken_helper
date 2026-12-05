"""Hypothesis properties of the order invariants (zero tolerance, every operand)."""

from __future__ import annotations

import pytest
from hypothesis import given, settings, strategies as st
from strategies import (
    AMOUNT_OPERANDS,
    ITEM_OPERANDS,
    PERTURBATIONS,
    consistent_orders,
    perturb,
)

from quicken_helper.orders.model import Order, OrderInvariantError

PROPERTY_SETTINGS = settings(derandomize=True, database=None, deadline=None)


@PROPERTY_SETTINGS
@given(order=consistent_orders())
def test_consistent_order_constructs_verified(order: Order) -> None:
    """Every generated consistent order constructs with no unverified check."""
    # Assert
    assert order.unverified_checks == ()


@PROPERTY_SETTINGS
@given(data=st.data())
def test_single_cent_perturbation_raises(data: st.DataObject) -> None:
    """A one-cent change of any amount raises the check named in PERTURBATIONS."""
    # Arrange
    order = data.draw(consistent_orders())
    operand, _, expected = data.draw(st.sampled_from(PERTURBATIONS))
    # The position range depends on which row holds the operand.
    if operand in ITEM_OPERANDS:
        count = len(order.items)
    elif operand == "charge_amount":
        count = len(order.charges)
    elif operand == "refund_amount":
        count = len(order.refunds)
    else:
        count = 1
    position = data.draw(st.integers(min_value=0, max_value=count - 1))

    # Act
    with pytest.raises(OrderInvariantError) as raised:
        perturb(order, operand, position)

    # Assert
    assert raised.value.check == expected


def test_perturbation_table_covers_every_amount_operand() -> None:
    """The perturbation table names exactly the twelve amount operands."""
    # Assert
    assert sorted(row[0] for row in PERTURBATIONS) == sorted(AMOUNT_OPERANDS)
    assert len(PERTURBATIONS) == 12
