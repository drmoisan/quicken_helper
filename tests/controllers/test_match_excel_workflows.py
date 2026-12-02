"""Workflow tests for ``quicken_helper.controllers.match_excel``.

The workbook reader ``read_excel_df`` and the QIF loader
``load_transactions_protocol`` are replaced on the ``match_excel`` module through
``monkeypatch``, so the workflows run on an in-memory ``pandas.DataFrame`` and an
in-memory transaction list. ``emit_qif_transactions`` is exercised with stub
objects only, never with ``QTransaction`` (known defect F4).
"""

from __future__ import annotations

import io
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pandas as pd
import pytest

from quicken_helper.controllers import match_excel
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.data_model.excel.excel_row import ExcelRow
from quicken_helper.data_model.excel.excel_txn_group import ExcelTxnGroup
from quicken_helper.data_model.interfaces import ISplit
from quicken_helper.data_model.q_wrapper import QSplit, QTransaction

if TYPE_CHECKING:
    from collections.abc import Sequence

    from quicken_helper.data_model.interfaces import ITransaction

TXN_DATE = date(2025, 1, 5)
COLUMNS = [
    "TxnID",
    "Date",
    "Amount",
    "Item",
    "Canonical MECE Category",
    "Categorization Rationale",
]


def make_frame(rows: list[list[object]]) -> pd.DataFrame:
    """Build a workbook frame with the required columns.

    Args:
        rows: Row values in ``COLUMNS`` order.

    Returns:
        pd.DataFrame: The in-memory sheet.
    """
    return pd.DataFrame(rows, columns=COLUMNS)


def make_bank_txn(amount: str = "-12.50", category: str = "Misc") -> QTransaction:
    """Build a bank transaction dated ``TXN_DATE`` with explicit empty splits.

    Args:
        amount: Transaction amount as text.
        category: Top-level category.

    Returns:
        QTransaction: The bank-side transaction.
    """
    splits: list[ISplit] = []
    return QTransaction(
        date=TXN_DATE,
        amount=Decimal(amount),
        payee="Store",
        category=category,
        splits=splits,
    )


class FrameReader:
    """Stand-in for ``read_excel_df`` that returns a fixed frame and records paths."""

    def __init__(self, frame: pd.DataFrame) -> None:
        """Store the frame to return.

        Args:
            frame: The frame returned on every call.
        """
        self.frame = frame
        self.paths: list[object] = []

    def __call__(self, path: object, **kwargs: object) -> pd.DataFrame:
        """Record the path and return the frame.

        Args:
            path: Workbook path.
            **kwargs: Reader options (ignored).

        Returns:
            pd.DataFrame: The configured frame.
        """
        self.paths.append(path)
        return self.frame


@pytest.fixture
def single_row_reader(monkeypatch: pytest.MonkeyPatch) -> FrameReader:
    """Install a reader returning one Excel row that matches ``make_bank_txn``.

    Args:
        monkeypatch: Pytest fixture that restores the reader afterwards.

    Returns:
        FrameReader: The installed reader.
    """
    frame = make_frame([["T1", "2025-01-05", "-12.50", "Store", "Food", "lunch"]])
    reader = FrameReader(frame)
    monkeypatch.setattr(match_excel, "read_excel_df", reader)
    return reader


def test_build_session_from_paths_builds_session(
    single_row_reader: FrameReader,
) -> None:
    """The workbook rows become the Excel side; bank transactions form the bank side."""
    # Arrange
    bank = [make_bank_txn()]

    # Act
    session = match_excel.build_session_from_paths(
        cast("list[ITransaction]", bank), Path("book.xlsx"), min_score_default=70
    )

    # Assert
    assert single_row_reader.paths == [Path("book.xlsx")]
    assert session.bank_txns == bank
    assert len(session.excel_txns) == 1
    assert session.excel_txns[0].amount == Decimal("-12.50")
    assert session.excel_txns[0].category == "Food"


@pytest.mark.parametrize(("auto_match", "expected_pairs"), [(True, 1), (False, 0)])
def test_run_excel_qif_merge_returns_session_and_counts(
    monkeypatch: pytest.MonkeyPatch,
    single_row_reader: FrameReader,
    auto_match: bool,
    expected_pairs: int,
) -> None:
    """The merge loads both inputs and auto-matches only when requested."""
    # Arrange
    bank = [make_bank_txn()]
    loader_calls: list[tuple[object, str]] = []

    def fake_loader(path: object, encoding: str = "utf-8") -> list[QTransaction]:
        """Record the call and return the in-memory bank list."""
        loader_calls.append((path, encoding))
        return bank

    monkeypatch.setattr(match_excel, "load_transactions_protocol", fake_loader)

    # Act
    pairs, unmatched_bank, unmatched_excel = match_excel.run_excel_qif_merge(
        Path("in.qif"), Path("book.xlsx"), encoding="cp1252", auto_match=auto_match
    )

    # Assert
    assert loader_calls == [(Path("in.qif"), "cp1252")]
    assert len(pairs) == expected_pairs
    assert len(unmatched_bank) == 1 - expected_pairs
    assert len(unmatched_excel) == 1 - expected_pairs
    assert single_row_reader.paths == [Path("book.xlsx")]


def test_load_excel_rows_parses_datetime_and_string_dates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``datetime``, ``date``, and text dates all become ``date`` values."""
    # Arrange
    frame = make_frame(
        [
            ["T1", datetime(2025, 1, 5, 9, 30), "-1", "A", "Food", ""],
            ["T2", date(2025, 1, 6), "-2", "B", "Home", ""],
            ["T3", "01/07/2025", "-3", "C", "Auto", "why"],
        ]
    )
    monkeypatch.setattr(match_excel, "read_excel_df", FrameReader(frame))

    # Act
    rows = match_excel.load_excel_rows(Path("book.xlsx"))

    # Assert
    # Reduce rows to the parsed fields for one comparison.
    summary = [(r.idx, r.txn_id, r.date, r.amount, r.rationale) for r in rows]
    assert summary == [
        (0, "T1", date(2025, 1, 5), Decimal("-1"), ""),
        (1, "T2", date(2025, 1, 6), Decimal("-2"), ""),
        (2, "T3", date(2025, 1, 7), Decimal("-3"), "why"),
    ]


def test_groups_to_excel_transactions_and_make_session() -> None:
    """Groups map to Excel transactions, and ``make_session`` places them on the Excel side."""
    # Arrange
    row = ExcelRow("G1", TXN_DATE, Decimal("-4"), "Food")
    group = ExcelTxnGroup(
        gid="G1", date=TXN_DATE, total_amount=Decimal("-4"), rows=(row,)
    )
    bank = [make_bank_txn("-4")]

    # Act
    txns = match_excel.groups_to_excel_transactions([group])
    session = match_excel.make_session(
        cast("list[ITransaction]", bank), [group], min_score_default=10
    )

    # Assert
    assert [t.amount for t in txns] == [Decimal("-4")]
    assert session.bank_txns == bank
    assert [t.category for t in session.excel_txns] == ["Food"]


def test_extract_excel_categories_missing_column(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A workbook without the requested column raises ``ValueError``."""
    # Arrange
    frame = pd.DataFrame({"Other": ["x"]})
    monkeypatch.setattr(match_excel, "read_excel_df", FrameReader(frame))

    # Act / Assert
    with pytest.raises(ValueError, match="missing 'Canonical MECE Category'"):
        match_excel.extract_excel_categories(Path("book.xlsx"))


@pytest.mark.parametrize("clear_top_category", [True, False])
@pytest.mark.parametrize("clone_splits", [True, False])
def test_apply_excel_splits_assigns_splits_and_clears_category(
    clear_top_category: bool, clone_splits: bool
) -> None:
    """Matched bank transactions receive the Excel splits; an Excel side without splits is skipped."""
    # Arrange
    excel_splits: list[ISplit] = [
        QSplit("Food", Decimal("-8")),
        QSplit("Home", Decimal("-4.50")),
    ]
    with_splits = QTransaction(
        date=TXN_DATE, amount=Decimal("-12.50"), splits=excel_splits
    )
    without_splits = QTransaction(date=TXN_DATE, amount=Decimal("-3"), splits=[])
    bank_a = make_bank_txn("-12.50", category="Misc")
    bank_b = make_bank_txn("-3", category="Keep")
    session = MatchSession([bank_a, bank_b], [with_splits, without_splits])
    session.manual_match(0, 0)
    session.manual_match(1, 1)

    # Act
    match_excel.apply_excel_splits(
        session, clear_top_category=clear_top_category, clone_splits=clone_splits
    )

    # Assert
    assert bank_a.splits == excel_splits
    assert bank_a.splits is not excel_splits
    assert bank_a.category == ("" if clear_top_category else "Misc")
    assert bank_b.splits == []
    assert bank_b.category == "Keep"


class OutEmitter:
    """Stub whose ``emit_qif`` writes a marker to the given stream."""

    def emit_qif(self, out: io.StringIO) -> None:
        """Write a marker line.

        Args:
            out: Destination stream.
        """
        out.write("emitted\n")


class TextEmitter:
    """Stub exposing only ``to_qif``, returning configured text."""

    def __init__(self, text: str) -> None:
        """Store the text returned by ``to_qif``.

        Args:
            text: QIF text to return.
        """
        self.text = text

    def to_qif(self) -> str:
        """Return the configured text.

        Returns:
            str: The stored text.
        """
        return self.text


class SilentObject:
    """Stub with no supported emitter."""


def test_emit_qif_transactions_dispatch() -> None:
    """Each stub is written through its emitter, and ``to_qif`` text gains a trailing newline."""
    # Arrange
    out = io.StringIO()
    stubs: list[object] = [OutEmitter(), TextEmitter("A"), TextEmitter("B\n")]

    # Act
    match_excel.emit_qif_transactions(cast("Sequence[ITransaction]", stubs), out)

    # Assert
    assert out.getvalue() == "emitted\nA\nB\n"


def test_emit_qif_transactions_rejects_object_without_emitter() -> None:
    """An object with neither emitter raises ``TypeError`` naming its type."""
    # Arrange
    out = io.StringIO()
    stubs: list[object] = [SilentObject()]

    # Act / Assert
    with pytest.raises(TypeError, match="SilentObject lacks a supported QIF emitter"):
        match_excel.emit_qif_transactions(cast("Sequence[ITransaction]", stubs), out)
    assert out.getvalue() == ""
