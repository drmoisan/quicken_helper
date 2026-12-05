"""Param readers and payload serializers of the ``grocery.*`` methods.

Both halves are pure and perform no I/O. Readers use ``ParamReader``, so an
unknown key, a missing key, or a wrong JSON type is -32602 with
``data = {"param", "reason"}``. Serializers produce the result shapes of the
five methods:

- every amount is a ``format(value, "f")`` string, so no exponent text is
  produced and each value matches ``$defs/decimal`` of the common schema;
- counts are integers;
- dates are ISO ``YYYY-MM-DD`` strings;
- an enumeration crosses the protocol as its value.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING

from quicken_helper.grocery.model import GroceryClass
from quicken_helper.sidecar.payloads import ParamReader, invalid_param, read_no_params

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from quicken_helper.grocery.analysis import (
        AnalysisResult,
        CorrectionOutcome,
        ListsView,
    )
    from quicken_helper.grocery.model import ListEntry, OverrideStatus
    from quicken_helper.grocery.report import (
        GroceryReport,
        ReportItem,
        ReportTransaction,
    )
    from quicken_helper.sidecar.framing import JsonObject

__all__ = [
    "AnalysisRunParams",
    "CorrectionParams",
    "DateRange",
    "read_analysis_run_params",
    "read_lists_correct_params",
    "read_lists_get_params",
    "read_overrides_status_params",
    "read_report_get_params",
    "serialize_analysis_result",
    "serialize_correction_outcome",
    "serialize_decimal",
    "serialize_lists",
    "serialize_override_status",
    "serialize_report",
]

_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class DateRange:
    """An optional inclusive date range.

    Attributes:
        date_from: The first date, or ``None`` when the key is omitted.
        date_to: The last date, or ``None`` when the key is omitted.
    """

    date_from: date | None
    date_to: date | None


@dataclass(frozen=True)
class AnalysisRunParams:
    """``grocery.analysis.run`` params.

    Attributes:
        date_range: The optional date range of the items to analyze.
        reanalyze: Whether stored lines of the range are recomputed.
    """

    date_range: DateRange
    reanalyze: bool


@dataclass(frozen=True)
class CorrectionParams:
    """``grocery.lists.correct`` params.

    Attributes:
        description: The item description being corrected.
        classification: The list the user chose.
        canonical: The canonical entry the user named, or ``None``.
    """

    description: str
    classification: GroceryClass
    canonical: str | None


def _optional_date(reader: ParamReader, key: str) -> date | None:
    """Return the ISO date ``key``, or ``None`` when the key is omitted.

    Args:
        reader: The reader of the params object.
        key: The param name.

    Returns:
        date | None: The parsed date.

    Raises:
        RpcError: -32602 for a non-string or a text that is not a calendar
            date in ``YYYY-MM-DD`` form.
    """
    if not reader.has(key):
        return None
    text = reader.text(key)
    # The pattern fixes the form; ``fromisoformat`` rejects an impossible day.
    if _ISO_DATE.match(text) is None:
        raise invalid_param(key, "must be an ISO date")
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise invalid_param(key, "must be an ISO date") from None


def _date_range(reader: ParamReader) -> DateRange:
    """Return the optional ``date_from`` and ``date_to`` of ``reader``."""
    return DateRange(
        date_from=_optional_date(reader, "date_from"),
        date_to=_optional_date(reader, "date_to"),
    )


def read_analysis_run_params(params: JsonObject) -> AnalysisRunParams:
    """Read ``grocery.analysis.run`` params.

    Args:
        params: ``{"date_from"?, "date_to"?, "reanalyze"?}``.

    Returns:
        AnalysisRunParams: The range and the flag; ``reanalyze`` is ``False``
        when omitted.

    Raises:
        RpcError: -32602 for an unknown key, a malformed date, or a
            non-boolean ``reanalyze``.
    """
    reader = ParamReader(params, ("date_from", "date_to", "reanalyze"))
    return AnalysisRunParams(
        date_range=_date_range(reader), reanalyze=reader.flag("reanalyze", False)
    )


def read_report_get_params(params: JsonObject) -> DateRange:
    """Read ``grocery.report.get`` params: the optional date range.

    Raises:
        RpcError: -32602 for an unknown key or a malformed date.
    """
    return _date_range(ParamReader(params, ("date_from", "date_to")))


def read_lists_get_params(params: JsonObject) -> None:
    """Read ``grocery.lists.get`` params (none); -32602 for any key."""
    read_no_params(params)


def read_overrides_status_params(params: JsonObject) -> None:
    """Read ``grocery.overrides.status`` params (none); -32602 for any key."""
    read_no_params(params)


def read_lists_correct_params(params: JsonObject) -> CorrectionParams:
    """Read ``grocery.lists.correct`` params.

    Args:
        params: ``{"description", "classification", "canonical"?}``.

    Returns:
        CorrectionParams: The description, the chosen list, and the optional
        canonical name.

    Raises:
        RpcError: -32602 for an unknown key, a missing or non-string
            ``description`` or ``classification``, a ``classification`` other
            than ``necessary`` or ``discretionary``, or a non-string
            ``canonical``.
    """
    reader = ParamReader(params, ("description", "classification", "canonical"))
    description = reader.text("description")
    chosen = reader.text("classification")
    try:
        classification = GroceryClass(chosen)
    except ValueError:
        raise invalid_param(
            "classification", "must be necessary or discretionary"
        ) from None
    canonical = reader.text("canonical") if reader.has("canonical") else None
    return CorrectionParams(
        description=description, classification=classification, canonical=canonical
    )


def serialize_decimal(value: Decimal) -> str:
    """Return ``value`` in fixed-point text, without exponent notation.

    Args:
        value: The amount.

    Returns:
        str: ``format(value, "f")``; the digits of ``value`` are kept as they
        are, so ``Decimal("1E+2")`` gives ``100``.
    """
    return format(value, "f")


def serialize_analysis_result(result: AnalysisResult) -> JsonObject:
    """Return the ``task.finished`` result of ``grocery.analysis.run``.

    Args:
        result: The outcome of the run.

    Returns:
        JsonObject: ``status`` and the four counts.
    """
    return {
        "status": result.status,
        "items_analyzed": result.items_analyzed,
        "transactions_analyzed": result.transactions_analyzed,
        "flagged_count": result.flagged_count,
        "mismatch_count": result.mismatch_count,
    }


def _serialize_report_item(item: ReportItem) -> JsonObject:
    """Return one item of a report transaction.

    Args:
        item: The analyzed item.

    Returns:
        JsonObject: ``description``, ``classification``, ``source_tag``,
        ``baseline_source`` (``null`` for a discretionary item), and ``flags``.
    """
    baseline = item.baseline_source
    return {
        "description": item.description,
        "classification": item.classification.value,
        "source_tag": item.class_source.value,
        "baseline_source": baseline.value if baseline is not None else None,
        "flags": list(item.flags),
    }


def _serialize_report_transaction(row: ReportTransaction) -> JsonObject:
    """Return one transaction row of the report.

    Args:
        row: The transaction row.

    Returns:
        JsonObject: The key, date, merchant, the four amounts, the status,
        and the items.
    """
    return {
        "transaction_key": row.transaction_key,
        "date": row.purchase_date.isoformat(),
        "merchant": row.merchant,
        "subtotal": serialize_decimal(row.subtotal),
        "necessary": serialize_decimal(row.necessary),
        "premium": serialize_decimal(row.premium),
        "discretionary": serialize_decimal(row.discretionary),
        "status": row.status,
        # One entry per analyzed item, in the order of the report.
        "items": [_serialize_report_item(item) for item in row.items],
    }


def serialize_report(report: GroceryReport) -> JsonObject:
    """Return the ``grocery.report.get`` result.

    Args:
        report: The report of the stored transactions.

    Returns:
        JsonObject: ``totals`` (four amounts) and ``transactions``.
    """
    totals = report.totals
    return {
        "totals": {
            "subtotal": serialize_decimal(totals.subtotal),
            "necessary": serialize_decimal(totals.necessary),
            "premium": serialize_decimal(totals.premium),
            "discretionary": serialize_decimal(totals.discretionary),
        },
        # One row per transaction, in the order of the report.
        "transactions": [
            _serialize_report_transaction(row) for row in report.transactions
        ],
    }


def _serialize_entries(entries: Sequence[ListEntry]) -> list[JsonObject]:
    """Return the canonical name and the aliases of each list entry.

    Args:
        entries: The entries of one list, in file order.

    Returns:
        list[JsonObject]: One ``{"canonical", "aliases"}`` object per entry.
    """
    # Baseline lookup data stays in the sidecar; the view needs names only.
    return [
        {"canonical": entry.canonical, "aliases": list(entry.aliases)}
        for entry in entries
    ]


def serialize_lists(view: ListsView) -> JsonObject:
    """Return the ``grocery.lists.get`` result.

    Args:
        view: The active lists with their version.

    Returns:
        JsonObject: ``version``, ``necessary``, and ``discretionary``.
    """
    return {
        "version": view.version,
        "necessary": _serialize_entries(view.lists.necessary),
        "discretionary": _serialize_entries(view.lists.discretionary),
    }


def serialize_correction_outcome(outcome: CorrectionOutcome) -> JsonObject:
    """Return the ``grocery.lists.correct`` result: ``version`` and ``applied``."""
    return {"version": outcome.version, "applied": outcome.applied}


def serialize_override_status(status: OverrideStatus) -> JsonObject:
    """Return the ``grocery.overrides.status`` result.

    Args:
        status: The state of the override table.

    Returns:
        JsonObject: ``path``, ``present``, ``valid``, ``entry_count``, and
        ``errors``.
    """
    return {
        "path": status.path,
        "present": status.present,
        "valid": status.valid,
        "entry_count": status.entry_count,
        "errors": list(status.errors),
    }
