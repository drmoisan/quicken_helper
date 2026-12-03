"""Property-based tests for ``quicken_helper.controllers.conversion_pipeline``.

Each ``@given`` test runs with ``derandomize=True`` (the same examples on every
run), ``database=None`` (no example database), and ``deadline=None`` (no
wall-clock timing). The tests use no pytest fixture and no patch: the filter
steps are pure, and every example builds its own records and context. Each
docstring states the property that the test asserts over the generated inputs.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

from hypothesis import given, settings, strategies as st

from quicken_helper.controllers import conversion_pipeline as cp, transaction_filters
from quicken_helper.controllers.io_service import ParseStats

type Record = dict[str, Any]
type Step = Callable[[cp.ConversionContext, None], cp.ConversionContext]

# Documented values of the four validated request fields, in declaration order.
DOCUMENTED: dict[str, tuple[str, ...]] = {
    "output_format": ("csv", "qif"),
    "csv_profile": ("default", "quicken-windows", "quicken-mac"),
    "payee_match_mode": (
        "contains",
        "exact",
        "startswith",
        "endswith",
        "glob",
        "regex",
    ),
    "payee_combine": ("any", "all"),
}
PAYEES = ("Coffee Grocer", "coffee shop", "Grocer Mart", "Gas Station", "Bookstore")
TOKENS = st.text(
    alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
)
FIRST_DAY, LAST_DAY = date(2024, 1, 1), date(2024, 12, 31)


def build_record(day: date, payee: str) -> Record:
    """Return a record holding ``day`` as ISO text and ``payee``."""
    return {"date": day.isoformat(), "payee": payee}


# A record holds an ISO date between the fixed bounds and a payee from PAYEES.
RECORD = st.builds(build_record, st.dates(FIRST_DAY, LAST_DAY), st.sampled_from(PAYEES))
RECORD_LISTS = st.lists(RECORD, max_size=12)
# A date bound is empty or an ISO date between the fixed bounds.
BOUND = st.one_of(st.just(""), st.dates(FIRST_DAY, LAST_DAY).map(date.isoformat))
# Request options of the filter steps: date bounds and every payee setting.
OPTIONS = st.fixed_dictionaries(
    {
        "date_from": BOUND,
        "date_to": BOUND,
        "payee_queries": st.lists(TOKENS.filter(bool), max_size=3).map(tuple),
        "payee_match_mode": st.sampled_from(DOCUMENTED["payee_match_mode"]),
        "payee_case_sensitive": st.booleans(),
        "payee_combine": st.sampled_from(DOCUMENTED["payee_combine"]),
    }
)
# Each validated field draws a documented value or text over lowercase letters and "-".
FIELD_VALUES = st.fixed_dictionaries(
    {
        field: st.one_of(
            st.sampled_from(values), st.text(alphabet="abcdefghijklmnopqrstuvwxyz-")
        )
        for field, values in DOCUMENTED.items()
    }
)


def make_context(
    records: list[Record], options: dict[str, Any]
) -> cp.ConversionContext:
    """Return a context over ``records`` with a request built from ``options``.

    ``options`` is a ``dict[str, Any]`` keyword mapping that models untyped JSON
    input, so a value outside a ``Literal`` field type can reach the request.
    """
    request = cp.ConversionRequest(
        input_path=Path("in") / "bank.qif",
        output_path=Path("out") / "bank.csv",
        **options,
    )
    return cp.ConversionContext(request, tuple(records), ParseStats())


def helper_result(
    name: str, records: list[Record], request: cp.ConversionRequest
) -> Any:
    """Return the ``transaction_filters`` result that the step named ``name`` must equal."""
    # The date step mirrors filter_date_range; the payee step mirrors the multi filter.
    if name == "filter_date_range":
        return transaction_filters.filter_date_range(
            records, request.date_from, request.date_to
        )
    return transaction_filters.apply_multi_payee_filters(
        records,
        list(request.payee_queries),
        mode=request.payee_match_mode,
        case_sensitive=request.payee_case_sensitive,
        combine=request.payee_combine,
    )


STEPS: dict[str, Step] = {
    "filter_date_range": cp.filter_date_range_step,
    "filter_payees": cp.filter_payees_step,
}


@settings(derandomize=True, database=None, deadline=None)
@given(values=FIELD_VALUES)
def test_property_request_validation_names_first_undocumented_field(
    values: dict[str, str],
) -> None:
    """Property: for values of the four validated fields, each drawn from its documented
    set or from text over lowercase letters and "-", construction succeeds exactly when
    every value is documented, and otherwise raises ValueError whose message names the
    first field in declaration order that holds an undocumented value."""
    # Arrange
    # The expected offender is the first field, in declaration order, out of its set.
    invalid = [
        field for field, values_ in DOCUMENTED.items() if values[field] not in values_
    ]
    # Act
    try:
        request = make_context([], dict(values)).request
        error = None
    except ValueError as raised:
        request, error = None, raised
    # Assert
    if not invalid:
        assert error is None and request is not None
        # Every validated field holds the drawn value.
        assert all(getattr(request, field) == value for field, value in values.items())
    else:
        assert error is not None
        message = str(error)
        assert message.startswith(invalid[0])
        assert repr(values[invalid[0]]) in message


@settings(derandomize=True, database=None, deadline=None)
@given(records=RECORD_LISTS, options=OPTIONS, name=st.sampled_from(sorted(STEPS)))
def test_property_filter_step_equals_helper_and_keeps_input(
    records: list[Record], options: dict[str, Any], name: str
) -> None:
    """Property: for any records and options, each filter step returns a tuple equal to
    the corresponding transaction_filters result, each returned record is an input record by
    identity, and the input context and records equal a deep copy taken before."""
    # Arrange
    context = make_context(records, options)
    before = copy.deepcopy(context)
    expected = helper_result(name, list(records), context.request)
    # Act
    result = STEPS[name](context, None)
    # Assert
    assert isinstance(result.transactions, tuple)
    assert list(result.transactions) == expected
    # Every returned record is one of the input record objects.
    assert all(any(r is s for s in context.transactions) for r in result.transactions)
    assert context == before


@settings(derandomize=True, database=None, deadline=None)
@given(records=RECORD_LISTS, name=st.sampled_from(sorted(STEPS)))
def test_property_filter_step_with_empty_options_keeps_records(
    records: list[Record], name: str
) -> None:
    """Property: with empty date bounds and no payee queries, each filter step returns
    records equal to the input, in the input order."""
    # Arrange
    context = make_context(records, {})
    # Act
    result = STEPS[name](context, None)
    # Assert
    assert list(result.transactions) == records


@settings(derandomize=True, database=None, deadline=None)
@given(records=RECORD_LISTS, options=OPTIONS)
def test_property_filter_steps_commute(
    records: list[Record], options: dict[str, Any]
) -> None:
    """Property: applying the date step then the payee step, or the payee step then the
    date step, yields the same record objects (by identity) in the same order."""
    # Arrange
    context = make_context(records, options)
    # Act
    date_first = cp.filter_payees_step(cp.filter_date_range_step(context, None), None)
    payee_first = cp.filter_date_range_step(cp.filter_payees_step(context, None), None)
    # Assert
    assert [id(r) for r in date_first.transactions] == [
        id(r) for r in payee_first.transactions
    ]
