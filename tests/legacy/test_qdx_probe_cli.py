"""Edge and CLI tests for ``quicken_helper.legacy.qdx_probe``.

Covers the empty-input and trailing-run branches of the string scanners, raw DEFLATE
decompression, the ZIP and GZIP container reports, the 25-entry string sample limit,
and the ``main`` command-line wrapper. ``read_bytes`` and the output boundaries are
replaced on the module through ``monkeypatch``, so nothing touches the file system.
"""

from __future__ import annotations

import io
import sys
import zipfile
import zlib
from pathlib import Path

import pytest

import quicken_helper.legacy.qdx_probe as qdx


def install_bytes(monkeypatch: pytest.MonkeyPatch, data: bytes) -> None:
    """Make ``qdx.read_bytes`` return ``data`` for any path.

    Args:
        monkeypatch: Pytest fixture that restores the original function.
        data: Bytes returned as the probed file content.
    """

    def fake_read_bytes(path: Path) -> bytes:
        """Return the configured bytes instead of reading ``path``."""
        return data

    monkeypatch.setattr(qdx, "read_bytes", fake_read_bytes)


def section(report: str, heading: str) -> list[str]:
    """Return the item lines of one report section.

    Args:
        report: Full report text.
        heading: Section heading text, without the leading ``## ``.

    Returns:
        list[str]: Lines starting with ``  - `` between the heading and the next blank line.
    """
    body = report.split(f"## {heading}\n", 1)[1].split("\n\n", 1)[0]
    # Keep only the list items of the section body.
    return [line for line in body.splitlines() if line.startswith("  - ")]


def test_entropy_of_empty_bytes_is_zero() -> None:
    """Empty input has zero entropy."""
    # Arrange
    data = b""

    # Act
    result = qdx.entropy(data)

    # Assert
    assert result == 0.0


def test_iter_ascii_strings_yields_trailing_string() -> None:
    """A printable run at the end of the data is yielded; a short trailing run is not."""
    # Arrange
    long_tail = b"\x00abcdefgh"
    short_tail = b"\x00abcdefgh\x00abc"

    # Act
    long_result = list(qdx.iter_ascii_strings(long_tail))
    short_result = list(qdx.iter_ascii_strings(short_tail))

    # Assert
    assert long_result == ["abcdefgh"]
    assert short_result == ["abcdefgh"]


def test_iter_utf16le_strings_deduplicates() -> None:
    """A repeated UTF-16LE string is yielded once, both mid-data and at the end."""
    # Arrange
    data = "abcdefg\x00abcdefg\x00abcdefg".encode("utf-16le")

    # Act
    result = list(qdx.iter_utf16le_strings(data))

    # Assert
    assert result == ["abcdefg"]


def test_try_decompress_at_raw_deflate() -> None:
    """Raw DEFLATE data decompresses through the fallback; undecodable data returns None."""
    # Arrange
    payload = b"<ACCOUNT>Checking</ACCOUNT>"
    compressor = zlib.compressobj(wbits=-15)
    raw = compressor.compress(payload) + compressor.flush()

    # Act
    decoded = qdx.try_decompress_at(raw, 0)
    failed = qdx.try_decompress_at(b"\xff\xff\xff\xff", 0)

    # Assert
    assert decoded == payload
    assert failed is None


def test_run_probe_reads_zip_container(monkeypatch: pytest.MonkeyPatch) -> None:
    """ZIP members are listed, and a member with a recognized tag gets a preview line."""
    # Arrange
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("data.xml", "<ACCOUNT>Checking</ACCOUNT>")
        archive.writestr("empty.bin", "")
        archive.writestr("plain.txt", "nothing notable")
    install_bytes(monkeypatch, buffer.getvalue())

    # Act
    report, artifacts = qdx.run_probe(Path("file.qdx"))

    # Assert
    assert "## Container: ZIP\n" in report
    assert "  - 0: data.xml (27 bytes, comp=0)\n" in report
    assert "      preview: <ACCOUNT>Checking</ACCOUNT>\n" in report
    assert "  - 1: empty.bin (0 bytes, comp=0)\n" in report
    assert report.count("preview:") == 1
    assert artifacts == []


def test_run_probe_reports_gzip_header(monkeypatch: pytest.MonkeyPatch) -> None:
    """Data starting with the GZIP magic bytes is reported as a GZIP-like container."""
    # Arrange
    install_bytes(monkeypatch, b"\x1f\x8b\x08\x00payload")

    # Act
    report, _ = qdx.run_probe(Path("file.qdx"))

    # Assert
    assert "## Container: GZIP-like\n" in report
    assert "(no QIF provided)" in report


def test_run_probe_truncates_string_lists(monkeypatch: pytest.MonkeyPatch) -> None:
    """The ASCII and UTF-16LE samples each stop after 25 entries."""
    # Arrange
    # Build 30 distinct ASCII runs and 30 distinct UTF-16LE runs separated by NULs.
    ascii_part = b"\x00".join(f"string{i:02d}".encode() for i in range(30))
    wide_part = "\x00".join(f"wide{i:02d}ab" for i in range(30)).encode("utf-16le")
    install_bytes(monkeypatch, ascii_part + b"\x00\x00" + wide_part)

    # Act
    report, _ = qdx.run_probe(Path("file.qdx"))

    # Assert
    ascii_items = section(report, "ASCII strings (sample)")
    wide_items = section(report, "UTF-16LE strings (sample)")
    assert len(ascii_items) == 25
    assert ascii_items[0] == "  - string00"
    assert ascii_items[-1] == "  - string24"
    assert len(wide_items) == 25
    assert "  - wide00ab" in wide_items


@pytest.mark.parametrize(
    ("out_arg", "expected_lines"),
    [
        (None, ["REPORT"]),
        (
            "report.txt",
            [
                "Wrote report: report.txt",
                "Artifacts dir: .",
                "Saved 1 artifact(s).",
            ],
        ),
        (
            "outdir",
            [
                f"Wrote report: {Path('outdir') / 'qdx_probe_report.txt'}",
                "Artifacts dir: outdir",
                "Saved 1 artifact(s).",
            ],
        ),
    ],
    ids=["stdout", "txt-file", "directory"],
)
def test_main_runs_probe_and_prints_summary(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    out_arg: str | None,
    expected_lines: list[str],
) -> None:
    """``main`` passes the parsed arguments to ``run_probe`` and prints the matching summary."""
    # Arrange
    calls: list[tuple[Path, Path | None, Path | None]] = []

    def fake_run_probe(
        qdx_path: Path, qif: Path | None = None, out: Path | None = None
    ) -> tuple[str, list[Path]]:
        """Record the call and return a fixed report with one artifact."""
        calls.append((qdx_path, qif, out))
        return "REPORT", [Path("zlib_00000000.bin")]

    def fake_exists(self: Path) -> bool:
        """Report every path as present."""
        return True

    argv = ["qdx_probe", "--qdx", "file.qdx", "--data_model", "in.qif"]
    # Append the output option only for the cases that write a report.
    if out_arg is not None:
        argv += ["--out", out_arg]
    monkeypatch.setattr(sys, "argv", argv)
    monkeypatch.setattr(qdx.Path, "exists", fake_exists)
    monkeypatch.setattr(qdx, "run_probe", fake_run_probe)

    # Act
    qdx.main()

    # Assert
    expected_out = None if out_arg is None else Path(out_arg)
    assert calls == [(Path("file.qdx"), Path("in.qif"), expected_out)]
    assert capsys.readouterr().out.splitlines() == expected_lines


def test_main_reports_missing_input(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A missing QDX path prints an error to stderr and exits with status 2."""
    # Arrange
    probe_calls: list[Path] = []

    def fake_run_probe(
        qdx_path: Path, qif: Path | None = None, out: Path | None = None
    ) -> tuple[str, list[Path]]:
        """Record an unexpected call."""
        probe_calls.append(qdx_path)
        return "", []

    def fake_exists(self: Path) -> bool:
        """Report every path as missing."""
        return False

    monkeypatch.setattr(sys, "argv", ["qdx_probe", "--qdx", "missing.qdx"])
    monkeypatch.setattr(qdx.Path, "exists", fake_exists)
    monkeypatch.setattr(qdx, "run_probe", fake_run_probe)

    # Act
    with pytest.raises(SystemExit) as exc_info:
        qdx.main()

    # Assert
    assert exc_info.value.code == 2
    assert capsys.readouterr().err == "QDX not found: missing.qdx\n"
    assert probe_calls == []
