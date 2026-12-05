"""Tests of the construction invariants run by ``Order``."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
import strategies
from strategies import AMOUNT_OPERANDS, base_with_operand, d, make_order

from quicken_helper.orders.model import (
    Order,
    OrderCharge,
    OrderInvariantError,
    OrderItem,
    OrderRefund,
)

CHECKS = (
    "identity",
    "finite",
    "positivity",
    "item_line_total",
    "items_subtotal",
    "order_total",
    "charges_total",
    "refund_item",
)


def _item(**changes: Any) -> OrderItem:
    """Return a returned item 1 x 10.00 = 10.00 with tax 1.00 and changes applied."""
    values: dict[str, Any] = {
        "description": "Synthetic widget",
        "quantity": d("1"),
        "unit_price": d("10.00"),
        "line_total": d("10.00"),
        "item_tax": d("1.00"),
        "returned": True,
    }
    values.update(changes)
    return OrderItem(**values)


def _refund(position: int, amount: str) -> OrderRefund:
    """Return an undated refund of ``amount`` against item ``position``."""
    return OrderRefund(item_position=position, amount=d(amount), refund_date=None)


def _refund_order(
    items: tuple[OrderItem, ...], refunds: tuple[OrderRefund, ...]
) -> Order:
    """Return an order of the given items and refunds with every total omitted."""
    return make_order(
        items=items,
        refunds=refunds,
        charges=(),
        subtotal=None,
        tax=None,
        shipping=None,
        fees=None,
        discounts=None,
        total=None,
        charges_complete=False,
    )


def _single_item_order(item: OrderItem) -> Order:
    """Return a one-item order whose totals are omitted."""
    return _refund_order((item,), ())


def _base_item(index: int, **changes: Any) -> tuple[OrderItem, ...]:
    """Return the base items with item ``index`` changed."""
    items = list(strategies.base_items())
    items[index] = dataclasses.replace(items[index], **changes)
    return tuple(items)


# Each check maps to a builder of a passing order and a builder of a violating
# order; the multi-operand rows use values that a rule omitting any operand misjudges.
PASS_CASES: dict[str, Callable[[], Order]] = {
    "identity": make_order,
    "finite": make_order,
    "positivity": make_order,
    "item_line_total": lambda: _single_item_order(
        _item(quantity=d("1.5"), unit_price=d("4.00"), line_total=d("6.00"))
    ),
    "items_subtotal": lambda: make_order(subtotal=d("50.00")),
    "order_total": make_order,
    "charges_total": make_order,
    "refund_item": lambda: _refund_order((_item(),), (_refund(0, "11.00"),)),
}
VIOLATION_CASES: dict[str, Callable[[], Order]] = {
    "identity": lambda: make_order(retailer=" "),
    "finite": lambda: make_order(tax=Decimal("NaN")),
    "positivity": lambda: make_order(fees=d("-1.00")),
    "item_line_total": lambda: _single_item_order(
        _item(quantity=d("1.5"), unit_price=d("4.00"), line_total=d("4.00"))
    ),
    "items_subtotal": lambda: make_order(subtotal=d("30.00")),
    "order_total": lambda: make_order(total=d("70.00")),
    "charges_total": lambda: make_order(
        total=d("30.00"), subtotal=d("50.00"), discounts=d("30.00")
    ),
    "refund_item": lambda: _refund_order((_item(),), (_refund(0, "11.01"),)),
}


@pytest.mark.parametrize("check", CHECKS)
def test_check_passes(check: str) -> None:
    """A consistent order for each check constructs and does not list that check."""
    # Act
    order = PASS_CASES[check]()

    # Assert
    assert check not in order.unverified_checks


@pytest.mark.parametrize("check", CHECKS)
def test_check_violation_raises(check: str) -> None:
    """A violating order raises ``OrderInvariantError`` naming that check."""
    # Act
    with pytest.raises(OrderInvariantError) as raised:
        VIOLATION_CASES[check]()

    # Assert
    assert raised.value.check == check


def _refund_bound_order(**item_changes: Any) -> Order:
    """Return the refund-bound order (refund 11.00 of item 10.00 + 1.00) with changes."""
    return _refund_order((_item(**item_changes),), (_refund(0, "11.00"),))


# Each omitted operand of the five checks with an unverified condition; the other
# operands keep values under which reading the omitted value as zero would raise.
UNVERIFIED_CASES: list[tuple[str, Callable[[], Order]]] = [
    ("item_line_total", lambda: make_order(items=_base_item(0, unit_price=None))),
    ("item_line_total", lambda: make_order(items=_base_item(0, line_total=None))),
    ("items_subtotal", lambda: make_order(items=_base_item(1, line_total=None))),
    ("items_subtotal", lambda: make_order(subtotal=None)),
    ("order_total", lambda: make_order(subtotal=None)),
    ("order_total", lambda: make_order(tax=None)),
    ("order_total", lambda: make_order(shipping=None)),
    ("order_total", lambda: make_order(fees=None)),
    ("order_total", lambda: make_order(discounts=None)),
    ("order_total", lambda: make_order(total=None)),
    ("charges_total", lambda: make_order(charges_complete=False)),
    ("charges_total", lambda: make_order(total=None)),
    ("refund_item", lambda: _refund_bound_order(line_total=None)),
    ("refund_item", lambda: _refund_bound_order(item_tax=None)),
]


@pytest.mark.parametrize(("check", "build"), UNVERIFIED_CASES)
def test_check_unverified_when_omitted(check: str, build: Callable[[], Order]) -> None:
    """An omitted operand lists the check in ``unverified_checks`` instead of raising."""
    # Act
    order = build()

    # Assert
    assert check in order.unverified_checks


@pytest.mark.parametrize("value", ["  ", ""])
@pytest.mark.parametrize("field", ["retailer", "order_id", "description"])
def test_identity_violation_cases(field: str, value: str) -> None:
    """A blank retailer, order id, or item description raises ``identity``."""
    # Arrange
    overrides: dict[str, Any] = (
        {"items": _base_item(1, description=value)}
        if field == "description"
        else {field: value}
    )

    # Act
    with pytest.raises(OrderInvariantError) as raised:
        make_order(**overrides)

    # Assert
    assert raised.value.check == "identity"


@pytest.mark.parametrize("bad_value", [1.0, 1, "1", True])
@pytest.mark.parametrize("operand", AMOUNT_OPERANDS)
def test_non_decimal_amount_raises_type_error(operand: str, bad_value: Any) -> None:
    """A float, int, str, or bool amount of any kind raises TypeError."""
    # Act / Assert
    with pytest.raises(TypeError):
        Order(**base_with_operand(operand, bad_value))


@pytest.mark.parametrize("operand", AMOUNT_OPERANDS)
def test_positivity_negative_raises(operand: str) -> None:
    """A value of -0.01 in any amount raises ``positivity``."""
    # Act
    with pytest.raises(OrderInvariantError) as raised:
        Order(**base_with_operand(operand, d("-0.01")))

    # Assert
    assert raised.value.check == "positivity"


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"order_id": " ", "tax": Decimal("NaN")}, "identity"),
        ({"tax": Decimal("NaN"), "shipping": d("-0.01")}, "finite"),
        ({"shipping": d("-0.01"), "total": d("70.00")}, "positivity"),
        ({"items": _base_item(0, line_total=d("21.00"))}, "item_line_total"),
    ],
)
def test_first_violation_in_table_order_is_raised(
    overrides: dict[str, Any], expected: str
) -> None:
    """With two violations, the earlier check of the table is raised."""
    # Act
    with pytest.raises(OrderInvariantError) as raised:
        make_order(**overrides)

    # Assert
    assert raised.value.check == expected


@pytest.mark.parametrize("total", ["50.01", "49.99"])
def test_zero_tolerance_cent_difference_raises(total: str) -> None:
    """A one-cent difference in the total raises ``order_total``."""
    # Act
    with pytest.raises(OrderInvariantError) as raised:
        make_order(total=d(total))

    # Assert
    assert raised.value.check == "order_total"


def test_partially_paid_order_lists_charges_total() -> None:
    """An incomplete charge list constructs and lists only ``charges_total``."""
    # Act
    order = make_order(
        charges=(OrderCharge(amount=d("20.00"), charge_date=None),),
        charges_complete=False,
    )

    # Assert
    assert order.unverified_checks == ("charges_total",)


@pytest.mark.parametrize(("total", "raises"), [("0", False), ("10.00", True)])
def test_charges_total_empty_charges_sum_to_zero(total: str, raises: bool) -> None:
    """An empty, complete charge list sums to zero."""
    # Arrange
    fields: dict[str, Any] = {
        "items": (),
        "charges": (),
        "refunds": (),
        "subtotal": None,
        "total": d(total),
        "charges_complete": True,
    }

    # Act / Assert
    if raises:
        with pytest.raises(OrderInvariantError) as raised:
            make_order(**fields)
        assert raised.value.check == "charges_total"
    else:
        order = make_order(**fields)
        assert "charges_total" not in order.unverified_checks


@pytest.mark.parametrize(
    ("item_index", "refund_position"),
    [(0, -1), (0, 2), (1, 1)],
)
def test_refund_position_and_returned_always_enforced(
    item_index: int, refund_position: int
) -> None:
    """An out-of-range position or an unreturned item raises ``refund_item``."""
    # Arrange
    items = _base_item(item_index, item_tax=None)

    # Act
    with pytest.raises(OrderInvariantError) as raised:
        make_order(items=items, refunds=(_refund(refund_position, "1.00"),))

    # Assert
    assert raised.value.check == "refund_item"


@pytest.mark.parametrize("text", ["NaN", "sNaN", "Infinity", "-Infinity"])
def test_non_finite_amount_raises(text: str) -> None:
    """A non-finite item amount raises ``finite``."""
    # Act
    with pytest.raises(OrderInvariantError) as raised:
        make_order(items=_base_item(0, unit_price=Decimal(text)))

    # Assert
    assert raised.value.check == "finite"


@pytest.mark.parametrize("operand", AMOUNT_OPERANDS)
def test_non_finite_each_operand_raises(operand: str) -> None:
    """A NaN in any amount operand raises ``finite``."""
    # Act
    with pytest.raises(OrderInvariantError) as raised:
        Order(**base_with_operand(operand, Decimal("NaN")))

    # Assert
    assert raised.value.check == "finite"


@pytest.mark.parametrize("operand", ["quantity", "charge_amount", "refund_amount"])
def test_positivity_zero_raises(operand: str) -> None:
    """A zero quantity, charge amount, or refund amount raises ``positivity``."""
    # Act
    with pytest.raises(OrderInvariantError) as raised:
        Order(**base_with_operand(operand, d("0")))

    # Assert
    assert raised.value.check == "positivity"


ZERO_CASES: dict[str, dict[str, Decimal]] = {
    "unit_price": {"unit_price": d("0")},
    "line_total": {"unit_price": d("0")},
    "item_tax": {"item_tax": d("0")},
    "subtotal": {"unit_price": d("0")},
    "tax": {"tax": d("0")},
    "shipping": {"shipping": d("0")},
    "fees": {"fees": d("0")},
    "discounts": {"discounts": d("0")},
    "total": {
        "unit_price": d("0"),
        "item_tax": d("0"),
        "tax": d("0"),
        "shipping": d("0"),
        "fees": d("0"),
    },
}


@pytest.mark.parametrize("field", list(ZERO_CASES))
def test_non_negative_field_accepts_zero(field: str) -> None:
    """Each non-negative field accepts zero in a consistent order."""
    # Act
    order = strategies.build_consistent(**ZERO_CASES[field])

    # Assert
    item = order.items[0]
    values = {
        "unit_price": item.unit_price,
        "line_total": item.line_total,
        "item_tax": item.item_tax,
        "subtotal": order.subtotal,
        "tax": order.tax,
        "shipping": order.shipping,
        "fees": order.fees,
        "discounts": order.discounts,
        "total": order.total,
    }
    assert values[field] == 0
    assert order.unverified_checks == ()


def test_refund_sum_equal_to_item_bound_constructs() -> None:
    """A refund equal to line_total + item_tax constructs."""
    # Act
    order = _refund_bound_order()

    # Assert
    assert "refund_item" not in order.unverified_checks


def test_refund_sum_one_cent_above_item_bound_raises() -> None:
    """A refund one cent above line_total + item_tax raises ``refund_item``."""
    # Act
    with pytest.raises(OrderInvariantError) as raised:
        _refund_order((_item(),), (_refund(0, "11.01"),))

    # Assert
    assert raised.value.check == "refund_item"


def test_refund_item_sums_multiple_refunds_per_item() -> None:
    """Refunds of one item are summed against its bound; other items do not count."""
    # Arrange
    items = (_item(), _item())

    # Act
    within = _refund_order(items, (_refund(0, "6.00"), _refund(0, "5.00")))
    other_item = _refund_order(
        items, (_refund(0, "6.00"), _refund(0, "5.00"), _refund(1, "5.00"))
    )
    with pytest.raises(OrderInvariantError) as raised:
        _refund_order(items, (_refund(0, "6.00"), _refund(0, "5.01")))

    # Assert
    assert "refund_item" not in within.unverified_checks
    assert "refund_item" not in other_item.unverified_checks
    assert raised.value.check == "refund_item"


def test_order_dates_are_kept() -> None:
    """A refund date is kept as given."""
    # Act
    order = make_order()

    # Assert
    assert order.refunds[0].refund_date == date(2025, 3, 10)
