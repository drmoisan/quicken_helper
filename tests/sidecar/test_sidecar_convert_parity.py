"""Differential test of ``convert.run`` against ``run_conversion_pipeline``.

The same inline QIF text and the same request run once through the sidecar
dispatcher (production ``SidecarServices`` defaults, inline task runner) and
once through ``run_conversion_pipeline`` directly; the written texts must be
equal. A negative control alters the date range of the sidecar request and
expects different text. I/O seams, as in
``tests/gui_viewers/test_convert_tab_pipeline_parity.py``:
``qif_loader.open_for_read`` serves the QIF text and
``qif_writer._open_for_write`` stores each written stream in memory under
``str(path)``; ``SidecarServices.path_exists`` is a fake.
"""

from __future__ import annotations

import io
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from sidecar_harness import RecordingWriter, finished_of

from quicken_helper.controllers import conversion_pipeline, qif_loader
from quicken_helper.controllers.conversion_pipeline import ConversionRequest
from quicken_helper.controllers.task_runner import InlineExecutor, TaskRunner
from quicken_helper.legacy import qif_writer
from quicken_helper.sidecar.context import HandlerContext, SidecarServices, SidecarState
from quicken_helper.sidecar.dispatcher import Dispatcher
from quicken_helper.sidecar.framing import MessageWriter
from quicken_helper.sidecar.tasks import TaskManager

QIF_TEXT = (
    "!Account\nNChecking\nTBank\n^\n!Type:Bank\n"
    "D01/03/2024\nT-12.50\nPCoffee Grocer\nLFood\n^\n"
    "D01/10/2024\nT-45.00\nPGrocer Mart\nL--Split--\n"
    "SGroceries\nEfood\n$-30.00\nSHousehold\nEsupplies\n$-15.00\n^\n"
    "D01/15/2024\nT-30.00\nPGas Station\nLAuto\n^\n"
    "D02/20/2024\nT-60.00\nPGrocer Outlet\nLFood\n^\n"
)
FILTERS: dict[str, Any] = {"date_from": "2024-01-05", "date_to": "2024-02-15"}


class MemoryText(io.StringIO):
    """In-memory text stream whose ``close`` keeps the written text readable."""

    def close(self) -> None:
        """Ignore the close of the writer's ``with`` block so the text stays readable."""


@pytest.fixture
def store(monkeypatch: pytest.MonkeyPatch) -> dict[str, MemoryText]:
    """Route the QIF input and every writer output through memory; return the outputs."""
    written: dict[str, MemoryText] = {}

    def read_qif(path: Path, binary: bool = False, **kwargs: object) -> io.StringIO:
        """Return a new stream of the QIF text (the loader reads twice)."""
        return io.StringIO(QIF_TEXT)

    def open_for_write(
        path: Path, binary: bool = False, **kwargs: object
    ) -> MemoryText:
        """Store and return a new stream for ``path``; no directory is created."""
        written[str(path)] = MemoryText()
        return written[str(path)]

    monkeypatch.setattr(qif_loader, "open_for_read", read_qif)
    monkeypatch.setattr(qif_writer, "_open_for_write", open_for_write)
    return written


def run_sidecar(params: dict[str, Any]) -> RecordingWriter:
    """Send one ``convert.run`` with ``params`` through a dispatcher and return its sink."""
    sink = RecordingWriter()
    writer = MessageWriter(sink)
    services = SidecarServices(path_exists=lambda path: False)
    tasks = TaskManager(TaskRunner(InlineExecutor()), writer)
    dispatcher = Dispatcher(HandlerContext(SidecarState(), services, tasks), writer)
    dispatcher.dispatch_value(
        {"jsonrpc": "2.0", "id": 1, "method": "convert.run", "params": params}
    )
    return sink


@pytest.mark.parametrize(
    "options",
    [{"output_format": "qif"}, {"output_format": "csv", "csv_profile": "default"}],
    ids=["qif", "flat-csv"],
)
def test_convert_run_matches_pipeline_text(
    store: dict[str, MemoryText], options: dict[str, Any]
) -> None:
    """``convert.run`` writes the same text as ``run_conversion_pipeline`` for one request."""
    # Arrange
    request = ConversionRequest(
        input_path=Path("in.qif"), output_path=Path("direct.out"), **options, **FILTERS
    )
    params = {
        "input_path": "in.qif",
        "output_path": "sidecar.out",
        **options,
        **FILTERS,
    }

    # Act
    conversion_pipeline.run_conversion_pipeline(request)
    sink = run_sidecar(params)

    # Assert
    (finished,) = finished_of(sink)
    assert finished["outcome"] == "succeeded"
    direct = store[str(Path("direct.out"))].getvalue()
    assert direct != ""
    assert store[str(Path("sidecar.out"))].getvalue() == direct


def test_convert_run_negative_control_differs(store: dict[str, MemoryText]) -> None:
    """An altered date range in the sidecar request produces different text."""
    # Arrange
    request = ConversionRequest(
        input_path=Path("in.qif"),
        output_path=Path("direct.out"),
        output_format="qif",
        **FILTERS,
    )
    altered = replace(request, date_from="2024-01-01")
    params = {
        "input_path": "in.qif",
        "output_path": "sidecar.out",
        "output_format": "qif",
        "date_from": altered.date_from,
        "date_to": altered.date_to,
    }

    # Act
    conversion_pipeline.run_conversion_pipeline(request)
    run_sidecar(params)

    # Assert
    direct = store[str(Path("direct.out"))].getvalue()
    assert direct != ""
    assert store[str(Path("sidecar.out"))].getvalue() != direct
