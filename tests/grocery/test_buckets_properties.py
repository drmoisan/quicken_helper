"""Property tests of the bucket arithmetic and deposit inheritance.

Every strategy draws synthetic values. Each test is derandomized and uses no
example database, so a run is reproducible.
"""

from __future__ import annotations

from decimal import Decimal

from hypothesis import given, settings, strategies as st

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

_ZERO = Decimal("0")

_ACTUALS = st.decimals(
    min_value=Decimal("0.00"),
    max_value=Decimal("9999.99"),
    places=2,
    allow_nan=False,
    allow_infinity=False,
)
_PRICES = st.one_of(
    st.decimals(min_value=Decimal("0.001"), max_value=Decimal("100.000"), places=3),
    st.decimals(
        min_value=Decimal("0.000001"), max_value=Decimal("100.000000"), places=6
    ),
)
_QUANTITIES = st.integers(min_value=1, max_value=24).map(Decimal)
_PACK_SIZES = st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10"), places=4)
_NECESSARY_ARGUMENTS = st.tuples(_ACTUALS, _QUANTITIES, _PACK_SIZES, _PRICES)


def _necessary(arguments: tuple[Decimal, Decimal, Decimal, Decimal]) -> LineBuckets:
    """Build a necessary line from (actual, quantity, pack size, price)."""
    actual, quantity, pack_size, price = arguments
    return necessary_line(
        actual, quantity=quantity, pack_size=pack_size, baseline_unit_price=price
    )


_LINES = st.one_of(
    _NECESSARY_ARGUMENTS.map(_necessary),
    _ACTUALS.map(estimated_line),
    _ACTUALS.map(discretionary_line),
)
_SEQUENCE_ITEMS = st.one_of(
    st.just(SequenceItem(is_deposit=True)),
    st.builds(
        SequenceItem,
        is_deposit=st.just(False),
        classification=st.sampled_from(list(GroceryClass)),
        class_source=st.sampled_from(list(ClassSource)),
    ),
)


@settings(derandomize=True, database=None, deadline=None)
@given(arguments=_NECESSARY_ARGUMENTS)
def test_necessary_line_partitions_actual_within_bounds(
    arguments: tuple[Decimal, Decimal, Decimal, Decimal],
) -> None:
    """A necessary line sums to actual, with bounded necessary and premium."""
    # Arrange
    actual, quantity, pack_size, price = arguments

    # Act
    line = _necessary(arguments)

    # Assert
    assert line.necessary + line.premium + line.discretionary == actual
    assert _ZERO <= line.necessary <= actual
    assert line.premium >= _ZERO
    assert line.discretionary == _ZERO
    assert line.necessary == min(actual, baseline_line(quantity, pack_size, price))


@settings(derandomize=True, database=None, deadline=None)
@given(arguments=_NECESSARY_ARGUMENTS)
def test_premium_is_zero_when_actual_does_not_exceed_baseline(
    arguments: tuple[Decimal, Decimal, Decimal, Decimal],
) -> None:
    """Premium is zero at or below the baseline and the excess above it."""
    # Arrange
    actual, quantity, pack_size, price = arguments
    baseline = baseline_line(quantity, pack_size, price)

    # Act
    line = _necessary(arguments)

    # Assert
    if actual <= baseline:
        assert line.premium == _ZERO
        assert line.necessary == actual
    else:
        assert line.premium == actual - baseline
        assert line.necessary == baseline


@settings(derandomize=True, database=None, deadline=None)
@given(actual=_ACTUALS)
def test_discretionary_and_estimated_line_constraints(actual: Decimal) -> None:
    """A discretionary line has no necessary or premium; an estimated no premium."""
    # Act
    discretionary = discretionary_line(actual)
    estimated = estimated_line(actual)

    # Assert
    assert discretionary.necessary == _ZERO
    assert discretionary.premium == _ZERO
    assert discretionary.discretionary == actual
    assert estimated.premium == _ZERO
    assert estimated.necessary == actual
    assert estimated.discretionary == _ZERO


@settings(derandomize=True, database=None, deadline=None)
@given(lines=st.lists(_LINES, max_size=40))
def test_report_sum_equals_subtotal(lines: list[LineBuckets]) -> None:
    """The buckets of any set of lines sum to the subtotal of line totals."""
    # Act
    totals = check_transaction(lines)

    # Assert
    assert totals.status == "ok"
    assert totals.subtotal == sum((line.actual for line in lines), _ZERO)
    assert totals.necessary + totals.premium + totals.discretionary == totals.subtotal


@settings(derandomize=True, database=None, deadline=None)
@given(data=st.data(), lines=st.lists(_LINES, max_size=40))
def test_totals_are_invariant_under_permutation_without_deposits(
    data: st.DataObject, lines: list[LineBuckets]
) -> None:
    """Reordering lines that hold no deposit leaves the totals unchanged."""
    # Arrange
    permuted = data.draw(st.permutations(lines))

    # Act / Assert
    assert check_transaction(permuted) == check_transaction(lines)


@settings(derandomize=True, database=None, deadline=None)
@given(items=st.lists(_SEQUENCE_ITEMS, max_size=40), actual=_ACTUALS)
def test_deposit_inherits_nearest_preceding_non_deposit(
    items: list[SequenceItem], actual: Decimal
) -> None:
    """Each deposit has the class and tag of the nearest preceding non-deposit.

    A deposit with none before it is an orphan: flagged, and necessary at
    price paid.
    """
    # Act
    resolved = inherit_deposit_classes(items)

    # Assert
    assert len(resolved) == len(items)
    # Compare each result with a backward search of the input.
    for index, (item, result) in enumerate(zip(items, resolved, strict=True)):
        assert result.is_deposit == item.is_deposit
        if not item.is_deposit:
            assert result.classification is item.classification
            assert result.class_source is item.class_source
            assert result.orphan is False
            continue
        preceding = [earlier for earlier in items[:index] if not earlier.is_deposit]
        if preceding:
            assert result.classification is preceding[-1].classification
            assert result.class_source is preceding[-1].class_source
            assert result.orphan is False
        else:
            line = deposit_line(actual, result.classification)
            assert result.orphan is True
            assert result.classification is GroceryClass.NECESSARY
            assert line.necessary == actual
            assert line.premium == _ZERO
