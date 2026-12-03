"""Tests for ``quicken_helper.gui_viewers.helpers``.

Covers date parsing and range filtering, the local and module payee filters, the
multi-query combiner, text-widget updates, display formatting, and best-effort byte
decoding. No Tk widget is created; ``set_text`` receives recording stubs. A
call-counting stub asserts that the writer filter runs once per query.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pytest

from quicken_helper.gui_viewers import helpers

PAYEE_TXNS: list[dict[str, Any]] = [
    {"payee": "Coffee Shop"},
    {"payee": "coffee house"},
    {"payee": "Tea Shop"},
]


def payees(txns: list[dict[str, Any]]) -> list[str]:
    """Return the payee of each transaction, in order.

    Args:
        txns: Transaction dictionaries.

    Returns:
        list[str]: The payee values.
    """
    # Reduce the filtered rows to their payees for compact assertions.
    return [str(t["payee"]) for t in txns]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("01/02’25", datetime(2025, 1, 2)),
        ("01/02`25", datetime(2025, 1, 2)),
        ("2025-01-02", datetime(2025, 1, 2)),
        ("", None),
        ("not a date", None),
        ("bad’value", None),
    ],
    ids=["curly-quote", "backtick", "iso", "empty", "unparseable", "retry-fails"],
)
def test_parse_date_maybe_retries_curly_quotes(
    text: str, expected: datetime | None
) -> None:
    """Curly quotes and backticks are normalized before a second parse attempt."""
    # Arrange / Act
    result = helpers.parse_date_maybe(text)

    # Assert
    assert result == expected


@pytest.mark.parametrize(
    ("start", "end", "expected_dates"),
    [
        ("", "", ["01/01/2025", "01/15/2025", "02/01/2025", ""]),
        ("bad", "bad", ["01/01/2025", "01/15/2025", "02/01/2025", ""]),
        ("01/10/2025", "", ["01/15/2025", "02/01/2025"]),
        ("", "01/20/2025", ["01/01/2025", "01/15/2025"]),
        ("01/10/2025", "01/20/2025", ["01/15/2025"]),
    ],
    ids=["no-bounds", "unparseable-bounds", "start-only", "end-only", "both"],
)
def test_filter_date_range_bounds(
    start: str, end: str, expected_dates: list[str]
) -> None:
    """Bounds are inclusive; undated rows are dropped once any bound applies."""
    # Arrange
    txns: list[dict[str, Any]] = [
        {"date": "01/01/2025"},
        {"date": "01/15/2025"},
        {"date": "02/01/2025"},
        {"date": ""},
    ]

    # Act
    result = helpers.filter_date_range(txns, start, end)

    # Assert
    assert [t["date"] for t in result] == expected_dates


@pytest.mark.parametrize(
    ("query", "mode", "case_sensitive", "expected"),
    [
        ("coffee", "contains", False, ["Coffee Shop", "coffee house"]),
        ("Coffee", "contains", True, ["Coffee Shop"]),
        ("tea shop", "exact", False, ["Tea Shop"]),
        ("tea", "startswith", False, ["Tea Shop"]),
        ("shop", "endswith", False, ["Coffee Shop", "Tea Shop"]),
        ("coffee*", "glob", False, ["Coffee Shop", "coffee house"]),
        ("Coffee*", "glob", False, ["Coffee Shop"]),
        ("c?ffee h*", "glob", True, ["coffee house"]),
        ("^c", "regex", False, ["Coffee Shop", "coffee house"]),
        ("^c", "regex", True, ["coffee house"]),
        ("coffee", "fuzzy", False, []),
    ],
    ids=[
        "contains",
        "contains-case",
        "exact",
        "startswith",
        "endswith",
        "glob-lower",
        "glob-smart-case",
        "glob-case",
        "regex",
        "regex-case",
        "unknown-mode",
    ],
)
def test_local_filter_by_payee_modes(
    query: str, mode: str, case_sensitive: bool, expected: list[str]
) -> None:
    """Each match mode selects the expected payees; an unknown mode selects none."""
    # Arrange
    txns = list(PAYEE_TXNS)

    # Act
    result = helpers.local_filter_by_payee(
        txns, query, mode=mode, case_sensitive=case_sensitive
    )

    # Assert
    assert payees(result) == expected


@pytest.mark.parametrize(
    ("queries", "combine", "expected"),
    [
        (["", "  "], "any", ["Coffee Shop", "coffee house", "Tea Shop"]),
        (["coffee", " shop "], "any", ["Coffee Shop", "coffee house", "Tea Shop"]),
        (["coffee", "shop"], "all", ["Coffee Shop"]),
    ],
    ids=["blank-queries", "any", "all"],
)
def test_apply_multi_payee_filters_any_and_all(
    queries: list[str], combine: str, expected: list[str]
) -> None:
    """``any`` returns the de-duplicated union in query order; ``all`` returns the intersection."""
    # Arrange
    txns = list(PAYEE_TXNS)

    # Act
    result = helpers.apply_multi_payee_filters(txns, queries, combine=combine)

    # Assert
    assert payees(result) == expected


def test_apply_multi_payee_filters_local_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without ``filter_by_payee`` on the writer module, the local filter is used."""
    # Arrange
    monkeypatch.delattr(helpers.mod, "filter_by_payee")
    txns = list(PAYEE_TXNS)

    # Act
    result = helpers.apply_multi_payee_filters(
        txns, ["Coffee*", "tea*"], mode="glob", combine="any"
    )

    # Assert
    assert payees(result) == ["Coffee Shop", "Tea Shop"]


class CountingPayeeFilter:
    """Stand-in for the writer module that counts ``filter_by_payee`` calls.

    Attributes:
        calls: The query of each ``filter_by_payee`` call, in call order.
    """

    def __init__(self) -> None:
        """Start with no recorded calls."""
        self.calls: list[str] = []

    def filter_by_payee(
        self,
        txns: list[dict[str, Any]],
        query: str,
        mode: str = "contains",
        case_sensitive: bool = False,
    ) -> list[dict[str, Any]]:
        """Record the call and return the transactions whose payee contains ``query``.

        Args:
            txns: Transactions to filter.
            query: Case-insensitive substring to match.
            mode: Matching mode; recorded only by the call count.
            case_sensitive: Case flag; recorded only by the call count.

        Returns:
            list[dict[str, Any]]: The matching transactions, in input order.
        """
        self.calls.append(query)
        # Select the transactions whose payee contains the query, ignoring case.
        return [t for t in txns if query.lower() in str(t["payee"]).lower()]


def test_apply_multi_payee_filters_calls_filter_once_per_query(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The writer filter is called once per query, and results keep input order."""
    # Arrange
    counter = CountingPayeeFilter()
    monkeypatch.setattr(helpers, "mod", counter)
    txns = list(PAYEE_TXNS)

    # Act
    result = helpers.apply_multi_payee_filters(txns, ["coffee", "tea"], combine="any")

    # Assert
    assert counter.calls == ["coffee", "tea"]
    assert payees(result) == ["Coffee Shop", "coffee house", "Tea Shop"]


class RecordingText:
    """Text-widget stub that records calls and optionally fails on ``delete``.

    Attributes:
        calls: ``(method, arguments)`` per call, in call order.
        fail_on_delete: When true, ``delete`` raises ``RuntimeError`` after recording.
    """

    def __init__(self, *, fail_on_delete: bool = False) -> None:
        """Start with no recorded calls.

        Args:
            fail_on_delete: Whether ``delete`` raises.
        """
        self.calls: list[tuple[str, tuple[object, ...]]] = []
        self.fail_on_delete = fail_on_delete

    def configure(self, **kwargs: Any) -> None:
        """Record a configure call."""
        self.calls.append(("configure", tuple(sorted(kwargs.items()))))

    def delete(self, index1: str, index2: str | None = None) -> None:
        """Record a delete call, then raise when configured to fail.

        Raises:
            RuntimeError: When ``fail_on_delete`` is true.
        """
        self.calls.append(("delete", (index1, index2)))
        if self.fail_on_delete:
            raise RuntimeError("widget destroyed")

    def insert(self, index: str, chars: str, *args: Any) -> None:
        """Record an insert call."""
        self.calls.append(("insert", (index, chars)))


def test_set_text_writes_and_swallows_widget_error() -> None:
    """The widget is enabled, replaced, and disabled; a widget error stops the update silently."""
    # Arrange
    widget = RecordingText()
    failing = RecordingText(fail_on_delete=True)

    # Act
    helpers.set_text(widget, "")
    helpers.set_text(failing, "text")

    # Assert
    assert widget.calls == [
        ("configure", (("state", "normal"),)),
        ("delete", ("1.0", "end")),
        ("insert", ("end", "")),
        ("configure", (("state", "disabled"),)),
    ]
    assert failing.calls == [
        ("configure", (("state", "normal"),)),
        ("delete", ("1.0", "end")),
    ]


class SplitWithDict:
    """Split-like object whose ``to_dict`` returns a mapping."""

    def to_dict(self) -> dict[str, str]:
        """Return the split fields.

        Returns:
            dict[str, str]: Category, memo, and amount.
        """
        return {"category": "Home", "memo": "rent", "amount": "-5"}


class SplitWithText:
    """Split-like object whose ``to_dict`` returns a non-mapping value."""

    def to_dict(self) -> str:
        """Return text instead of a mapping.

        Returns:
            str: A non-mapping value.
        """
        return "not a mapping"


def test_fmt_txn_formats_fields() -> None:
    """Mapping fields render as labeled lines; only mapping-like splits are listed."""
    # Arrange
    txn: dict[str, Any] = {
        "date": "01/02/2025",
        "amount": "-10",
        "payee": "Store",
        "category": None,
        "splits": [
            {"category": "Food", "memo": "", "amount": "-5"},
            SplitWithDict(),
            SplitWithText(),
            object(),
        ],
    }

    # Act
    text = helpers.fmt_txn(txn)
    no_splits = helpers.fmt_txn({"payee": "Plain", "splits": None})
    non_mapping = helpers.fmt_txn(42)

    # Assert
    assert text.splitlines() == [
        "Date: 01/02/2025",
        "Amount: -10",
        "Payee: Store",
        "Category: ",
        "Memo: ",
        "Transfer Account: ",
        "Splits:",
        "  1. Food |  | -5",
        "  2. Home | rent | -5",
    ]
    assert "Splits:" not in no_splits
    assert non_mapping == "42"


class RowWithDict:
    """Excel-row-like object whose ``to_dict`` returns the sheet columns."""

    def to_dict(self) -> dict[str, object]:
        """Return the row columns.

        Returns:
            dict[str, object]: A partial set of sheet columns.
        """
        return {"Date": "2025-01-02", "Amount": -3, "Item": None}


def test_fmt_excel_row_formats_fields() -> None:
    """Rows render the five sheet columns; a non-mapping row renders as text."""
    # Arrange
    mapping_row: dict[str, object] = {
        "Date": "2025-01-03",
        "Canonical MECE Category": "Food",
        "Categorization Rationale": "lunch",
    }

    # Act
    from_object = helpers.fmt_excel_row(RowWithDict())
    from_mapping = helpers.fmt_excel_row(mapping_row)
    from_other = helpers.fmt_excel_row(7)

    # Assert
    assert from_object.splitlines() == [
        "Date: 2025-01-02",
        "Amount: -3",
        "Item: ",
        "Canonical MECE Category: ",
        "Categorization Rationale: ",
    ]
    assert from_mapping.splitlines()[3:] == [
        "Canonical MECE Category: Food",
        "Categorization Rationale: lunch",
    ]
    assert from_other == "7"


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"", ""),
        ("héllo".encode(), "héllo"),
        (b"\x00" * 20 + b"abc", None),
        (bytes(range(128, 200)), None),
        (b"\x01a" * 10, "愁" * 10),
        (b"\x01\x02abcdefghi", None),
    ],
    ids=[
        "empty",
        "utf-8",
        "nul-heavy-binary",
        "low-printable-binary",
        "control-heavy-utf-16le",
        "odd-length-control-heavy",
    ],
)
def test_decode_best_effort_variants(data: bytes, expected: str | None) -> None:
    """Binary data returns None; control-heavy decodings fall through to the next encoding."""
    # Arrange / Act
    result = helpers.decode_best_effort(data)

    # Assert
    assert result == expected
