"""Unit tests for the action handlers of quicken_helper.gui_viewers.merge_tab.MergeTab.

The tab module is imported through ``headless_tk`` so no display is used. The
match session, the Excel helpers (``mex``), ``write_qif``, the category popout,
and ``Path.exists`` are replaced with recorders, so no file is read or written.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from headless_tk import (
    FileDialogStub,
    MessageBoxRecorder,
    TextStub,
    import_with_headless_tk,
)

from quicken_helper.controllers.io_service import ParseStats

MODULE_NAME = "quicken_helper.gui_viewers.merge_tab"
QIF_IN = Path("in") / "bank.qif"
XLSX = Path("in") / "sheet.xlsx"
QIF_OUT = Path("out") / "bank_updated.qif"


def _txn(day: int, amount: str, payee: str) -> SimpleNamespace:
    """Return a transaction-like record with the attributes the tab displays."""
    return SimpleNamespace(
        id=f"T{day}", date=date(2024, 1, day), amount=Decimal(amount), payee=payee
    )


class MatchSessionStub:
    """Recording stand-in for MatchSession.

    Attributes:
        bank_txns, excel_txns: the transactions given at construction.
        pairs, unmatched_bank, unmatched_excel: lists the tab displays.
        calls: (method, keyword arguments) records in call order.
        auto_match_error: raised by ``auto_match`` when set.
    """

    def __init__(self, bank_txns: list[object], excel_txns: list[object]) -> None:
        """Store both sides; every transaction starts unmatched."""
        self.bank_txns = bank_txns
        self.excel_txns = excel_txns
        self.pairs: list[tuple[object, object]] = []
        self.unmatched_bank = list(bank_txns)
        self.unmatched_excel = list(excel_txns)
        self.calls: list[tuple[str, dict[str, object]]] = []
        self.auto_match_error: Exception | None = None

    def auto_match(self) -> None:
        """Record the call, or raise the configured error."""
        self.calls.append(("auto_match", {}))
        if self.auto_match_error is not None:
            raise self.auto_match_error

    def manual_unmatch(
        self, bank_index: int | None = None, excel_index: int | None = None
    ) -> None:
        """Record the indices of an unmatch request."""
        self.calls.append(
            ("manual_unmatch", {"bank_index": bank_index, "excel_index": excel_index})
        )


class Recorder:
    """Records calls of patched module functions as (name, args, kwargs)."""

    def __init__(self) -> None:
        """Start with an empty call list."""
        self.calls: list[tuple[str, tuple[object, ...], dict[str, object]]] = []

    def record(
        self, name: str, result: object = None, error: Exception | None = None
    ) -> Callable[..., object]:
        """Return a function that records its call under ``name`` and returns ``result``."""

        def function(*args: object, **kwargs: object) -> object:
            """Record the call, then raise ``error`` or return ``result``."""
            self.calls.append((name, args, kwargs))
            if error is not None:
                raise error
            return result

        return function


@pytest.fixture
def merge_module(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Return merge_tab imported against the headless tkinter stubs."""
    module = import_with_headless_tk(monkeypatch, MODULE_NAME, FileDialogStub())
    monkeypatch.setattr(module, "MatchSession", MatchSessionStub)
    return module


# Any: the tab class comes from a module executed against stub tkinter, so its
# type is not statically known; the tests drive its handlers dynamically.
def _make_tab(
    module: ModuleType, session: object = None
) -> tuple[Any, MessageBoxRecorder]:
    """Construct a MergeTab with a recording message box."""
    mb = MessageBoxRecorder()
    return module.MergeTab(None, mb, session=session), mb


def _patch_exists(monkeypatch: pytest.MonkeyPatch, existing: set[Path]) -> None:
    """Make Path.exists report True only for the given paths."""

    def exists(self: Path) -> bool:
        """Report whether this path is in the existing set."""
        return self in existing

    monkeypatch.setattr(Path, "exists", exists)


def _info(tab: Any) -> str:
    """Return the text of the tab's Info widget."""
    text: TextStub = tab.txt_info
    return text.content


# --------------------------
# Load
# --------------------------


def test_load_uses_session_cache_and_reports_counts_and_parse_warnings(
    merge_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Load reads both files through the session and reports counts and warnings."""
    bank = [_txn(1, "-5", "A"), _txn(2, "-6", "B")]
    excel = [_txn(1, "-5", "A")]
    stats = ParseStats(lines_read=12, transactions_parsed=2, transactions_skipped=1)
    stats.add_error("bad line 7")
    recorder = Recorder()
    session = SimpleNamespace(
        load_qif=recorder.record("load_qif", bank),
        load_excel=recorder.record("load_excel", excel),
        qif_stats=stats,
        excel_path=XLSX,
        excel_rows=["r1", "r2", "r3"],
    )
    _patch_exists(monkeypatch, {QIF_IN, XLSX})
    tab, mb = _make_tab(merge_module, session)
    tab.m_qif_in.set(f" {QIF_IN} ")
    tab.m_xlsx.set(str(XLSX))

    tab._m_load()

    assert recorder.calls == [
        ("load_qif", (QIF_IN,), {"encoding": "utf-8"}),
        ("load_excel", (XLSX,), {}),
    ], "both loads must go through the session"
    assert tab._merge_session.bank_txns == bank
    assert tab._merge_session.excel_txns == excel
    info = _info(tab)
    assert "Loaded 2 QIF transactions and 1 Excel groups" in info
    assert "(3 split rows)" in info
    assert "QIF parse: 2 txns, lines=12, skipped=1" in info
    assert "Warnings:\n- bad line 7" in info
    assert mb.calls == [], "no dialog expected on success"


def test_load_reports_loader_error_and_clears_session(
    merge_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A loader error is shown and any previous match session is dropped."""
    session = SimpleNamespace(
        load_qif=Recorder().record("load_qif", error=OSError("cannot read QIF"))
    )
    _patch_exists(monkeypatch, {QIF_IN, XLSX})
    tab, mb = _make_tab(merge_module, session)
    tab._merge_session = MatchSessionStub([], [])
    tab.m_qif_in.set(str(QIF_IN))
    tab.m_xlsx.set(str(XLSX))

    tab._m_load()

    assert mb.calls == [("showerror", "Error", "cannot read QIF")]
    assert tab._merge_session is None, "a failed load must clear the session"


def test_load_qif_transactions_direct_path_falls_back_to_protocol_loader(
    merge_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without a session, a failing stats loader falls back to the protocol loader."""
    from quicken_helper.controllers import qif_loader

    recorder = Recorder()
    txns = [_txn(1, "1", "A"), _txn(2, "2", "B")]
    monkeypatch.setattr(
        qif_loader,
        "load_transactions_with_stats",
        recorder.record("with_stats", error=ValueError("parse failed")),
    )
    monkeypatch.setattr(
        merge_module, "load_transactions_protocol", recorder.record("protocol", txns)
    )
    tab, _ = _make_tab(merge_module)

    result = tab._load_qif_transactions(QIF_IN)

    assert result == txns
    assert [name for name, _, _ in recorder.calls] == ["with_stats", "protocol"]
    assert recorder.calls[1][1:] == ((QIF_IN,), {"encoding": "utf-8"})
    stats: ParseStats = tab._last_qif_stats
    assert (stats.lines_read, stats.transactions_parsed) == (2, 2)
    assert stats.transactions_skipped == 0


# --------------------------
# Auto-match
# --------------------------


def test_auto_match_requires_session(merge_module: ModuleType) -> None:
    """Auto-match without a loaded session shows an error."""
    tab, mb = _make_tab(merge_module)

    tab._m_auto_match()

    assert mb.calls == [
        ("showerror", "Error", "No session loaded. Click 'Load' first.")
    ]


def test_auto_match_reports_session_error(merge_module: ModuleType) -> None:
    """An error raised by the session's auto_match is shown."""
    tab, mb = _make_tab(merge_module)
    session = MatchSessionStub([], [])
    session.auto_match_error = RuntimeError("match failed")
    tab._merge_session = session

    tab._m_auto_match()

    assert session.calls == [("auto_match", {})]
    assert mb.calls == [("showerror", "Error", "match failed")]


# --------------------------
# Manual unmatch
# --------------------------


@pytest.mark.parametrize(
    ("select", "expected_call", "expected_info", "expected_dialogs"),
    [
        pytest.param(
            "unqif",
            {"bank_index": 0, "excel_index": None},
            "Unmatched QIF item.",
            [],
            id="unmatched-qif",
        ),
        pytest.param(
            "unx",
            {"bank_index": None, "excel_index": 0},
            "Unmatched Excel item.",
            [],
            id="unmatched-excel",
        ),
        pytest.param(
            "",
            None,
            "",
            [("showinfo", "Info", "Nothing selected to unmatch.")],
            id="nothing-selected",
        ),
        pytest.param("no-session", None, "", [], id="no-session"),
    ],
)
def test_manual_unmatch_routes_selection(
    merge_module: ModuleType,
    select: str,
    expected_call: dict[str, object] | None,
    expected_info: str,
    expected_dialogs: list[tuple[str, str, str]],
) -> None:
    """Unmatch uses whichever unmatched list has a selection, else reports nothing."""
    tab, mb = _make_tab(merge_module)
    session = MatchSessionStub([_txn(1, "1", "A")], [_txn(2, "2", "B")])
    # Routing table: a list name selects its first row; "no-session" leaves the
    # tab without a session; an empty string selects nothing.
    if select != "no-session":
        tab._merge_session = session
        tab._m_refresh_lists()
    if select == "unqif":
        tab.lbx_unqif.selection_set(0)
    elif select == "unx":
        tab.lbx_unx.selection_set(0)

    tab._m_manual_unmatch()

    expected_calls = (
        [] if expected_call is None else [("manual_unmatch", expected_call)]
    )
    assert session.calls == expected_calls
    assert _info(tab) == expected_info
    assert mb.calls == expected_dialogs


def test_manual_unmatch_pair_falls_back_to_session_pairs(
    merge_module: ModuleType,
) -> None:
    """When the sorted pair cache has no entry, the bank index comes from session pairs."""
    first, second = _txn(1, "1", "A"), _txn(2, "2", "B")
    excel = _txn(2, "2", "B")
    tab, _ = _make_tab(merge_module)
    session = MatchSessionStub([first, second], [excel])
    session.pairs = [(second, excel)]
    tab._merge_session = session
    tab._pairs_sorted = []
    tab.lbx_pairs.selection_set(0)

    tab._m_manual_unmatch()

    assert session.calls == [
        ("manual_unmatch", {"bank_index": 1, "excel_index": None})
    ], "bank index must be looked up in session.bank_txns"
    assert _info(tab) == "Unmatched selected pair."


# --------------------------
# Apply and save
# --------------------------


def _patch_writers(monkeypatch: pytest.MonkeyPatch, module: ModuleType) -> Recorder:
    """Replace write_qif and the mex helpers on the module with recorders."""
    recorder = Recorder()
    monkeypatch.setattr(module, "write_qif", recorder.record("write_qif"))
    namespace = SimpleNamespace(
        apply_excel_splits=recorder.record("apply_excel_splits"),
        build_matched_only_txns=recorder.record("build_matched_only_txns", ["matched"]),
    )
    monkeypatch.setattr(module, "mex", namespace)
    return recorder


def test_apply_and_save_requires_session(
    merge_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Apply-and-save without a session shows an error and writes nothing."""
    recorder = _patch_writers(monkeypatch, merge_module)
    tab, mb = _make_tab(merge_module)

    tab._m_apply_and_save()

    assert mb.calls == [
        ("showerror", "Error", "No session loaded. Click 'Load' first.")
    ]
    assert recorder.calls == []


def test_apply_and_save_declined_overwrite_writes_nothing(
    merge_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Declining the overwrite question stops before any update or write."""
    recorder = _patch_writers(monkeypatch, merge_module)
    _patch_exists(monkeypatch, {QIF_OUT})
    tab, mb = _make_tab(merge_module)
    mb.answer = False
    tab._merge_session = MatchSessionStub([], [])
    tab.m_qif_out.set(str(QIF_OUT))

    tab._m_apply_and_save()

    assert [kind for kind, _, _ in mb.calls] == ["askyesno"]
    assert str(QIF_OUT) in mb.calls[0][2], "question must name the output file"
    assert recorder.calls == [], "nothing may be applied or written"


def test_apply_and_save_writes_matched_only_transactions(
    merge_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With matched-only on, splits are applied and only matched items are written."""
    recorder = _patch_writers(monkeypatch, merge_module)
    _patch_exists(monkeypatch, set())
    tab, mb = _make_tab(merge_module)
    session = MatchSessionStub([_txn(1, "1", "A")], [])
    tab._merge_session = session
    tab.m_qif_out.set(str(QIF_OUT))
    tab.m_only_matched.set(True)

    tab._m_apply_and_save()

    assert recorder.calls == [
        ("apply_excel_splits", (session,), {"clear_top_category": True}),
        ("build_matched_only_txns", (session,), {}),
        ("write_qif", (["matched"], QIF_OUT), {}),
    ]
    assert _info(tab) == f"Updates applied. Wrote updated QIF:\n{QIF_OUT}"
    assert mb.calls == [("showinfo", "Done", f"Updated QIF written:\n{QIF_OUT}")]


def test_apply_and_save_reports_write_error(
    merge_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A write error is shown and no completion message follows."""
    _patch_writers(monkeypatch, merge_module)
    monkeypatch.setattr(
        merge_module, "write_qif", Recorder().record("w", error=OSError("disk full"))
    )
    _patch_exists(monkeypatch, set())
    tab, mb = _make_tab(merge_module)
    tab._merge_session = MatchSessionStub([_txn(1, "1", "A")], [])
    tab.m_qif_out.set(str(QIF_OUT))

    tab._m_apply_and_save()

    assert mb.calls == [("showerror", "Error", "disk full")]


# --------------------------
# Normalize payees and info fallback
# --------------------------


def test_normalize_payees_requires_session_and_delegates(
    merge_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without a session an error is shown; with one the popout is opened headless."""
    recorder = Recorder()
    monkeypatch.setattr(merge_module, "open_category_popout", recorder.record("popout"))
    tab, mb = _make_tab(merge_module)

    tab._m_normalize_payees()

    assert mb.calls == [("showerror", "Error", "Load data first.")]
    assert recorder.calls == []

    session = MatchSessionStub([], [])
    tab._merge_session = session
    tab.m_xlsx.set(f" {XLSX} ")

    tab._m_normalize_payees()

    assert recorder.calls == [
        ("popout", (tab, session, XLSX), {"mb": mb, "show_ui": False})
    ]


def test_info_falls_back_to_message_box_when_text_fails(
    merge_module: ModuleType,
) -> None:
    """If the Info widget cannot be updated, the message is shown in a dialog."""

    class _BrokenText:
        """Info widget stand-in whose edits fail."""

        def delete(self, index1: object, index2: object = None) -> None:
            """Fail as a destroyed widget would."""
            raise RuntimeError("widget destroyed")

    tab, mb = _make_tab(merge_module)
    tab.txt_info = _BrokenText()

    tab._m_info("status text")

    assert mb.calls == [("showinfo", "Info", "status text")]
