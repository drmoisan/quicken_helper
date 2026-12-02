"""Unit tests for the display helpers and previews of quicken_helper.gui_viewers.merge_tab.

The tab module is imported through ``headless_tk``, so the list and preview
widgets are in-memory stubs whose contents the tests read back.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from headless_tk import (
    FileDialogStub,
    ListboxStub,
    MessageBoxRecorder,
    TextStub,
    import_with_headless_tk,
)

from quicken_helper.data_model.interfaces import EnumClearedStatus

MODULE_NAME = "quicken_helper.gui_viewers.merge_tab"


def _txn(
    tid: str, day: int, amount: str, payee: str, splits: list[object] | None = None
) -> SimpleNamespace:
    """Return a transaction-like record with every attribute the previews read."""
    return SimpleNamespace(
        id=tid,
        date=date(2024, 1, day),
        amount=Decimal(amount),
        payee=payee,
        category=f"Cat-{tid}",
        memo=f"Memo-{tid}",
        splits=splits or [],
    )


class SessionStub:
    """Match-session stand-in with fixed lists and a recording nonmatch_reason.

    Attributes:
        bank_txns, excel_txns: index sources for the displayed rows.
        pairs, unmatched_bank, unmatched_excel: the rows the tab displays.
        reason_calls: bank indices passed to ``nonmatch_reason``.
    """

    def __init__(self) -> None:
        """Build one pair, one unmatched QIF row absent from bank_txns, and one Excel row."""
        self.bank_one = _txn("B1", 1, "-10", "Payee B1")
        self.bank_two = _txn("B2", 2, "-20", "Payee B2")
        self.excel_one = _txn(
            "E1", 1, "-10", "", [SimpleNamespace(memo="Item", category="Food")]
        )
        self.excel_two = _txn("E2", 3, "-30", "")
        self.bank_txns = [self.bank_one]
        self.excel_txns = [self.excel_one, self.excel_two]
        self.pairs = [(self.bank_one, self.excel_one)]
        self.unmatched_bank = [self.bank_two]
        self.unmatched_excel = [self.excel_two]
        self.reason_calls: list[int] = []

    def nonmatch_reason(self, bank_index: int) -> str:
        """Record the request and return a fixed explanation."""
        self.reason_calls.append(bank_index)
        return f"no candidate for bank row {bank_index}"


@pytest.fixture
def merge_module(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Return merge_tab imported against the headless tkinter stubs."""
    return import_with_headless_tk(monkeypatch, MODULE_NAME, FileDialogStub())


# Any: the tab class comes from a module executed against stub tkinter, so its
# type is not statically known; the tests drive its handlers dynamically.
def _make_tab(module: ModuleType) -> tuple[Any, MessageBoxRecorder]:
    """Construct a MergeTab with a recording message box and no data session."""
    mb = MessageBoxRecorder()
    return module.MergeTab(None, mb), mb


def _loaded_tab(module: ModuleType, previews: bool) -> tuple[Any, SessionStub]:
    """Return a tab whose lists are filled from a SessionStub."""
    tab, _ = _make_tab(module)
    session = SessionStub()
    tab.m_preview_var.set(previews)
    tab._merge_session = session
    tab._m_refresh_lists()
    return tab, session


# --------------------------
# Display adapters
# --------------------------


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(None, " ", id="none"),
        pytest.param("", " ", id="empty"),
        pytest.param("no", " ", id="no"),
        pytest.param("yes", "c", id="yes"),
        pytest.param("C", "c", id="c"),
        pytest.param("r", "R", id="r"),
        pytest.param("2", "R", id="two"),
        pytest.param(EnumClearedStatus.CLEARED, "c", id="enum-cleared"),
        pytest.param(EnumClearedStatus.RECONCILED, "R", id="enum-reconciled"),
        pytest.param(1, "c", id="object-without-name"),
        pytest.param("maybe", " ", id="unrecognized"),
    ],
)
def test_cleared_to_char_maps_values(
    merge_module: ModuleType, value: object, expected: str
) -> None:
    """Cleared-like values map to a blank, 'c', or 'R' display character."""
    result = merge_module.MergeTab._cleared_to_char(value)

    assert result == expected, f"unexpected character for {value!r}"


def test_txn_to_dict_formats_date_amount_category_tag_and_splits(
    merge_module: ModuleType,
) -> None:
    """The display dict formats the date, joins category and tag, and lists splits."""
    txn = SimpleNamespace(
        date=date(2024, 3, 5),
        amount=Decimal("-1.50"),
        payee="Shop",
        memo="Note",
        category="Food",
        tag="Trip",
        action_chk="101",
        cleared=EnumClearedStatus.CLEARED,
        splits=[SimpleNamespace(amount=Decimal("-1.50"), category="Food", memo=None)],
    )

    result = merge_module.MergeTab._txn_to_dict(txn)

    assert result == {
        "date": "03/05/2024",
        "amount": "-1.50",
        "payee": "Shop",
        "memo": "Note",
        "category": "Food/Trip",
        "checknum": "101",
        "cleared": "c",
        "splits": [{"amount": "-1.50", "category": "Food", "memo": ""}],
    }


def test_txn_to_dict_uses_tag_when_category_is_blank(merge_module: ModuleType) -> None:
    """A blank category shows the tag alone; missing optional fields use defaults."""
    txn = SimpleNamespace(
        date=date(2024, 12, 1), amount=Decimal("2"), category="", tag="Trip"
    )

    result = merge_module.MergeTab._txn_to_dict(txn)

    assert result["category"] == "Trip"
    assert (result["payee"], result["memo"], result["checknum"]) == ("", "", None)
    assert result["cleared"] == " ", "a missing cleared value displays blank"
    assert result["splits"] == []


# --------------------------
# List refresh and toggling
# --------------------------


def test_refresh_lists_seeds_previews_when_toggle_is_on(
    merge_module: ModuleType,
) -> None:
    """Refresh fills all three lists and seeds each preview from its first row."""
    tab, session = _loaded_tab(merge_module, previews=True)

    pairs: ListboxStub = tab.lbx_pairs
    unqif: ListboxStub = tab.lbx_unqif
    unx: ListboxStub = tab.lbx_unx
    assert pairs.items == [
        "2024-01-01 -10 — Payee B1  ↔  Excel[E1] 2024-01-01 -10 | 1 split(s)"
    ]
    assert unqif.items == ["2024-01-02 -20 — Payee B2"]
    assert unx.items == ["Excel[E2] 2024-01-03 -30 | 0 split(s)"]
    assert tab._unqif_sorted == [(-1, session.bank_two)], "absent bank row maps to -1"
    assert tab._unx_sorted == [(1, session.excel_two)]
    assert tab._pairs_sorted == [(0, 0, session.bank_one, session.excel_one)]
    prev_unqif: TextStub = tab.prev_unqif
    prev_unx: TextStub = tab.prev_unx
    prev_pairs: TextStub = tab.prev_pairs
    assert "Payee: Payee B2" in prev_unqif.content
    assert "Date: 2024-01-03" in prev_unx.content
    assert prev_pairs.content.startswith("[Excel]\n")
    assert "[QIF]\nDate: 2024-01-01" in prev_pairs.content


@pytest.mark.parametrize("show", [True, False], ids=["on", "off"])
def test_toggle_previews_shows_or_hides_preview_widgets(
    merge_module: ModuleType, show: bool
) -> None:
    """Toggling packs all three preview widgets when on and unpacks them when off."""
    tab, _ = _make_tab(merge_module)
    widgets: list[TextStub] = [tab.prev_unqif, tab.prev_pairs, tab.prev_unx]
    # Start from the opposite packing state so the toggle must change each widget.
    for widget in widgets:
        widget.packed = not show
    tab.m_preview_var.set(show)

    tab._m_toggle_previews()

    assert [w.packed for w in widgets] == [show, show, show]


# --------------------------
# Selection previews
# --------------------------


@pytest.mark.parametrize(
    ("which", "listbox", "preview", "expected"),
    [
        pytest.param("unqif", "lbx_unqif", "prev_unqif", "Payee: Payee B2", id="unqif"),
        pytest.param("unx", "lbx_unx", "prev_unx", "Date: 2024-01-03", id="unx"),
        pytest.param(
            "pairs", "lbx_pairs", "prev_pairs", "[QIF]\nDate: 2024-01-01", id="pairs"
        ),
    ],
)
def test_update_preview_renders_selected_row(
    merge_module: ModuleType, which: str, listbox: str, preview: str, expected: str
) -> None:
    """The preview of a list shows the formatted text of its selected row."""
    tab, _ = _loaded_tab(merge_module, previews=False)
    tab.m_preview_var.set(True)
    selected: ListboxStub = getattr(tab, listbox)
    selected.selection_set(0)

    tab._m_update_preview(which)

    target: TextStub = getattr(tab, preview)
    assert expected in target.content, f"{preview} must show the selected row"


def test_update_preview_clears_without_selection(merge_module: ModuleType) -> None:
    """With previews on and no selection the preview is cleared; with them off it is kept."""
    tab, _ = _loaded_tab(merge_module, previews=False)
    preview: TextStub = tab.prev_unqif
    preview.content = "stale"

    tab._m_update_preview("unqif")
    assert preview.content == "stale", "previews off must leave the widget unchanged"

    tab.m_preview_var.set(True)
    tab._m_update_preview("unqif")

    assert (
        preview.content == ""
    ), "previews on without a selection must clear the widget"


def test_update_preview_reports_error_in_info(merge_module: ModuleType) -> None:
    """A preview failure is reported in the Info widget."""
    tab, _ = _make_tab(merge_module)
    tab.m_preview_var.set(True)
    tab._unqif_sorted = []
    tab.lbx_unqif.selection_set(0)

    tab._m_update_preview("unqif")

    info: TextStub = tab.txt_info
    assert info.content == "Preview error: list index out of range"


def test_why_not_requires_selection_and_reports_reason(
    merge_module: ModuleType,
) -> None:
    """Why-not asks for a selection, then shows the session's explanation."""
    tab, session = _loaded_tab(merge_module, previews=False)
    mb: MessageBoxRecorder = tab.mb

    tab._m_why_not()

    assert mb.calls == [("showinfo", "Info", "Pick one unmatched QIF item to explain.")]
    assert session.reason_calls == []

    tab.lbx_unqif.selection_set(0)
    tab._m_why_not()

    assert session.reason_calls == [-1]
    info: TextStub = tab.txt_info
    assert info.content == "no candidate for bank row -1"
