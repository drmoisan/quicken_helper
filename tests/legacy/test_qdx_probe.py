from __future__ import annotations

import binascii
import io
import zlib
from pathlib import Path
from typing import cast

import pytest

import quicken_helper.legacy.qdx_probe as qdx

# ------------------------------- small helpers --------------------------------


class _StubPath:
    """In-memory stand-in for a ``Path`` passed to the qdx_probe I/O boundaries.

    Responsibilities: serve configured content from ``open`` and record every
    ``open``, ``mkdir``, ``write_bytes``, and ``write_text`` call instead of touching
    the file system. When ``error`` is set, the three mutating methods raise it, so
    tests can prove that the boundary helpers propagate ``OSError``.

    Usage: build one per test and pass it as ``cast("Path", stub)``.

    Attributes:
        data: Bytes returned by ``open`` in binary mode.
        text: Text returned by ``open`` in text mode.
        error: Exception raised by ``mkdir``, ``write_bytes``, and ``write_text``.
        open_calls: ``(mode, encoding, errors)`` per ``open`` call.
        mkdir_calls: ``(parents, exist_ok)`` per ``mkdir`` call.
        bytes_writes: Data per ``write_bytes`` call.
        text_writes: ``(text, encoding)`` per ``write_text`` call.
    """

    def __init__(
        self, *, data: bytes = b"", text: str = "", error: OSError | None = None
    ) -> None:
        """Store the served content and the optional error; start empty records."""
        self.data = data
        self.text = text
        self.error = error
        self.open_calls: list[tuple[str, str | None, str | None]] = []
        self.mkdir_calls: list[tuple[bool, bool]] = []
        self.bytes_writes: list[bytes] = []
        self.text_writes: list[tuple[str, str | None]] = []

    def open(
        self, mode: str = "r", encoding: str | None = None, errors: str | None = None
    ) -> io.BytesIO | io.StringIO:
        """Record the open arguments and return the served content in memory."""
        self.open_calls.append((mode, encoding, errors))
        # Binary modes serve bytes; text modes serve str, as a real file would.
        if "b" in mode:
            return io.BytesIO(self.data)
        return io.StringIO(self.text)

    def mkdir(self, *, parents: bool = False, exist_ok: bool = False) -> None:
        """Record the mkdir arguments, or raise the configured error."""
        if self.error is not None:
            raise self.error
        self.mkdir_calls.append((parents, exist_ok))

    def write_bytes(self, data: bytes) -> int:
        """Record the written bytes, or raise the configured error."""
        if self.error is not None:
            raise self.error
        self.bytes_writes.append(data)
        return len(data)

    def write_text(self, text: str, encoding: str | None = None) -> int:
        """Record the written text and encoding, or raise the configured error."""
        if self.error is not None:
            raise self.error
        self.text_writes.append((text, encoding))
        return len(text)

    def exists(self) -> bool:
        """Report the stubbed file as present, so run_probe takes its QIF branch."""
        return True


class _ProbeIoRecorder:
    """In-memory replacement for the qdx_probe output boundaries used by run_probe.

    Each test patches ``qdx.ensure_dir``, ``qdx.write_bytes``, and ``qdx.write_text``
    with the bound methods of one recorder, so ``run_probe`` writes nothing to disk.

    Attributes:
        dirs: Directories passed to ``ensure_dir``, in call order.
        files: Content written per path (bytes for artifacts, str for the report).
        log: ``(kind, path)`` per call, in call order, where kind is ``"dir"``,
            ``"bytes"``, or ``"text"``.
    """

    def __init__(self) -> None:
        """Start with no recorded directories, files, or calls."""
        self.dirs: list[Path] = []
        self.files: dict[Path, bytes | str] = {}
        self.log: list[tuple[str, Path]] = []

    def ensure_dir(self, path: Path) -> None:
        """Record a directory creation request."""
        self.dirs.append(path)
        self.log.append(("dir", path))

    def write_bytes(self, path: Path, data: bytes) -> None:
        """Record an artifact write."""
        self.files[path] = data
        self.log.append(("bytes", path))

    def write_text(self, path: Path, text: str) -> None:
        """Record a report write."""
        self.files[path] = text
        self.log.append(("text", path))


# -------------------------------- read_bytes ----------------------------------


def test_read_bytes_reads_exact_file_bytes() -> None:
    """read_bytes: returns the identical bytes of the file (binary-safe), opened
    in binary mode."""
    data = b"\x00\x01ABC\xff"
    stub = _StubPath(data=data)
    assert qdx.read_bytes(cast("Path", stub)) == data
    assert stub.open_calls == [("rb", None, None)]


# ------------------------- ensure_dir / write helpers --------------------------


def test_ensure_dir_creates_directory_with_parents_and_exist_ok() -> None:
    """ensure_dir: calls mkdir with parents=True and exist_ok=True."""
    stub = _StubPath()
    qdx.ensure_dir(cast("Path", stub))
    assert stub.mkdir_calls == [(True, True)]


def test_ensure_dir_propagates_os_error() -> None:
    """ensure_dir: an OSError raised by mkdir propagates unchanged."""
    stub = _StubPath(error=PermissionError("denied"))
    with pytest.raises(OSError, match="denied"):
        qdx.ensure_dir(cast("Path", stub))


def test_write_bytes_writes_data_to_path() -> None:
    """write_bytes: writes the given bytes to the path exactly once."""
    stub = _StubPath()
    qdx.write_bytes(cast("Path", stub), b"\x00blob\xff")
    assert stub.bytes_writes == [b"\x00blob\xff"]


def test_write_bytes_writes_empty_bytes() -> None:
    """write_bytes: empty data is written as an empty payload."""
    stub = _StubPath()
    qdx.write_bytes(cast("Path", stub), b"")
    assert stub.bytes_writes == [b""]


def test_write_bytes_propagates_os_error() -> None:
    """write_bytes: an OSError raised by the path propagates unchanged."""
    stub = _StubPath(error=OSError("disk full"))
    with pytest.raises(OSError, match="disk full"):
        qdx.write_bytes(cast("Path", stub), b"data")
    assert stub.bytes_writes == []


def test_write_text_writes_utf8_text() -> None:
    """write_text: writes the text with encoding="utf-8"."""
    stub = _StubPath()
    qdx.write_text(cast("Path", stub), "report café")
    assert stub.text_writes == [("report café", "utf-8")]


def test_write_text_writes_empty_text() -> None:
    """write_text: empty text is written with encoding="utf-8"."""
    stub = _StubPath()
    qdx.write_text(cast("Path", stub), "")
    assert stub.text_writes == [("", "utf-8")]


def test_write_text_propagates_os_error() -> None:
    """write_text: an OSError raised by the path propagates unchanged."""
    stub = _StubPath(error=OSError("read-only"))
    with pytest.raises(OSError, match="read-only"):
        qdx.write_text(cast("Path", stub), "text")
    assert stub.text_writes == []


# --------------------------------- hex_head -----------------------------------


def test_hex_head_returns_lowercase_hex_of_prefix() -> None:
    """hex_head: formats the first N bytes as lowercase hex, length == 2*N."""
    data = b"\x00\x01\xab\xcd\xef"
    out = qdx.hex_head(data, length=4)
    assert out == binascii.hexlify(data[:4]).decode()
    assert out.islower() and len(out) == 8  # 2 hex chars per byte


# ---------------------------------- entropy -----------------------------------


def test_entropy_zero_stream_is_zero_and_uniform_0_255_is_eight_bits() -> None:
    """entropy: 0.0 bits/byte for constant stream; ~8.0 for a uniform 0..255 byte set."""
    assert qdx.entropy(b"\x00" * 256) == 0.0
    # A single pass of 0..255 should evaluate to 8.0 exactly in this implementation.
    assert qdx.entropy(bytes(range(256))) == pytest.approx(8.0, rel=0, abs=1e-9)  # type: ignore[misc]


# ------------------------------- string scans ---------------------------------


def test_iter_ascii_strings_emits_only_runs_of_len_at_least_MIN_STR() -> None:
    """iter_ascii_strings: emits only ASCII runs with length >= MIN_STR; shorter runs are ignored."""
    # runs: "short"(5) ignored, "longenough"(10) captured, "123456"(6) captured
    data = b"short\x00longenough\x00abc\x00123456\x00"
    outs = list(qdx.iter_ascii_strings(data))
    assert "longenough" in outs and "123456" in outs
    assert not any(s == "short" for s in outs)


def test_iter_utf16le_strings_extracts_readable_runs() -> None:
    """iter_utf16le_strings: decodes UTF-16LE runs and emits those >= MIN_STR characters."""
    s = "hello world"  # 11 chars >= default MIN_STR=6
    data = s.encode("utf-16le")
    outs = list(qdx.iter_utf16le_strings(data))
    assert s in outs


# ------------------------------- container sigs -------------------------------


def test_is_zip_and_is_gzip_detect_headers() -> None:
    """is_zip/is_gzip: detect PK.. (ZIP) and 1F 8B 08.. (GZIP) magic headers; random bytes are False."""
    assert qdx.is_zip(b"PK\x03\x04more")
    assert qdx.is_gzip(b"\x1f\x8b\x08rest")
    assert not qdx.is_zip(b"NOZIP")
    assert not qdx.is_gzip(b"NOZIP")


# ------------------------------ zlib detection --------------------------------


def test_find_zlib_streams_and_try_decompress_at_roundtrip() -> None:
    """find_zlib_streams/try_decompress_at: finds zlib header offsets and decompresses successfully.
    Invalid offsets return None from try_decompress_at.
    """
    payload = b"HEAD" + zlib.compress(b"spam" * 8) + b"TAIL"
    offs = qdx.find_zlib_streams(payload)
    assert offs and offs[0] == 4  # immediately after "HEAD"
    # Valid offset decompresses
    out = qdx.try_decompress_at(payload, offs[0])
    assert out is not None and out.startswith(b"spam")
    # Invalid offset yields None
    assert qdx.try_decompress_at(payload, 1) is None


# -------------------------------- preview_text --------------------------------


def test_preview_text_truncates_and_falls_back_to_latin1() -> None:
    """preview_text: decodes as UTF-8 with ignore; falls back to latin-1; trims; truncates with ellipsis."""
    # Force latin-1 fallback (\xff) and length > maxlen to trigger ellipsis.
    blob = b"\xff" + b"x" * 100
    view = qdx.preview_text(blob, maxlen=20)
    ellipsis = " …"  # space + ellipsis, used by preview_text on truncation
    assert len(view) <= 20 + len(ellipsis) and view.endswith(ellipsis)


# -------------------------------- QIF counter ---------------------------------


def test_count_qif_transactions_counts_caret_lines() -> None:
    """count_qif_transactions: counts lines that are exactly '^' as transactions,
    reading the file as UTF-8 text with errors ignored."""
    stub = _StubPath(text="!Type:Bank\n^\n^\n^\n")
    assert qdx.count_qif_transactions(cast("Path", stub)) == 3
    assert stub.open_calls == [("r", "utf-8", "ignore")]


# ------------------------------- run_probe (I/O) -------------------------------


def test_run_probe_returns_report_and_no_artifacts_when_out_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """run_probe: on a zlib-only blob, returns a report as a string and no artifacts when out=None.
    The report includes container info, zlib candidate preview, and QIF comparison;
    no directory is created and nothing is written.
    """
    recorder = _ProbeIoRecorder()
    monkeypatch.setattr(qdx, "ensure_dir", recorder.ensure_dir)
    monkeypatch.setattr(qdx, "write_bytes", recorder.write_bytes)
    monkeypatch.setattr(qdx, "write_text", recorder.write_text)
    qdx_stub = _StubPath(data=zlib.compress(b"<xml>hello</xml> moretext"))
    qif_stub = _StubPath(text="!Type:Bank\nD01/01'25\n^\nD01/02'25\n^\n")

    report, _artifacts = qdx.run_probe(
        cast("Path", qdx_stub), qif=cast("Path", qif_stub), out=None
    )
    assert isinstance(report, str) and _artifacts == []
    assert recorder.log == [], "out=None must create no directory and write nothing"
    # Robust substring checks (don’t rely on exact formatting):
    assert "# QDX Probe" in report
    assert "Container" in report or "Container:" in report
    assert "zlib candidates" in report
    assert "preview: <xml>hello</xml> moretext" in report
    assert (
        "transactions by '^' lines: 2" in report
    )  # explicit standalone line for easy asserting


def test_run_probe_writes_txt_and_artifacts_when_out_is_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """run_probe: when 'out' is a .txt path, writes the report to that path and saves artifacts
    (e.g., decompressed zlib_* blobs) into the same directory; returns artifact paths.
    The directory is created first, artifacts are written in returned order, and the
    report is written last.
    """
    recorder = _ProbeIoRecorder()
    monkeypatch.setattr(qdx, "ensure_dir", recorder.ensure_dir)
    monkeypatch.setattr(qdx, "write_bytes", recorder.write_bytes)
    monkeypatch.setattr(qdx, "write_text", recorder.write_text)
    comp = zlib.compress(b"DECOMP" + b"X" * 50)
    qdx_stub = _StubPath(data=b"HEAD" + comp + b"TAIL")
    qif_stub = _StubPath(text="^\n^\n^\n")
    out_txt = Path("probe_out") / "probe.txt"

    report, artifacts = qdx.run_probe(
        cast("Path", qdx_stub), qif=cast("Path", qif_stub), out=out_txt
    )
    assert recorder.dirs == [out_txt.parent]
    assert recorder.files[out_txt] == report
    # At least one decompressed blob should be saved, each through write_bytes.
    assert artifacts and all(
        isinstance(recorder.files.get(p), bytes) for p in artifacts
    )
    # The known offset after "HEAD" is 4; many implementations name like zlib_00000004.bin
    assert any("00000004" in p.name for p in artifacts)
    expected_log = (
        [("dir", out_txt.parent)]
        + [("bytes", p) for p in artifacts]
        + [("text", out_txt)]
    )
    assert recorder.log == expected_log


def test_run_probe_writes_txt_inside_dir_when_out_is_directory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """run_probe: when 'out' is a directory, writes 'qdx_probe_report.txt' inside it and saves artifacts there."""
    recorder = _ProbeIoRecorder()
    monkeypatch.setattr(qdx, "ensure_dir", recorder.ensure_dir)
    monkeypatch.setattr(qdx, "write_bytes", recorder.write_bytes)
    monkeypatch.setattr(qdx, "write_text", recorder.write_text)
    out_dir = Path("probe_out") / "outdir"
    qdx_stub = _StubPath(data=zlib.compress(b"abc" * 10))
    report, _artifacts = qdx.run_probe(cast("Path", qdx_stub), qif=None, out=out_dir)

    report_file = out_dir / "qdx_probe_report.txt"
    assert out_dir in recorder.dirs
    written = recorder.files.get(report_file)
    assert isinstance(written, str) and len(written) > 0
    # Even if artifacts may be empty for tiny inputs, the report should exist and be non-empty.
    assert isinstance(report, str) and len(report) > 0
