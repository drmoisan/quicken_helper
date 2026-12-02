# tests/gui_viewers/test_category_popout.py
"""
Tests for category_popout module.

Policy compliance:
- No filesystem I/O: All operations are stubbed
- Fast & deterministic: No external dependencies
"""
from __future__ import annotations

import sys
import types
from collections.abc import Generator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest

import quicken_helper.gui_viewers.category_popout as cp

if TYPE_CHECKING:
    from quicken_helper.controllers.match_session import MatchSession

# ---------- Stubs & fixtures ----------


@dataclass
class _FakeMB:
    calls: list[tuple[str, str, str]]

    def showinfo(self, title: str, message: str) -> None:
        self.calls.append(("showinfo", title, message))

    def showerror(self, title: str, message: str) -> None:
        self.calls.append(("showerror", title, message))


class _FakeSession:
    pass


@pytest.fixture(autouse=True)
def _install_mex_stub(  # type: ignore[reportUnusedFunction]
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[None]:
    """Install a stubbed controllers.merge_excel inside the module under test."""
    mex = types.ModuleType("quicken_helper.controllers.merge_excel")
    # Provide deterministic values for tests
    mex.build_matched_only_txns = lambda session: ["t1", "t2"]  # type: ignore[attr-defined,misc]
    mex.extract_qif_categories = lambda txns: {"A", "B"}  # type: ignore[attr-defined,misc]
    mex.extract_excel_categories = lambda p: {"B", "C"}  # type: ignore[attr-defined,misc]

    # Ensure parent package exists
    pkg = sys.modules.setdefault(
        "quicken_helper.controllers", types.ModuleType("quicken_helper.controllers")
    )
    pkg.__path__ = getattr(pkg, "__path__", [])  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "quicken_helper.controllers.merge_excel", mex)

    # Rebind in the loaded module (since cp imported mex at module import time)
    monkeypatch.setattr(cp, "mex", mex, raising=True)
    yield


# ---------- Tests ----------


def test_compute_category_sets_returns_expected_sets() -> None:
    """
    Verify compute_category_sets returns expected sets from stubbed operations.

    Tests category set computation without filesystem I/O. Follows unit-test-policy.md.
    """
    session = _FakeSession()  # type: ignore[arg-type]
    xlsx = Path("/mock/x.xlsx")  # Path doesn't need to exist - everything is stubbed

    q, x = cp.compute_category_sets(session, xlsx)  # type: ignore[arg-type]
    assert q == {"A", "B"}
    assert x == {"B", "C"}


def test_open_normalize_modal_calls_mb_and_returns_sets() -> None:
    """
    Verify open_normalize_modal calls message box and returns sets.

    Tests modal interaction without filesystem I/O. Follows unit-test-policy.md.
    """
    session = _FakeSession()  # type: ignore[arg-type]
    xlsx = Path("/mock/x.xlsx")  # Path doesn't need to exist - everything is stubbed
    mb = _FakeMB(calls=[])

    out = cp.open_normalize_modal(None, session, xlsx, mb=mb, show_ui=False)  # type: ignore[arg-type]
    assert out == ({"A", "B"}, {"B", "C"})
    assert any(c[0] == "showinfo" for c in mb.calls)


# ---------- Coercion of matched transactions ----------


class _Holder:
    """Attribute holder used to build transaction-like and split-like objects."""

    def __init__(self, **attributes: object) -> None:
        """Store the given attributes.

        Args:
            **attributes: Attribute names and values to expose.
        """
        self.__dict__.update(attributes)


class _RecordingMex:
    """Stand-in for the ``match_excel`` module used by ``compute_category_sets``.

    Returns the configured matched transactions and records the coerced
    dictionaries and the workbook path it receives.

    Attributes:
        matched: Transactions returned by ``build_matched_only_txns``.
        received_txns: Dictionaries passed to ``extract_qif_categories``.
        received_paths: Paths passed to ``extract_excel_categories``.
    """

    def __init__(self, matched: list[object]) -> None:
        """Store the matched transactions and start with empty records.

        Args:
            matched: Transactions returned for any session.
        """
        self.matched = matched
        self.received_txns: list[dict[str, object]] = []
        self.received_paths: list[Path] = []

    def build_matched_only_txns(self, session: object) -> list[object]:
        """Return the configured matched transactions."""
        return self.matched

    def extract_qif_categories(self, txns: list[dict[str, object]]) -> set[str]:
        """Record the coerced dictionaries and return their category values."""
        self.received_txns.extend(txns)
        # Collect the top-level category of each coerced dictionary.
        return {str(t.get("category", "")) for t in txns}

    def extract_excel_categories(self, path: Path) -> set[str] | None:
        """Record the workbook path and report no Excel categories."""
        self.received_paths.append(path)
        return None


class _DictReturning:
    """Transaction-like object whose ``to_dict`` returns a dictionary with a non-string key."""

    def to_dict(self) -> dict[object, object]:
        """Return the transaction fields.

        Returns:
            dict[object, object]: Fields with one integer key.
        """
        return {"category": "Home", 7: "seven"}


class _TextReturning:
    """Transaction-like object whose ``to_dict`` returns text, with category and splits attributes."""

    category = "Auto"
    splits = [_Holder(category="Fuel", memo="gas", amount="-20")]

    def to_dict(self) -> str:
        """Return a non-dictionary value.

        Returns:
            str: Text that the coercion must ignore.
        """
        return "not a dict"


@pytest.mark.parametrize(
    ("txn", "expected"),
    [
        ({"category": "Food", 1: "one"}, {"category": "Food", "1": "one"}),
        (_DictReturning(), {"category": "Home", "7": "seven"}),
        (
            _TextReturning(),
            {
                "category": "Auto",
                "splits": [{"category": "Fuel", "memo": "gas", "amount": "-20"}],
            },
        ),
        (_Holder(splits=None), {"category": "", "splits": []}),
    ],
    ids=["dict", "to-dict", "attributes", "bare-object"],
)
def test_compute_category_sets_coerces_dicts_to_dict_objects_and_splits(
    monkeypatch: pytest.MonkeyPatch, txn: object, expected: dict[str, object]
) -> None:
    """Matched transactions are coerced to string-keyed dictionaries before category extraction."""
    # Arrange
    recorder = _RecordingMex([txn])
    monkeypatch.setattr(cp, "mex", recorder)

    # Act
    qif_cats, excel_cats = cp.compute_category_sets(
        cast("MatchSession", _FakeSession()), "book.xlsx"
    )

    # Assert
    assert recorder.received_txns == [expected]
    assert recorder.received_paths == [Path("book.xlsx")]
    assert qif_cats == {expected["category"]}
    assert excel_cats == set()


def test_compute_category_sets_without_excel_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without the Excel controller module, the computation raises ``RuntimeError``."""
    # Arrange
    monkeypatch.setattr(cp, "mex", None)

    # Act / Assert
    with pytest.raises(RuntimeError, match="merge_excel module not available"):
        cp.compute_category_sets(cast("MatchSession", _FakeSession()), "book.xlsx")
