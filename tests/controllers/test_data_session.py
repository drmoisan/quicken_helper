"""Unit tests for quicken_helper.controllers.data_session.DataSession.

The QIF loader, the Excel reader namespace, and the group mapper are replaced
on the data_session module with recorders, so no test reads a file.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest

from quicken_helper.controllers import data_session as data_session_module
from quicken_helper.controllers.data_session import DataSession
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.data_model.excel import (
    ExcelRow,
    ExcelTransaction,
    ExcelTxnGroup,
)
from quicken_helper.data_model.interfaces import ITransaction

QIF_PATH = Path("data") / "sample.qif"
OTHER_QIF_PATH = Path("data") / "other.qif"
EXCEL_PATH = Path("data") / "sample.xlsx"
OTHER_EXCEL_PATH = Path("data") / "other.xlsx"


class QifLoaderRecorder:
    """Stand-in for load_transactions_with_stats that records each call.

    Attributes:
        calls: (path, encoding) pairs in call order.
        txns: transactions returned by every call; a fresh list copy each time.
        stats: statistics object returned by every call.
        error: exception raised instead of returning, when set.
    """

    def __init__(
        self, txns: list[ITransaction], error: Exception | None = None
    ) -> None:
        """Store the canned result and an optional error to raise."""
        self.calls: list[tuple[Path, str]] = []
        self.txns = txns
        self.stats = ParseStats(lines_read=7, transactions_parsed=len(txns))
        self.error = error

    def __call__(
        self, path: Path, encoding: str = "utf-8"
    ) -> tuple[list[ITransaction], ParseStats]:
        """Record the call, then raise the configured error or return the canned result."""
        self.calls.append((path, encoding))
        if self.error is not None:
            raise self.error
        return list(self.txns), self.stats


class ExcelRecorder:
    """Stand-in for the match_excel namespace and the group mapper.

    Attributes:
        calls: ordered (name, argument) records of every reader and mapper call.
        rows: rows returned by load_excel_rows.
        groups: groups returned by group_excel_rows.
        error: exception raised by load_excel_rows, when set.
    """

    def __init__(
        self, groups: list[ExcelTxnGroup], error: Exception | None = None
    ) -> None:
        """Store canned rows and groups and an optional reader error."""
        self.calls: list[tuple[str, object]] = []
        self.rows = [cast("ExcelRow", object()), cast("ExcelRow", object())]
        self.groups = groups
        self.error = error

    def load_excel_rows(self, path: Path) -> list[ExcelRow]:
        """Record the read request and return the canned rows or raise."""
        self.calls.append(("load_excel_rows", path))
        if self.error is not None:
            raise self.error
        return self.rows

    def group_excel_rows(self, rows: list[ExcelRow]) -> list[ExcelTxnGroup]:
        """Record the grouping request and return the canned groups."""
        self.calls.append(("group_excel_rows", rows))
        return self.groups

    def map_group(self, group: ExcelTxnGroup) -> ExcelTransaction:
        """Record the mapping request and return a transaction tagged with the group."""
        self.calls.append(("map_group", group))
        return cast("ExcelTransaction", SimpleNamespace(source=group))


def _txns(count: int) -> list[ITransaction]:
    """Return ``count`` distinct placeholder transactions."""
    # Build distinct sentinel objects so identity comparisons are meaningful.
    return [cast("ITransaction", object()) for _ in range(count)]


def _install_qif(monkeypatch: pytest.MonkeyPatch, recorder: QifLoaderRecorder) -> None:
    """Patch the QIF loader at its data_session import location."""
    monkeypatch.setattr(data_session_module, "load_transactions_with_stats", recorder)


def _install_excel(monkeypatch: pytest.MonkeyPatch, recorder: ExcelRecorder) -> None:
    """Patch the Excel reader namespace and the mapper at their data_session import locations."""
    namespace = SimpleNamespace(
        load_excel_rows=recorder.load_excel_rows,
        group_excel_rows=recorder.group_excel_rows,
    )
    monkeypatch.setattr(data_session_module, "mex", namespace)
    monkeypatch.setattr(
        data_session_module, "map_group_to_excel_txn", recorder.map_group
    )


# --------------------------
# load_qif
# --------------------------


def test_load_qif_parses_path_and_records_transactions_and_stats(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A str path is coerced to Path, encoding is forwarded, and state is recorded."""
    txns = _txns(2)
    recorder = QifLoaderRecorder(txns)
    _install_qif(monkeypatch, recorder)
    session = DataSession()

    result = session.load_qif(cast("Path", str(QIF_PATH)), encoding="cp1252")

    assert recorder.calls == [
        (QIF_PATH, "cp1252")
    ], "loader must get a Path and the encoding"
    assert isinstance(recorder.calls[0][0], Path), "str path must be coerced to Path"
    assert result == txns, "loaded transactions must be returned"
    assert session.qif_txns is result, "returned list must be the stored list"
    assert session.qif_path == QIF_PATH
    assert session.qif_stats is recorder.stats


def test_load_qif_reuses_cache_for_same_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """A second load of the same path returns the cached list without reloading."""
    recorder = QifLoaderRecorder(_txns(1))
    _install_qif(monkeypatch, recorder)
    session = DataSession()
    first = session.load_qif(QIF_PATH)

    second = session.load_qif(QIF_PATH)

    assert len(recorder.calls) == 1, "loader must run once for the same path"
    assert second is first, "cached list must be returned"


def test_load_qif_reloads_for_different_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """Loading a different path calls the loader again and records the new path."""
    recorder = QifLoaderRecorder(_txns(1))
    _install_qif(monkeypatch, recorder)
    session = DataSession()
    session.load_qif(QIF_PATH)

    session.load_qif(OTHER_QIF_PATH)

    # Project the recorded calls to their paths to check the load order.
    assert [path for path, _ in recorder.calls] == [QIF_PATH, OTHER_QIF_PATH]
    assert session.qif_path == OTHER_QIF_PATH


def test_load_qif_reloads_when_cached_list_is_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An empty cached list for the same path does not count as a cache hit."""
    recorder = QifLoaderRecorder([])
    _install_qif(monkeypatch, recorder)
    session = DataSession()
    session.load_qif(QIF_PATH)

    result = session.load_qif(QIF_PATH)

    assert len(recorder.calls) == 2, "empty cache must trigger a reload"
    assert result == []


def test_load_qif_propagates_loader_error_and_keeps_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An OSError from the loader propagates and the session state stays unset."""
    recorder = QifLoaderRecorder([], error=OSError("unreadable"))
    _install_qif(monkeypatch, recorder)
    session = DataSession()

    with pytest.raises(OSError, match="unreadable"):
        session.load_qif(QIF_PATH)

    assert session.qif_path is None, "path must not be recorded after a failure"
    assert session.qif_txns == []
    assert session.qif_stats is None


# --------------------------
# load_excel
# --------------------------


def test_load_excel_maps_each_group_and_records_rows_groups_and_txns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Rows are grouped, each group is mapped in order, and all three lists are stored."""
    groups = [cast("ExcelTxnGroup", object()), cast("ExcelTxnGroup", object())]
    recorder = ExcelRecorder(groups)
    _install_excel(monkeypatch, recorder)
    session = DataSession()

    result = session.load_excel(cast("Path", str(EXCEL_PATH)))

    assert recorder.calls == [
        ("load_excel_rows", EXCEL_PATH),
        ("group_excel_rows", recorder.rows),
        ("map_group", groups[0]),
        ("map_group", groups[1]),
    ], "reader, grouper, then one map call per group in order"
    # Each mapped transaction carries the group it was built from.
    assert [cast("SimpleNamespace", txn).source for txn in result] == groups
    assert session.excel_path == EXCEL_PATH
    assert session.excel_rows is recorder.rows
    assert session.excel_groups is groups
    assert session.excel_txns is result


def test_load_excel_reuses_cache_for_same_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """A second load of the same workbook returns the cached transactions."""
    recorder = ExcelRecorder([cast("ExcelTxnGroup", object())])
    _install_excel(monkeypatch, recorder)
    session = DataSession()
    first = session.load_excel(EXCEL_PATH)

    second = session.load_excel(EXCEL_PATH)

    # Keep only the workbook reads from the ordered call log.
    reads = [arg for name, arg in recorder.calls if name == "load_excel_rows"]
    assert reads == [EXCEL_PATH], "reader must run once for the same path"
    assert second is first


def test_load_excel_reloads_for_different_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """Loading a different workbook reads it and records the new path."""
    recorder = ExcelRecorder([cast("ExcelTxnGroup", object())])
    _install_excel(monkeypatch, recorder)
    session = DataSession()
    session.load_excel(EXCEL_PATH)

    session.load_excel(OTHER_EXCEL_PATH)

    # Keep only the workbook reads from the ordered call log.
    reads = [arg for name, arg in recorder.calls if name == "load_excel_rows"]
    assert reads == [EXCEL_PATH, OTHER_EXCEL_PATH]
    assert session.excel_path == OTHER_EXCEL_PATH


def test_load_excel_propagates_reader_error_and_keeps_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A reader error propagates, nothing is grouped, and the state stays unset."""
    recorder = ExcelRecorder([], error=ValueError("bad sheet"))
    _install_excel(monkeypatch, recorder)
    session = DataSession()

    with pytest.raises(ValueError, match="bad sheet"):
        session.load_excel(EXCEL_PATH)

    assert recorder.calls == [("load_excel_rows", EXCEL_PATH)]
    assert session.excel_path is None
    assert session.excel_rows == []
    assert session.excel_groups == []
    assert session.excel_txns == []
