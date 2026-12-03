"""Date and payee filters over transaction dictionaries.

The functions select records by date range and by payee queries. They are pure:
each returns a new list and leaves its inputs unchanged. The payee filter
prefers ``quicken_helper.legacy.qif_writer.filter_by_payee`` when the writer
module provides it and otherwise uses ``local_filter_by_payee`` with the same
matching options.

The sole production consumer is ``quicken_helper.controllers.conversion_pipeline``,
which calls these functions through the module attribute so that a test can
replace a function on this module.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date, datetime
from typing import Any

# Project module is optional here; we use hasattr-guard in apply_multi_payee_filters
from quicken_helper.legacy import qif_writer as mod

# Records are the heterogeneous dictionaries the loaders, filters, and writers
# exchange; their values have no common static type, hence ``Any``.
TxnDict = dict[str, Any]
_DATE_FORMATS = ["%m/%d'%y", "%m/%d/%Y", "%Y-%m-%d"]

__all__ = [
    "parse_date_maybe",
    "filter_date_range",
    "local_filter_by_payee",
    "apply_multi_payee_filters",
]


def parse_date_maybe(s: str) -> datetime | None:
    """Parse a date string in one of the supported formats.

    The formats are tried in ``_DATE_FORMATS`` order. When none matches and the
    text holds a curly apostrophe or a backtick, both are replaced by a straight
    apostrophe and the formats are tried again.

    Args:
        s: The date text; ``None``-like or blank text yields ``None``.

    Returns:
        datetime | None: The parsed date, or ``None`` when no format matches.
    """
    s = (s or "").strip()
    if not s:
        return None
    # Try each supported format on the text as given.
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    s2 = s.replace("’", "'").replace("`", "'")
    # Retry only when the quote normalization changed the text.
    if s2 != s:
        # Try each supported format on the normalized text.
        for fmt in _DATE_FORMATS:
            try:
                return datetime.strptime(s2, fmt)
            except ValueError:
                continue
    return None


def filter_date_range(
    txns: Sequence[TxnDict], start_str: str, end_str: str
) -> list[TxnDict]:
    """Keep the transactions whose ``date`` lies within inclusive bounds.

    An empty or unparseable bound is ignored. When neither bound applies, every
    transaction is kept; otherwise a transaction without a parseable date is
    dropped.

    Args:
        txns: Transaction dictionaries with an optional ``date`` key.
        start_str: The inclusive start date text, or an empty string.
        end_str: The inclusive end date text, or an empty string.

    Returns:
        list[TxnDict]: The selected transactions, in input order.
    """

    def _d(s: str) -> date | None:
        """Return the calendar date of ``s``, or ``None`` when it does not parse.

        Args:
            s: The bound text.

        Returns:
            date | None: The parsed calendar date.
        """
        parsed = parse_date_maybe(s)
        return parsed.date() if parsed else None

    start = _d(start_str) if start_str else None
    end = _d(end_str) if end_str else None
    if not start and not end:
        return list(txns)
    out: list[TxnDict] = []
    # Keep each dated transaction that falls on or between the applicable bounds.
    for t in txns:
        d = parse_date_maybe(str(t.get("date", "")).strip())
        if not d:
            continue
        if start and d.date() < start:
            continue
        if end and d.date() > end:
            continue
        out.append(t)
    return out


def local_filter_by_payee(
    txns: Sequence[TxnDict],
    query: str,
    mode: str = "contains",
    case_sensitive: bool = False,
) -> list[TxnDict]:
    """Keep the transactions whose ``payee`` matches one query.

    Modes: ``contains``, ``exact``, ``startswith``, ``endswith``, ``glob``
    (``*`` and ``?`` wildcards, case-insensitive unless the query holds an
    upper-case letter or ``case_sensitive`` is set), and ``regex``. An unknown
    mode matches nothing.

    Args:
        txns: Transaction dictionaries with an optional ``payee`` key.
        query: The payee query.
        mode: The match mode.
        case_sensitive: Whether comparisons respect case.

    Returns:
        list[TxnDict]: The matching transactions, in input order.
    """
    query_cmp = (
        query if (mode in {"regex", "glob"} or case_sensitive) else query.lower()
    )
    out: list[TxnDict] = []
    # Test each transaction's payee against the query with the selected mode.
    for t in txns:
        payee_raw = str(t.get("payee", ""))
        payee_cmp = (
            payee_raw
            if (case_sensitive or mode in {"regex", "glob"})
            else payee_raw.lower()
        )
        match = False
        # Route by mode: the four string comparisons use the case-folded
        # values; glob and regex build a pattern over the raw payee.
        if mode == "contains":
            match = query_cmp in payee_cmp
        elif mode == "exact":
            match = payee_cmp == query_cmp
        elif mode == "startswith":
            match = payee_cmp.startswith(query_cmp)
        elif mode == "endswith":
            match = payee_cmp.endswith(query_cmp)
        elif mode == "glob":
            pattern = (
                "^" + re.escape(query).replace(r"\*", ".*").replace(r"\?", ".") + "$"
            )
            smart_case = case_sensitive or any(
                ch.isalpha() and ch.isupper() for ch in query
            )
            flags = 0 if smart_case else re.IGNORECASE
            match = re.search(pattern, payee_raw, flags) is not None
        elif mode == "regex":
            flags = 0 if case_sensitive else re.IGNORECASE
            match = re.search(query, payee_raw, flags) is not None
        if match:
            out.append(t)
    return out


def apply_multi_payee_filters(
    txns: Sequence[TxnDict],
    queries: Sequence[str],
    mode: str = "contains",
    case_sensitive: bool = False,
    combine: str = "any",
) -> list[TxnDict]:
    """Filter transactions by several payee queries.

    Blank queries are dropped; with no query left every transaction is kept.
    ``combine="any"`` returns the union of the per-query results in query order
    without duplicates (by object identity); any other value returns the
    transactions that match every query.

    Args:
        txns: Transaction dictionaries with an optional ``payee`` key.
        queries: The payee queries.
        mode: The match mode passed to each filter call.
        case_sensitive: Whether comparisons respect case.
        combine: ``"any"`` for the union, otherwise the intersection.

    Returns:
        list[TxnDict]: The selected transactions.
    """
    # Drop blank queries and strip the rest.
    queries = [q.strip() for q in queries if q and q.strip()]
    if not queries:
        return list(txns)

    def run_filter(tlist: Sequence[TxnDict], q: str) -> list[TxnDict]:
        """Filter transactions by one payee query.

        Args:
            tlist: Transactions to filter.
            q: The payee query.

        Returns:
            list[TxnDict]: The transactions of ``tlist`` that match ``q``, in
            ``tlist`` order.
        """
        tlist_materialized = list(tlist)
        # Prefer the legacy writer's filter when it exists; otherwise use the
        # local implementation with the same matching options.
        if hasattr(mod, "filter_by_payee"):
            # Call the legacy filter once per query and keep its result.
            matched = mod.filter_by_payee(
                tlist_materialized, q, mode=mode, case_sensitive=case_sensitive
            )
            # Keep the input order: select each input transaction found in the
            # stored match result.
            return [t for t in tlist_materialized if t in matched]
        return local_filter_by_payee(
            tlist_materialized, q, mode=mode, case_sensitive=case_sensitive
        )

    # "any" accumulates a de-duplicated union; any other value narrows the
    # working list query by query.
    if combine == "any":
        seen: set[int] = set()
        out: list[TxnDict] = []
        # Append each query's matches that were not already selected.
        for q in queries:
            subset = run_filter(txns, q)
            # Keep the first occurrence of each transaction object.
            for t in subset:
                tid = id(t)
                if tid not in seen:
                    seen.add(tid)
                    out.append(t)
        return out
    else:
        cur: list[TxnDict] = list(txns)
        # Narrow the working list by each query in turn.
        for q in queries:
            cur = run_filter(cur, q)
        return cur
