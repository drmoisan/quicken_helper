"""Tests for ``quicken_helper.sidecar.handlers_probe``.

The handler is called through ``make_handler_context``, with ``run_probe`` and
``path_exists`` injected as fakes; the task runner is inline unless a test
needs a pending task. Covers the params (-32602), the synchronous missing-QDX
rejection (-32003 ``not_found``), the finished result and the command-line
derivation of the report locations, the error mapping, and cancellation before
and after the probe starts. One test runs the real ``run_probe`` over its
module-level I/O seam, replaced by an in-memory recorder, to show that an
existing output is replaced. No test reads or writes a file.
"""

from __future__ import annotations

import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest
from sidecar_harness import (
    QueuedExecutor,
    RecordingWriter,
    finished_of,
    make_handler_context,
)

from quicken_helper.legacy import qdx_probe
from quicken_helper.sidecar.context import HandlerContext, SidecarServices
from quicken_helper.sidecar.framing import JsonObject, RpcError
from quicken_helper.sidecar.handlers_probe import PROBE_HANDLERS, handle_probe_run
from quicken_helper.utilities.progress import OperationCancelledError

type ProbeCall = tuple[Path, Path | None, Path | None]
type RunProbe = Callable[[Path, Path | None, Path | None], tuple[str, list[Path]]]

REPORT = "# QDX Probe\nsynthetic report\n"


class ProbeRecorder:
    """Fake ``run_probe`` that records its arguments.

    Attributes:
        calls: ``(qdx, data_model, out)`` of every call, in order.
        artifacts: The artifact paths the fake returns.
        error: The exception the fake raises instead of returning, or ``None``.
        before: Called at the start of each run, after the call is recorded.
    """

    def __init__(
        self,
        artifacts: list[Path] | None = None,
        *,
        error: BaseException | None = None,
        before: Callable[[], None] = lambda: None,
    ) -> None:
        """Create a recorder returning ``REPORT`` and ``artifacts``."""
        self.calls: list[ProbeCall] = []
        self.artifacts = artifacts if artifacts is not None else []
        self.error = error
        self.before = before

    def run(
        self, qdx: Path, qif: Path | None, out: Path | None
    ) -> tuple[str, list[Path]]:
        """Record the call, run the hook, and return or raise as configured."""
        self.calls.append((qdx, qif, out))
        self.before()
        if self.error is not None:
            raise self.error
        return REPORT, self.artifacts


def probe_context(
    run_probe: RunProbe,
    *,
    exists: Callable[[Path], bool] = lambda path: True,
    executor: QueuedExecutor | None = None,
) -> tuple[HandlerContext, RecordingWriter]:
    """Return a handler context whose probe and path check are the given fakes."""
    return make_handler_context(
        SidecarServices(run_probe=run_probe, path_exists=exists), executor
    )


def run_to_finish(
    context: HandlerContext, sink: RecordingWriter, params: JsonObject
) -> JsonObject:
    """Call the handler, start its task, and return the only ``task.finished`` params."""
    deferred = handle_probe_run(context, params)
    deferred.start()
    finished = finished_of(sink)
    assert len(finished) == 1, finished
    return finished[0]


def test_probe_handler_table_names_probe_run() -> None:
    """The module's table maps ``probe.run`` to its handler."""
    assert PROBE_HANDLERS == {"probe.run": handle_probe_run}


def test_probe_run_returns_task_id_and_finishes() -> None:
    """An existing QDX starts a task that finishes ``succeeded`` once."""
    # Arrange
    recorder = ProbeRecorder()
    context, sink = probe_context(recorder.run)

    # Act
    deferred = handle_probe_run(context, {"qdx_path": "in.qdx"})
    deferred.start()

    # Assert
    assert deferred.result == {"task_id": "task-1"}
    finished = finished_of(sink)
    assert len(finished) == 1
    assert finished[0]["outcome"] == "succeeded"
    assert finished[0]["result"]["report_text"] == REPORT
    assert recorder.calls == [(Path("in.qdx"), None, None)]


@pytest.mark.parametrize(
    ("params", "param", "reason"),
    [
        ({"qdx_path": "in.qdx", "other": 1}, "other", "unknown param"),
        ({"out_path": "out"}, "qdx_path", "missing required param"),
        ({"qdx_path": 7}, "qdx_path", "must be a string"),
        (
            {"qdx_path": "in.qdx", "data_model_path": 7},
            "data_model_path",
            "must be a string",
        ),
        ({"qdx_path": "in.qdx", "out_path": False}, "out_path", "must be a string"),
    ],
    ids=["unknown_key", "missing_qdx", "integer_qdx", "integer_model", "bool_out"],
)
def test_probe_run_rejects_unknown_or_missing_param(
    params: JsonObject, param: str, reason: str
) -> None:
    """An unknown key, a missing ``qdx_path``, or a non-string value is -32602; no task."""
    # Arrange
    recorder = ProbeRecorder()
    context, sink = probe_context(recorder.run)

    # Act
    with pytest.raises(RpcError) as caught:
        handle_probe_run(context, params)

    # Assert
    assert caught.value.code == -32602
    assert caught.value.data == {"param": param, "reason": reason}
    assert recorder.calls == []
    assert not context.tasks.is_busy
    assert sink.messages == []


def test_probe_run_missing_qdx_is_32003_not_found() -> None:
    """A QDX path that does not exist is -32003 ``not_found`` and starts no task."""
    # Arrange
    recorder = ProbeRecorder()
    checked: list[Path] = []

    def exists(path: Path) -> bool:
        """Record the checked path and report it missing."""
        checked.append(path)
        return False

    context, sink = probe_context(recorder.run, exists=exists)

    # Act
    with pytest.raises(RpcError) as caught:
        handle_probe_run(context, {"qdx_path": "missing.qdx", "out_path": "out"})

    # Assert
    assert caught.value.code == -32003
    assert caught.value.data == {"path": "missing.qdx", "reason": "not_found"}
    assert checked == [Path("missing.qdx")]
    assert recorder.calls == []
    assert not context.tasks.is_busy
    assert sink.messages == []


def test_probe_run_passes_missing_data_model_through() -> None:
    """A data-model path that does not exist reaches ``run_probe`` unchanged."""
    # Arrange
    recorder = ProbeRecorder()
    context, sink = probe_context(
        recorder.run, exists=lambda path: path != Path("absent.qif")
    )

    # Act
    finished = run_to_finish(
        context, sink, {"qdx_path": "in.qdx", "data_model_path": "absent.qif"}
    )

    # Assert
    assert finished["outcome"] == "succeeded"
    assert recorder.calls == [(Path("in.qdx"), Path("absent.qif"), None)]


@pytest.mark.parametrize(
    ("out_path", "report_path", "artifacts_dir"),
    [
        ("out/report.txt", str(Path("out/report.txt")), str(Path("out"))),
        ("out/REPORT.TXT", str(Path("out/REPORT.TXT")), str(Path("out"))),
        (
            "out/dir",
            str(Path("out/dir") / "qdx_probe_report.txt"),
            str(Path("out/dir")),
        ),
        (None, None, None),
    ],
    ids=["txt", "upper_txt", "directory", "none"],
)
def test_probe_run_report_paths_follow_cli_derivation(
    out_path: str | None, report_path: str | None, artifacts_dir: str | None
) -> None:
    """``report_path`` and ``artifacts_dir`` follow the command-line derivation."""
    # Arrange
    recorder = ProbeRecorder()
    context, sink = probe_context(recorder.run)
    params: JsonObject = {"qdx_path": "in.qdx"}
    if out_path is not None:
        params["out_path"] = out_path

    # Act
    finished = run_to_finish(context, sink, params)

    # Assert
    assert finished["result"] == {
        "report_text": REPORT,
        "report_path": report_path,
        "artifacts_dir": artifacts_dir,
        "artifacts": [],
    }
    expected_out = Path(out_path) if out_path is not None else None
    assert recorder.calls == [(Path("in.qdx"), None, expected_out)]


@pytest.mark.parametrize(
    "artifacts",
    [[Path("out/zlib_00000004.bin"), Path("out/zlib_00000002.bin")], []],
    ids=["two", "none"],
)
def test_probe_run_artifacts_are_string_paths_in_order(artifacts: list[Path]) -> None:
    """``artifacts`` holds the ``str(Path(...))`` form of each written path, in order."""
    # Arrange
    recorder = ProbeRecorder(artifacts)
    context, sink = probe_context(recorder.run)

    # Act
    finished = run_to_finish(context, sink, {"qdx_path": "in.qdx", "out_path": "out"})

    # Assert
    # Compare with the platform string form of each returned path, in order.
    assert finished["result"]["artifacts"] == [str(path) for path in artifacts]


def test_probe_run_maps_os_error_to_32003() -> None:
    """An ``OSError`` raised by the probe finishes ``failed`` with -32003."""
    # Arrange
    recorder = ProbeRecorder(error=OSError("synthetic read failure"))
    context, sink = probe_context(recorder.run)

    # Act
    finished = run_to_finish(context, sink, {"qdx_path": "in.qdx"})

    # Assert
    assert finished["outcome"] == "failed"
    assert finished["error"] == {
        "code": -32003,
        "message": "io_error",
        "data": {"detail": "synthetic read failure"},
    }
    assert not context.tasks.is_busy


def test_probe_run_maps_bad_zip_to_32603() -> None:
    """A ``zipfile.BadZipFile`` raised by the probe finishes ``failed`` with -32603."""
    # Arrange
    recorder = ProbeRecorder(error=zipfile.BadZipFile("synthetic bad archive"))
    context, sink = probe_context(recorder.run)

    # Act
    finished = run_to_finish(context, sink, {"qdx_path": "in.qdx"})

    # Assert
    assert finished["outcome"] == "failed"
    assert finished["error"]["code"] == -32603
    assert finished["error"]["data"] == {"exception_type": "BadZipFile"}


def test_probe_run_cancel_before_start_is_cancelled() -> None:
    """A cancel received while the task is pending ends it ``cancelled``; no probe runs."""
    # Arrange
    recorder = ProbeRecorder()
    executor = QueuedExecutor()
    context, sink = probe_context(recorder.run, executor=executor)
    deferred = handle_probe_run(context, {"qdx_path": "in.qdx"})
    deferred.start()

    # Act
    context.tasks.cancel("task-1").start()
    ran = executor.run_next()

    # Assert
    assert ran is False
    finished = finished_of(sink)
    assert len(finished) == 1
    assert finished[0]["outcome"] == "cancelled"
    assert finished[0]["error"]["code"] == -32006
    assert recorder.calls == []


def test_probe_run_cancelled_token_stops_before_the_probe() -> None:
    """A task whose token is set when the operation starts ends ``cancelled``; no probe runs."""
    # Arrange
    recorder = ProbeRecorder()
    executor = QueuedExecutor()
    context, sink = probe_context(recorder.run, executor=executor)
    deferred = handle_probe_run(context, {"qdx_path": "in.qdx"})
    deferred.start()
    # Start the queued callable's future first, so the later cancel sets only
    # the token and the operation itself observes it.
    future, call = executor.queue.pop(0)
    assert future.set_running_or_notify_cancel()
    context.tasks.cancel("task-1").start()

    # Act
    with pytest.raises(OperationCancelledError) as caught:
        call()
    future.set_exception(caught.value)

    # Assert
    finished = finished_of(sink)
    assert len(finished) == 1
    assert finished[0]["outcome"] == "cancelled"
    assert recorder.calls == []


def test_probe_run_cancel_after_start_succeeds() -> None:
    """A cancel sent while the probe runs does not interrupt it; the task succeeds."""
    # Arrange
    holder: list[HandlerContext] = []

    def cancel_running_task() -> None:
        """Send ``task.cancel`` for the running task from inside the probe."""
        holder[0].tasks.cancel("task-1").start()

    recorder = ProbeRecorder(before=cancel_running_task)
    context, sink = probe_context(recorder.run)
    holder.append(context)

    # Act
    finished = run_to_finish(context, sink, {"qdx_path": "in.qdx"})

    # Assert
    assert finished["outcome"] == "succeeded"
    assert finished["result"]["report_text"] == REPORT
    assert recorder.calls == [(Path("in.qdx"), None, None)]


class ProbeIoRecorder:
    """In-memory replacement for the I/O seam of ``qdx_probe.run_probe``.

    Attributes:
        qdx_bytes: The bytes ``read_bytes`` returns for any path.
        dirs: Directories passed to ``ensure_dir``, in call order.
        files: Content per path (bytes for artifacts, text for the report).
    """

    def __init__(self, qdx_bytes: bytes, files: dict[Path, bytes | str]) -> None:
        """Start with the given input bytes and existing file map."""
        self.qdx_bytes = qdx_bytes
        self.dirs: list[Path] = []
        self.files = files

    def read_bytes(self, path: Path) -> bytes:
        """Return the synthetic QDX bytes."""
        return self.qdx_bytes

    def ensure_dir(self, path: Path) -> None:
        """Record a directory creation request."""
        self.dirs.append(path)

    def write_bytes(self, path: Path, data: bytes) -> None:
        """Record an artifact write."""
        self.files[path] = data

    def write_text(self, path: Path, text: str) -> None:
        """Record a report write."""
        self.files[path] = text


def test_probe_run_overwrites_existing_output(monkeypatch: pytest.MonkeyPatch) -> None:
    """An existing report at the output path is replaced, as the command line does."""
    # Arrange
    output = Path("out/report.txt")
    recorder = ProbeIoRecorder(b"synthetic qdx content", {output: "old report"})
    monkeypatch.setattr(qdx_probe, "read_bytes", recorder.read_bytes)
    monkeypatch.setattr(qdx_probe, "ensure_dir", recorder.ensure_dir)
    monkeypatch.setattr(qdx_probe, "write_bytes", recorder.write_bytes)
    monkeypatch.setattr(qdx_probe, "write_text", recorder.write_text)
    present = {Path("in.qdx"), output}
    context, sink = make_handler_context(
        SidecarServices(path_exists=lambda path: path in present)
    )

    # Act
    deferred = handle_probe_run(
        context, {"qdx_path": "in.qdx", "out_path": "out/report.txt"}
    )
    deferred.start()

    # Assert
    assert deferred.result == {"task_id": "task-1"}
    finished = finished_of(sink)
    assert len(finished) == 1
    assert finished[0]["outcome"] == "succeeded"
    report_text = finished[0]["result"]["report_text"]
    assert report_text.startswith("# QDX Probe")
    assert recorder.files[output] == report_text
    assert recorder.files[output] != "old report"
    assert recorder.dirs == [Path("out")]
