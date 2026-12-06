"""Parity of ``probe.run`` with ``quicken_helper.legacy.qdx_probe.run_probe``.

The same synthetic QDX bytes are probed twice: once through the dispatcher
(``probe.run`` with the default ``run_probe`` service) and once by calling
``run_probe`` directly. The ``report_text`` of the ``task.finished`` result
must equal the string that ``run_probe`` returns. A negative control serves a
modified report through the injected service and expects the comparison to
report a difference.

I/O seam: ``qdx_probe.read_bytes`` is replaced by a function that returns the
synthetic bytes, and ``out_path`` is omitted, so ``run_probe`` writes nothing;
``SidecarServices.path_exists`` is a fake. No file is read or written.
"""

from __future__ import annotations

import zlib
from pathlib import Path

import pytest
from sidecar_harness import finished_of, make_dispatch_harness

from quicken_helper.legacy import qdx_probe
from quicken_helper.sidecar.context import SidecarServices

# Synthetic QDX content: a short header, one zlib stream with XML-like text
# (so the report holds a decompression line and a preview), and a trailer.
QDX_BYTES = (
    b"SYNTHETIC-QDX-HEADER"
    + zlib.compress(b"<account>synthetic sample text</account>")
    + b"TRAILER-ASCII-STRING"
)
QDX_PATH = "in.qdx"


@pytest.fixture
def synthetic_qdx(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """Serve ``QDX_BYTES`` through the probe's ``read_bytes`` seam; return the paths read."""
    read: list[Path] = []

    def read_bytes(path: Path) -> bytes:
        """Record the requested path and return the synthetic bytes."""
        read.append(path)
        return QDX_BYTES

    monkeypatch.setattr(qdx_probe, "read_bytes", read_bytes)
    return read


def sidecar_report(services: SidecarServices) -> str:
    """Run ``probe.run`` through a dispatcher over ``services`` and return ``report_text``."""
    harness = make_dispatch_harness(services)
    answer = harness.send("probe.run", {"qdx_path": QDX_PATH})
    assert answer["result"] == {"task_id": "task-1"}
    finished = finished_of(harness.sink)
    assert len(finished) == 1, finished
    assert finished[0]["outcome"] == "succeeded", finished[0]
    result = finished[0]["result"]
    assert result["report_path"] is None
    assert result["artifacts_dir"] is None
    assert result["artifacts"] == []
    report = result["report_text"]
    assert isinstance(report, str)
    return report


def test_probe_run_report_equals_run_probe_text(synthetic_qdx: list[Path]) -> None:
    """The finished ``report_text`` equals the string ``run_probe`` returns."""
    # Arrange
    expected, artifacts = qdx_probe.run_probe(Path(QDX_PATH))

    # Act
    report = sidecar_report(SidecarServices(path_exists=lambda path: True))

    # Assert
    assert report == expected
    assert "decompressed at 0x" in expected
    assert "(no QIF provided)" in expected
    assert artifacts == []
    assert synthetic_qdx == [Path(QDX_PATH), Path(QDX_PATH)]


def test_probe_run_negative_control_detects_modified_report(
    synthetic_qdx: list[Path],
) -> None:
    """A service that returns a modified report fails the parity comparison."""
    # Arrange
    expected, _artifacts = qdx_probe.run_probe(Path(QDX_PATH))

    def modified_probe(
        qdx: Path, qif: Path | None, out: Path | None
    ) -> tuple[str, list[Path]]:
        """Return the real report with one added line."""
        report, artifacts = qdx_probe.run_probe(qdx, qif, out)
        return report + "modified line\n", artifacts

    # Act
    report = sidecar_report(
        SidecarServices(run_probe=modified_probe, path_exists=lambda path: True)
    )

    # Assert
    assert report != expected
    assert report == expected + "modified line\n"
