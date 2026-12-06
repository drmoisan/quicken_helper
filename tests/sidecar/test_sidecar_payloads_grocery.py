"""Tests for ``quicken_helper.sidecar.payloads_grocery``.

The readers are checked for each valid and invalid param shape, and the
serializers for the result shapes of the five ``grocery.*`` methods. Amounts
are asserted as exact strings, so an exponent or a changed digit fails the
test. Every value is synthetic.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.grocery.analysis import (
    AnalysisResult,
    CorrectionOutcome,
    ListsView,
    ResultFlag,
)
from quicken_helper.grocery.model import (
    BaselineMapping,
    BaselineSource,
    ClassSource,
    GroceryClass,
    GroceryLists,
    ListEntry,
    OverrideStatus,
)
from quicken_helper.grocery.report import (
    GroceryReport,
    ReportItem,
    ReportTotals,
    ReportTransaction,
)
from quicken_helper.sidecar.framing import JsonObject, RpcError
from quicken_helper.sidecar.payloads_grocery import (
    AnalysisRunParams,
    CorrectionParams,
    DateRange,
    read_analysis_run_params,
    read_lists_correct_params,
    read_lists_get_params,
    read_overrides_status_params,
    read_report_get_params,
    serialize_analysis_result,
    serialize_correction_outcome,
    serialize_decimal,
    serialize_lists,
    serialize_override_status,
    serialize_report,
)

# A param reader: returns the typed params or raises ``RpcError``.
type Reader = Callable[[JsonObject], object]


def rejected(params: JsonObject, read: Reader) -> RpcError:
    """Return the error that reader ``read`` raises for ``params``."""
    with pytest.raises(RpcError) as caught:
        read(params)
    return caught.value


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (Decimal("1E+2"), "100"),
        (Decimal("-0.50"), "-0.50"),
        (Decimal("21.82"), "21.82"),
        (Decimal("0"), "0"),
        (Decimal("1E-7"), "0.0000001"),
    ],
    ids=["exponent", "negative", "cents", "zero", "small"],
)
def test_decimal_serialized_fixed_point(value: Decimal, text: str) -> None:
    """An amount is emitted in fixed-point text with its digits unchanged."""
    # Act
    serialized = serialize_decimal(value)

    # Assert
    assert serialized == text


def test_read_analysis_run_params_defaults() -> None:
    """Without params the range is open and ``reanalyze`` is ``False``."""
    # Act
    request = read_analysis_run_params({})

    # Assert
    assert request == AnalysisRunParams(
        date_range=DateRange(date_from=None, date_to=None), reanalyze=False
    )


def test_read_analysis_run_params_parses_dates_and_flag() -> None:
    """Both ISO dates and the flag are parsed into their typed values."""
    # Act
    request = read_analysis_run_params(
        {"date_from": "2026-01-05", "date_to": "2026-01-20", "reanalyze": True}
    )

    # Assert
    assert request == AnalysisRunParams(
        date_range=DateRange(date_from=date(2026, 1, 5), date_to=date(2026, 1, 20)),
        reanalyze=True,
    )


@pytest.mark.parametrize(
    ("params", "param", "reason"),
    [
        ({"other": 1}, "other", "unknown param"),
        ({"date_from": "01/05/2026"}, "date_from", "must be an ISO date"),
        ({"date_to": "2026-02-30"}, "date_to", "must be an ISO date"),
        ({"date_from": "20260105"}, "date_from", "must be an ISO date"),
        ({"date_to": 20260105}, "date_to", "must be a string"),
        ({"reanalyze": "yes"}, "reanalyze", "must be a boolean"),
        ({"reanalyze": 1}, "reanalyze", "must be a boolean"),
    ],
    ids=[
        "unknown_key",
        "slash_date",
        "impossible_day",
        "compact_date",
        "integer_date",
        "text_flag",
        "integer_flag",
    ],
)
def test_read_analysis_run_params_rejects(
    params: JsonObject, param: str, reason: str
) -> None:
    """An unknown key, a malformed date, or a non-boolean flag is -32602."""
    # Act
    error = rejected(params, read_analysis_run_params)

    # Assert
    assert error.code == -32602
    assert error.data == {"param": param, "reason": reason}


def test_read_report_get_params_parses_one_end() -> None:
    """A range with only ``date_to`` leaves ``date_from`` as ``None``."""
    # Act
    date_range = read_report_get_params({"date_to": "2026-03-31"})

    # Assert
    assert date_range == DateRange(date_from=None, date_to=date(2026, 3, 31))


@pytest.mark.parametrize(
    ("params", "param", "reason"),
    [
        ({"reanalyze": True}, "reanalyze", "unknown param"),
        ({"date_from": "2026-13-01"}, "date_from", "must be an ISO date"),
        ({"date_to": "tomorrow"}, "date_to", "must be an ISO date"),
    ],
    ids=["unknown_key", "impossible_month", "word"],
)
def test_read_report_get_params_rejects(
    params: JsonObject, param: str, reason: str
) -> None:
    """An unknown key or a malformed date is -32602."""
    # Act
    error = rejected(params, read_report_get_params)

    # Assert
    assert error.code == -32602
    assert error.data == {"param": param, "reason": reason}


@pytest.mark.parametrize(
    "read",
    [read_lists_get_params, read_overrides_status_params],
    ids=["lists_get", "overrides_status"],
)
def test_no_param_readers_accept_empty_and_reject_any_key(read: Reader) -> None:
    """A method without params accepts ``{}`` and rejects any key with -32602."""
    # Act
    accepted = read({})
    error = rejected({"other": 1}, read)

    # Assert
    assert accepted is None
    assert error.code == -32602
    assert error.data == {"param": "other", "reason": "unknown param"}


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        (
            {"description": "synthetic item", "classification": "necessary"},
            CorrectionParams(
                description="synthetic item",
                classification=GroceryClass.NECESSARY,
                canonical=None,
            ),
        ),
        (
            {
                "description": "synthetic item",
                "classification": "discretionary",
                "canonical": "candy",
            },
            CorrectionParams(
                description="synthetic item",
                classification=GroceryClass.DISCRETIONARY,
                canonical="candy",
            ),
        ),
    ],
    ids=["without_canonical", "with_canonical"],
)
def test_read_lists_correct_params(params: JsonObject, expected: object) -> None:
    """The description, the chosen list, and the optional canonical name are read."""
    # Act
    request = read_lists_correct_params(params)

    # Assert
    assert request == expected


@pytest.mark.parametrize(
    ("params", "param", "reason"),
    [
        ({"classification": "necessary"}, "description", "missing required param"),
        ({"description": "synthetic item"}, "classification", "missing required param"),
        (
            {"description": "synthetic item", "classification": "premium"},
            "classification",
            "must be necessary or discretionary",
        ),
        (
            {"description": "synthetic item", "classification": "Necessary"},
            "classification",
            "must be necessary or discretionary",
        ),
        (
            {"description": 7, "classification": "necessary"},
            "description",
            "must be a string",
        ),
        (
            {
                "description": "synthetic item",
                "classification": "necessary",
                "canonical": 7,
            },
            "canonical",
            "must be a string",
        ),
        (
            {
                "description": "synthetic item",
                "classification": "necessary",
                "other": 1,
            },
            "other",
            "unknown param",
        ),
    ],
    ids=[
        "missing_description",
        "missing_classification",
        "other_classification",
        "capitalized_classification",
        "integer_description",
        "integer_canonical",
        "unknown_key",
    ],
)
def test_read_lists_correct_params_rejects(
    params: JsonObject, param: str, reason: str
) -> None:
    """A missing or malformed correction param is -32602."""
    # Act
    error = rejected(params, read_lists_correct_params)

    # Assert
    assert error.code == -32602
    assert error.data == {"param": param, "reason": reason}


def test_serialize_analysis_result_has_status_and_counts_only() -> None:
    """The finished result holds the status and the four counts; flags stay internal."""
    # Arrange
    result = AnalysisResult(
        status="completed",
        items_analyzed=7,
        transactions_analyzed=3,
        flagged_count=2,
        mismatch_count=1,
        flags=(ResultFlag(reason="line_total_missing", count=4),),
    )

    # Act
    payload = serialize_analysis_result(result)

    # Assert
    assert payload == {
        "status": "completed",
        "items_analyzed": 7,
        "transactions_analyzed": 3,
        "flagged_count": 2,
        "mismatch_count": 1,
    }


def test_serialize_report_emits_fixed_point_amounts_and_item_tags() -> None:
    """Totals and rows carry fixed-point strings; items carry tags and flags."""
    # Arrange
    report = GroceryReport(
        totals=ReportTotals(
            subtotal=Decimal("1E+2"),
            necessary=Decimal("15.28"),
            premium=Decimal("2.45"),
            discretionary=Decimal("4.09"),
        ),
        transactions=(
            ReportTransaction(
                transaction_key="synthetic-key-1",
                purchase_date=date(2026, 1, 5),
                merchant="Synthetic Grocer",
                subtotal=Decimal("21.82"),
                necessary=Decimal("15.28"),
                premium=Decimal("2.45"),
                discretionary=Decimal("4.09"),
                status="mismatch",
                items=(
                    ReportItem(
                        description="synthetic eggs 12 ct",
                        classification=GroceryClass.NECESSARY,
                        class_source=ClassSource.LIST,
                        baseline_source=BaselineSource.BLS,
                        flags=("review", "size_unparsed"),
                    ),
                    ReportItem(
                        description="synthetic candy",
                        classification=GroceryClass.DISCRETIONARY,
                        class_source=ClassSource.JUDGMENT,
                        baseline_source=None,
                        flags=(),
                    ),
                ),
            ),
        ),
    )

    # Act
    payload = serialize_report(report)

    # Assert
    assert payload == {
        "totals": {
            "subtotal": "100",
            "necessary": "15.28",
            "premium": "2.45",
            "discretionary": "4.09",
        },
        "transactions": [
            {
                "transaction_key": "synthetic-key-1",
                "date": "2026-01-05",
                "merchant": "Synthetic Grocer",
                "subtotal": "21.82",
                "necessary": "15.28",
                "premium": "2.45",
                "discretionary": "4.09",
                "status": "mismatch",
                "items": [
                    {
                        "description": "synthetic eggs 12 ct",
                        "classification": "necessary",
                        "source_tag": "List",
                        "baseline_source": "bls",
                        "flags": ["review", "size_unparsed"],
                    },
                    {
                        "description": "synthetic candy",
                        "classification": "discretionary",
                        "source_tag": "Judgment",
                        "baseline_source": None,
                        "flags": [],
                    },
                ],
            }
        ],
    }


def test_serialize_report_without_transactions() -> None:
    """An empty report has zero totals and an empty transaction list."""
    # Arrange
    zero = Decimal("0")
    report = GroceryReport(
        totals=ReportTotals(
            subtotal=zero, necessary=zero, premium=zero, discretionary=zero
        ),
        transactions=(),
    )

    # Act
    payload = serialize_report(report)

    # Assert
    assert payload["transactions"] == []
    assert payload["totals"] == {
        "subtotal": "0",
        "necessary": "0",
        "premium": "0",
        "discretionary": "0",
    }


def test_serialize_lists_emits_canonical_names_with_aliases() -> None:
    """Each entry is its canonical name with its aliases; baseline data is omitted."""
    # Arrange
    view = ListsView(
        lists=GroceryLists(
            necessary=(
                ListEntry(
                    canonical="eggs",
                    aliases=("large eggs",),
                    baseline=BaselineMapping(bls_item="708111", unit="dozen"),
                ),
            ),
            discretionary=(ListEntry(canonical="candy"),),
        ),
        version="synthetic-version-1",
        error="synthetic validation error",
    )

    # Act
    payload = serialize_lists(view)

    # Assert
    assert payload == {
        "version": "synthetic-version-1",
        "necessary": [{"canonical": "eggs", "aliases": ["large eggs"]}],
        "discretionary": [{"canonical": "candy", "aliases": []}],
    }


@pytest.mark.parametrize("applied", [True, False], ids=["applied", "unchanged"])
def test_serialize_correction_outcome(applied: bool) -> None:
    """The outcome is the list version and whether the lists changed."""
    # Act
    payload = serialize_correction_outcome(
        CorrectionOutcome(version="synthetic-version-2", applied=applied)
    )

    # Assert
    assert payload == {"version": "synthetic-version-2", "applied": applied}


def test_serialize_override_status() -> None:
    """The status carries its five fields, with the errors as a list."""
    # Arrange
    status = OverrideStatus(
        path="data/grocery/baseline-overrides.json",
        present=True,
        valid=False,
        entry_count=0,
        errors=("synthetic error",),
    )

    # Act
    payload = serialize_override_status(status)

    # Assert
    assert payload == {
        "path": "data/grocery/baseline-overrides.json",
        "present": True,
        "valid": False,
        "entry_count": 0,
        "errors": ["synthetic error"],
    }
