"""Tests for ``quicken_helper.controllers.transaction_filters``.

Covers date parsing and range filtering, the local and module payee filters, and
the multi-query combiner. A call-counting stub asserts that the writer filter
runs once per query. All data is in memory.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pytest

from quicken_helper.controllers import transaction_filters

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
    result = transaction_filters.parse_date_maybe(text)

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
    result = transaction_filters.filter_date_range(txns, start, end)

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
    result = transaction_filters.local_filter_by_payee(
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
    result = transaction_filters.apply_multi_payee_filters(
        txns, queries, combine=combine
    )

    # Assert
    assert payees(result) == expected


def test_apply_multi_payee_filters_local_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without ``filter_by_payee`` on the writer module, the local filter is used."""
    # Arrange
    monkeypatch.delattr(transaction_filters.mod, "filter_by_payee")
    txns = list(PAYEE_TXNS)

    # Act
    result = transaction_filters.apply_multi_payee_filters(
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
    monkeypatch.setattr(transaction_filters, "mod", counter)
    txns = list(PAYEE_TXNS)

    # Act
    result = transaction_filters.apply_multi_payee_filters(
        txns, ["coffee", "tea"], combine="any"
    )

    # Assert
    assert counter.calls == ["coffee", "tea"]
    assert payees(result) == ["Coffee Shop", "coffee house", "Tea Shop"]
