"""Unit tests of the bucket arithmetic in ``quicken_helper.grocery.buckets``."""

from __future__ import annotations

import decimal
from decimal import Decimal

import pytest

from quicken_helper.grocery.buckets import (
    SequenceItem,
    baseline_line,
    check_transaction,
    deposit_line,
    discretionary_line,
    estimated_line,
    inherit_deposit_classes,
    necessary_line,
)
from quicken_helper.grocery.model import ClassSource, GroceryClass, LineBuckets


def _d(text: str) -> Decimal:
    """Return ``text`` as a ``Decimal``."""
    return Decimal(text)


def _item(
    classification: GroceryClass, source: ClassSource = ClassSource.LIST
) -> SequenceItem:
    """Return a non-deposit sequence item."""
    return SequenceItem(
        is_deposit=False, classification=classification, class_source=source
    )


_DEPOSIT = SequenceItem(is_deposit=True)
_CANDY = _item(GroceryClass.DISCRETIONARY)
_EGGS = _item(GroceryClass.NECESSARY, ClassSource.JUDGMENT)


def _research_example_lines() -> list[LineBuckets]:
    """Return the five lines of the research section 3.5 example."""
    milk = necessary_line(
        _d("8.58"),
        quantity=_d("2"),
        pack_size=_d("1"),
        baseline_unit_price=_d("3.987"),
    )
    nuggets = necessary_line(
        _d("7.99"),
        quantity=_d("1"),
        pack_size=_d("1.5"),
        baseline_unit_price=_d("4.10"),
    )
    candy = discretionary_line(_d("3.49"))
    deposit = deposit_line(_d("0.60"), GroceryClass.DISCRETIONARY)
    bananas = necessary_line(
        _d("1.16"),
        quantity=_d("1"),
        pack_size=_d("2.1"),
        baseline_unit_price=_d("0.62"),
    )
    return [milk, nuggets, candy, deposit, bananas]


def test_research_example_buckets() -> None:
    """The research example gives 15.28, 2.45, and 4.09 on subtotal 21.82."""
    # Arrange
    lines = _research_example_lines()

    # Act
    totals = check_transaction(lines)

    # Assert
    assert lines[0] == LineBuckets(
        actual=_d("8.58"),
        necessary=_d("7.97"),
        premium=_d("0.61"),
        discretionary=_d("0"),
    )
    assert lines[1].necessary == _d("6.15")
    assert lines[1].premium == _d("1.84")
    assert lines[4].necessary == _d("1.16")
    assert lines[4].premium == _d("0")
    assert totals.necessary == _d("15.28")
    assert totals.premium == _d("2.45")
    assert totals.discretionary == _d("4.09")
    assert totals.subtotal == _d("21.82")
    assert totals.status == "ok"


@pytest.mark.parametrize(
    ("unit_price", "expected"), [("4.25", "2.12"), ("4.35", "2.18")]
)
def test_baseline_line_rounds_half_even_once(unit_price: str, expected: str) -> None:
    """A half cent rounds to the even cent: 2.125 down and 2.175 up."""
    # Act
    result = baseline_line(_d("1"), _d("0.5"), _d(unit_price))

    # Assert
    assert result == _d(expected)
    assert result.as_tuple().exponent == -2


def test_premium_is_actual_minus_necessary() -> None:
    """The one-cent hazard case keeps the exact sum of the line."""
    # Act
    line = necessary_line(
        _d("12.87"),
        quantity=_d("3"),
        pack_size=_d("1"),
        baseline_unit_price=_d("3.987"),
    )

    # Assert
    assert line.necessary == _d("11.96")
    assert line.premium == _d("0.91")
    assert line.necessary + line.premium == line.actual


def test_buckets_ignore_ambient_decimal_context() -> None:
    """A line computed under a 6-digit ambient context has the same buckets."""
    # Arrange
    arguments = {
        "quantity": _d("3"),
        "pack_size": _d("1.234567"),
        "baseline_unit_price": _d("3333.33"),
    }
    expected = necessary_line(_d("12345.67"), **arguments)
    lines = [expected, discretionary_line(_d("98765.43"))]
    expected_totals = check_transaction(lines)

    # Act
    with decimal.localcontext() as context:
        context.prec = 6
        narrow = necessary_line(_d("12345.67"), **arguments)
        narrow_totals = check_transaction(lines)

    # Assert
    assert expected.necessary == _d("12345.66")
    assert expected.premium == _d("0.01")
    assert narrow == expected
    assert narrow_totals == expected_totals
    assert narrow_totals.subtotal == _d("111111.10")


def test_estimated_and_discretionary_lines() -> None:
    """An estimated line is all necessary; a discretionary line all discretionary."""
    # Act
    estimated = estimated_line(_d("4.20"))
    discretionary = discretionary_line(_d("4.20"))

    # Assert
    assert (estimated.necessary, estimated.premium, estimated.discretionary) == (
        _d("4.20"),
        _d("0"),
        _d("0"),
    )
    assert (
        discretionary.necessary,
        discretionary.premium,
        discretionary.discretionary,
    ) == (_d("0"), _d("0"), _d("4.20"))


def test_transaction_check_reports_ok_and_mismatch() -> None:
    """Consistent lines are ``ok``; one bucket off by a cent is ``mismatch``."""
    # Arrange
    lines = _research_example_lines()
    broken = LineBuckets(
        actual=_d("3.49"),
        necessary=_d("0"),
        premium=_d("0"),
        discretionary=_d("3.48"),
    )

    # Act
    consistent = check_transaction(lines)
    forced = check_transaction([*lines[:2], broken, *lines[3:]])

    # Assert
    assert consistent.status == "ok"
    assert forced.status == "mismatch"
    assert forced.subtotal == _d("21.82")
    assert forced.discretionary == _d("4.08")


def test_subtotal_is_sum_of_line_totals() -> None:
    """The subtotal is the sum of the three line totals and nothing else."""
    # Arrange
    lines = [
        estimated_line(_d("1.10")),
        discretionary_line(_d("2.20")),
        estimated_line(_d("3.30")),
    ]

    # Act
    totals = check_transaction(lines)
    empty = check_transaction([])

    # Assert
    assert totals.subtotal == _d("6.60")
    assert totals.necessary == _d("4.40")
    assert totals.discretionary == _d("2.20")
    assert empty.subtotal == _d("0")
    assert empty.status == "ok"


def test_deposit_inherits_nearest_preceding_class_and_tag() -> None:
    """Deposits after candy then eggs inherit the class and tag of eggs."""
    # Act
    resolved = inherit_deposit_classes([_CANDY, _EGGS, _DEPOSIT, _DEPOSIT])

    # Assert
    assert [item.classification for item in resolved] == [
        GroceryClass.DISCRETIONARY,
        GroceryClass.NECESSARY,
        GroceryClass.NECESSARY,
        GroceryClass.NECESSARY,
    ]
    assert [item.class_source for item in resolved[2:]] == [
        ClassSource.JUDGMENT,
        ClassSource.JUDGMENT,
    ]
    assert [item.is_deposit for item in resolved] == [False, False, True, True]
    assert not any(item.orphan for item in resolved)


def test_inherited_necessary_deposit_has_zero_premium() -> None:
    """An inherited necessary deposit is necessary at its line total."""
    # Arrange
    resolved = inherit_deposit_classes([_EGGS, _DEPOSIT])

    # Act
    line = deposit_line(_d("0.60"), resolved[1].classification)

    # Assert
    assert line.necessary == _d("0.60")
    assert line.premium == _d("0")
    assert line.discretionary == _d("0")


def test_inherited_discretionary_deposit_is_discretionary() -> None:
    """An inherited discretionary deposit is discretionary at its line total."""
    # Arrange
    resolved = inherit_deposit_classes([_CANDY, _DEPOSIT])

    # Act
    line = deposit_line(_d("0.60"), resolved[1].classification)

    # Assert
    assert resolved[1].class_source is ClassSource.LIST
    assert line.discretionary == _d("0.60")
    assert line.necessary == _d("0")
    assert line.premium == _d("0")


def test_orphan_deposit_is_flagged_necessary_at_price_paid() -> None:
    """A deposit with no preceding item is an orphan, necessary at price paid."""
    # Act
    resolved = inherit_deposit_classes([_DEPOSIT, _CANDY])
    line = deposit_line(_d("0.10"), resolved[0].classification)

    # Assert
    assert resolved[0].orphan is True
    assert resolved[0].classification is GroceryClass.NECESSARY
    assert resolved[0].class_source is ClassSource.LIST
    assert line.necessary == _d("0.10")
    assert line.premium == _d("0")
    assert resolved[1].orphan is False


def test_deposit_inheritance_stays_within_order() -> None:
    """A deposit that opens a second order is an orphan of that order."""
    # Arrange
    first_order = [_CANDY, _EGGS]
    second_order = [_DEPOSIT, _CANDY]

    # Act
    resolved_first = inherit_deposit_classes(first_order)
    resolved_second = inherit_deposit_classes(second_order)

    # Assert
    assert resolved_first[-1].classification is GroceryClass.NECESSARY
    assert resolved_second[0].orphan is True
    assert resolved_second[0].class_source is ClassSource.LIST


def test_non_deposit_without_class_is_rejected() -> None:
    """A non-deposit item with no class cannot be resolved."""
    # Act / Assert
    with pytest.raises(ValueError, match="class"):
        inherit_deposit_classes([SequenceItem(is_deposit=False)])
