"""Differential tests: ``ConvertTab.run_conversion`` against ``run_conversion_pipeline``.

The real ``ConvertTab`` runs headlessly through ``headless_tk``. Both paths read
the same inline QIF or QFX text and write into one in-memory store, and each case
asserts that the two written texts are equal. Input goes through the patched
``qif_loader.open_for_read`` and ``qfx_to_txns.open_for_read`` (with an
``ofxparse`` stub that forces the SGML fallback); output goes through the patched
``qif_writer._open_for_write`` and an in-memory ``Path.open`` for the profile
writers. ``Path.exists`` returns ``False`` and the fresh module's
``_is_existing_file`` returns ``True``, so no overwrite prompt appears and no
file is read or written. Negative controls alter one pipeline step and assert
that the texts then differ, which shows that the comparison detects a change.
"""

from __future__ import annotations

import io
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from headless_tk import (
    FileDialogStub,
    MessageBoxRecorder,
    WidgetStub,
    import_with_headless_tk,
)

from quicken_helper.controllers import conversion_pipeline as cp, qif_loader
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.controllers.pipeline import Pipeline, build_pipeline
from quicken_helper.legacy import qfx_to_txns, qif_writer
from quicken_helper.utilities.progress import CancellationToken

type Record = dict[str, Any]

MODULE_NAME = "quicken_helper.gui_viewers.convert_tab"
OUT_DIR = Path("out")

# Two accounts, seven transactions over January and February 2024, and one split
# transaction with two splits per account. "Coffee Grocer" matches both queries;
# the date bounds drop the 01/03 and 02/20 records, which the payee filter keeps;
# the payee filter drops "Gas Station" and "Book Store", which lie inside the bounds.
QIF_TEXT = (
    "!Account\nNChecking\nTBank\n^\n!Type:Bank\n"
    "D01/03/2024\nT-12.50\nPCoffee Grocer\nLFood\n^\n"
    "D01/10/2024\nT-45.00\nPGrocer Mart\nL--Split--\n"
    "SGroceries\nEfood\n$-30.00\nSHousehold\nEsupplies\n$-15.00\n^\n"
    "D01/15/2024\nT-30.00\nPGas Station\nLAuto\n^\n"
    "D01/20/2024\nT-8.00\nPCoffee Grocer\nLFood\n^\n"
    "!Account\nNCard\nTCCard\n^\n!Type:CCard\n"
    "D01/12/2024\nT-4.00\nPCoffee House\nLFood\n^\n"
    "D01/25/2024\nT-20.00\nPBook Store\nL--Split--\n"
    "SBooks\nEnovel\n$-15.00\nSFood\nEsnack\n$-5.00\n^\n"
    "D02/20/2024\nT-60.00\nPGrocer Outlet\nLFood\n^\n"
)
# Two STMTTRN blocks for the SGML fallback of parse_qfx.
QFX_TEXT = (
    "<OFX>\n<STMTTRN>\n<TRNAMT>-20.00\n<NAME>ACME INC\n<MEMO>Payment\n"
    "<DTPOSTED>20240115\n<CHECKNUM>123\n</STMTTRN>\n<STMTTRN>\n<TRNAMT>5.00\n"
    "<NAME>Refund\n<DTPOSTED>20240116\n</STMTTRN>\n</OFX>\n"
)
# Tk field text (with surrounding spaces in the date fields) and the request values.
TK_FILTERS = {"date_from": " 2024-01-05 ", "date_to": " 2024-02-15 "}
PAYEE_TEXT = "Grocer, Coffee"
REQUEST_FILTERS: dict[str, Any] = {
    "date_from": "2024-01-05",
    "date_to": "2024-02-15",
    "payee_queries": ("Grocer", "Coffee"),
}


@dataclass(frozen=True)
class ParityCase:
    """One matrix case: input file, ConvertTab emit and profile options, and filters.

    Attributes:
        input_name: Input file name; its suffix selects QIF or QFX parsing.
        emit: The ``ConvertTab`` emit value, ``"csv"`` or ``"data_model"``.
        profile: The CSV profile.
        explode: The ``explode_splits`` option.
        filtered: Whether the date and payee filters are set.
    """

    input_name: str
    emit: str
    profile: cp.CsvProfile
    explode: bool
    filtered: bool

    @property
    def input_path(self) -> Path:
        """Return the relative input path."""
        return Path("in") / self.input_name

    @property
    def extension(self) -> str:
        """Return the output extension: ``qif`` for QIF output, otherwise ``csv``."""
        return "qif" if self.emit == "data_model" else "csv"

    def request(self, output_path: Path) -> cp.ConversionRequest:
        """Return the request with the options mapped as the spec mapping table states."""
        filters = REQUEST_FILTERS if self.filtered else {}
        output_format = "qif" if self.emit == "data_model" else "csv"
        return cp.ConversionRequest(
            input_path=self.input_path,
            output_path=output_path,
            output_format=output_format,
            csv_profile=self.profile,
            explode_splits=self.explode,
            **filters,
        )


CASES: dict[str, ParityCase] = {
    "P-QIF-NF": ParityCase("bank.qif", "data_model", "default", True, False),
    "P-QIF-F": ParityCase("bank.qif", "data_model", "default", False, True),
    "P-WIN-NF": ParityCase("bank.qif", "csv", "quicken-windows", True, False),
    "P-WIN-F": ParityCase("bank.qif", "csv", "quicken-windows", False, True),
    "P-MAC-NF": ParityCase("bank.qif", "csv", "quicken-mac", False, False),
    "P-MAC-F": ParityCase("bank.qif", "csv", "quicken-mac", False, True),
    "P-EXP-NF": ParityCase("bank.qif", "csv", "default", True, False),
    "P-EXP-F": ParityCase("bank.qif", "csv", "default", True, True),
    "P-FLAT-NF": ParityCase("bank.qif", "csv", "default", False, False),
    "P-FLAT-F": ParityCase("bank.qif", "csv", "default", False, True),
    "P-QFX": ParityCase("bank.qfx", "csv", "default", False, False),
}


class MemoryText(io.StringIO):
    """In-memory text stream whose ``close`` keeps the written text readable."""

    def close(self) -> None:
        """Ignore the close of the writer's ``with`` block so the text stays readable."""


@dataclass
class ParityEnv:
    """The fresh convert_tab module and the store of written streams keyed by ``str(path)``."""

    module: ModuleType
    store: dict[str, MemoryText]

    def text(self, path: Path) -> str:
        """Return the text written to ``path``."""
        return self.store[str(path)].getvalue()


@pytest.fixture
def parity_env(monkeypatch: pytest.MonkeyPatch) -> ParityEnv:
    """Import convert_tab headless and route every input and output through memory."""
    module = import_with_headless_tk(monkeypatch, MODULE_NAME, FileDialogStub())

    def is_existing_file(path: Path) -> bool:
        """Report every input path as an existing file."""
        return True

    def exists(self: Path) -> bool:
        """Report that no path exists, so no overwrite prompt appears."""
        return False

    # The fresh module object is the one run_conversion reads its seams from.
    monkeypatch.setattr(module, "_is_existing_file", is_existing_file)
    monkeypatch.setattr(Path, "exists", exists)
    monkeypatch.setitem(sys.modules, "ofxparse", ModuleType("ofxparse"))
    store: dict[str, MemoryText] = {}

    def read_qif(path: Path, binary: bool = False, **kwargs: object) -> io.StringIO:
        """Return a new stream of the QIF text (the loader reads twice)."""
        return io.StringIO(QIF_TEXT)

    def read_qfx(path: Path, binary: bool = False, **kwargs: object) -> io.StringIO:
        """Return a new stream of the QFX text."""
        return io.StringIO(QFX_TEXT)

    def open_for_write(
        path: Path, binary: bool = False, **kwargs: object
    ) -> MemoryText:
        """Store and return a new stream for ``path``; no directory is created."""
        store[str(path)] = MemoryText()
        return store[str(path)]

    def path_open(
        self: Path, mode: str = "r", *args: object, **kwargs: object
    ) -> MemoryText:
        """Serve the profile writers' write mode from the store; refuse any other mode."""
        # Only the profile writers open through Path.open, and only to write.
        if mode != "w":
            raise AssertionError(f"unexpected Path.open mode {mode!r} for {self}")
        return open_for_write(self)

    monkeypatch.setattr(qif_loader, "open_for_read", read_qif)
    monkeypatch.setattr(qfx_to_txns, "open_for_read", read_qfx)
    monkeypatch.setattr(qif_writer, "_open_for_write", open_for_write)
    monkeypatch.setattr(Path, "open", path_open)
    return ParityEnv(module=module, store=store)


def run_tk(env: ParityEnv, case: ParityCase) -> tuple[str, MessageBoxRecorder]:
    """Run the real ``ConvertTab.run_conversion`` for ``case``; return its text and boxes."""
    boxes = MessageBoxRecorder()
    tab = env.module.ConvertTab(WidgetStub(), mb=boxes, session=None)
    output = OUT_DIR / f"tk.{case.extension}"
    tab.in_path.set(str(case.input_path))
    tab.out_path.set(str(output))
    tab.emit_var.set(case.emit)
    tab.csv_profile.set(case.profile)
    tab.explode_var.set(case.explode)
    # The filtered cases set both date fields and the payee text; the rest leave them empty.
    if case.filtered:
        tab.date_from.set(TK_FILTERS["date_from"])
        tab.date_to.set(TK_FILTERS["date_to"])
        tab.payees_text.insert("end", PAYEE_TEXT)
    tab.run_conversion()
    return env.text(output), boxes


def run_pipeline(
    env: ParityEnv,
    case: ParityCase,
    pipeline: Pipeline[cp.ConversionContext] | None = None,
) -> tuple[str, cp.ConversionContext]:
    """Run ``run_conversion_pipeline`` for ``case``; return its text and final context."""
    output = OUT_DIR / f"pipeline.{case.extension}"
    context = cp.run_conversion_pipeline(case.request(output), pipeline=pipeline)
    return env.text(output), context


@pytest.mark.parametrize("case_id", list(CASES))
def test_convert_tab_and_pipeline_write_equal_text(
    parity_env: ParityEnv, case_id: str
) -> None:
    """For each matrix case, the Tk flow and the pipeline write equal, non-empty text."""
    # Arrange
    case = CASES[case_id]
    # Act
    tk_text, boxes = run_tk(parity_env, case)
    pipeline_text, context = run_pipeline(parity_env, case)
    # Assert
    assert not [call for call in boxes.calls if call[0] == "showerror"], boxes.calls
    assert boxes.calls[-1][:2] == ("showinfo", "Done")
    assert tk_text != ""
    assert pipeline_text == tk_text
    # A filtered case must remove some records and keep some.
    if case.filtered:
        assert context.stats is not None
        assert 0 < len(context.transactions) < context.stats.transactions_parsed


def without_step(step_name: str) -> Pipeline[cp.ConversionContext]:
    """Return a pipeline over the default registry with ``step_name`` omitted."""
    # Keep every default step except the omitted one, in the default order.
    names = [name for name in cp.DEFAULT_CONVERSION_STEP_NAMES if name != step_name]
    return build_pipeline("control", names, cp.conversion_step_registry())


def assert_control_differs(
    env: ParityEnv, case_id: str, pipeline: Pipeline[cp.ConversionContext]
) -> None:
    """Assert that the altered pipeline writes text that differs from the Tk text."""
    case = CASES[case_id]
    tk_text, _ = run_tk(env, case)
    altered_text, _ = run_pipeline(env, case, pipeline)
    assert tk_text != ""
    assert altered_text != tk_text


def test_control_omitted_payee_filter_differs(parity_env: ParityEnv) -> None:
    """Without the payee filter step, the P-FLAT-F texts differ."""
    # Arrange
    pipeline = without_step("filter_payees")
    # Act / Assert
    assert_control_differs(parity_env, "P-FLAT-F", pipeline)


def test_control_omitted_date_filter_differs(parity_env: ParityEnv) -> None:
    """Without the date filter step, the P-FLAT-F texts differ."""
    # Arrange
    pipeline = without_step("filter_date_range")
    # Act / Assert
    assert_control_differs(parity_env, "P-FLAT-F", pipeline)


def test_control_wrong_writer_route_differs(parity_env: ParityEnv) -> None:
    """A writer that always writes flat CSV makes the P-EXP-NF texts differ."""

    # Arrange
    def flat_writer(records: list[Record], request: cp.ConversionRequest) -> None:
        """Write flat CSV regardless of the request's route."""
        qif_writer.write_csv_flat(records, request.output_path)

    pipeline = cp.default_conversion_pipeline(writer=flat_writer)
    # Act / Assert
    assert_control_differs(parity_env, "P-EXP-NF", pipeline)


def test_control_altered_loader_differs(parity_env: ParityEnv) -> None:
    """A loader that drops the last record makes the P-QIF-NF texts differ."""

    # Arrange
    def dropping_loader(
        path: Path, encoding: str, cancellation: CancellationToken | None
    ) -> tuple[list[Record], ParseStats]:
        """Load through the default loader and drop the last record."""
        records, stats = cp.load_conversion_transactions(path, encoding, cancellation)
        return records[:-1], stats

    pipeline = cp.default_conversion_pipeline(loader=dropping_loader)
    # Act / Assert
    assert_control_differs(parity_env, "P-QIF-NF", pipeline)
