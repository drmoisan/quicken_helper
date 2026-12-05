"""Tests for ``quicken_helper.sidecar.__main__``.

``main`` runs over in-memory binary streams with ``sys.stderr`` replaced by an
in-memory text stream, so the tests read both the protocol stream and the
log stream. Tasks run on ``InlineExecutor`` or the harness ``QueuedExecutor``;
the entry-point test runs the real module through ``runpy`` with patched
process streams. No file, thread wait, socket, or subprocess is used.
"""

from __future__ import annotations

import ast
import io
import logging
import runpy
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from sidecar_harness import QueuedExecutor, RecordingWriter, input_stream, request_line

from quicken_helper.controllers import qif_loader
from quicken_helper.controllers.data_session import DataSession
from quicken_helper.controllers.task_runner import InlineExecutor, TaskRunner
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.sidecar import __main__ as entry
from quicken_helper.sidecar.context import SidecarServices
from quicken_helper.utilities import config_logging
from quicken_helper.utilities.progress import CancellationToken, ProgressReporter

QIF_TEXT = (
    "!Account\nNChecking\nTBank\n^\n!Type:Bank\n"
    "D01/03/2024\nT-12.50\nPCoffee Grocer\nLFood\n^\n"
)
PACKAGE_DIR = Path(entry.__file__).resolve().parent
DENIED_MODULES = {"socket", "http", "asyncio", "urllib", "ssl", "jsonschema"}
HANDSHAKE = request_line("system.handshake", {"protocol_version": "1.0"}, request_id=1)
SHUTDOWN = request_line("system.shutdown", request_id=99)


@pytest.fixture(autouse=True)
def clear_log_level(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove the level variable so each test starts from the default level."""
    monkeypatch.delenv(entry.LOG_LEVEL_ENV, raising=False)


class ConfigureLoggingRecorder:
    """Stand-in for ``configure_logging`` that records calls and writes no file.

    Attributes:
        events: Shared call log; each call appends ``"configure_logging"``.
    """

    def __init__(self, events: list[str]) -> None:
        """Record into ``events``."""
        self.events = events

    def __call__(self, **kwargs: object) -> Path:
        """Record the call and return a placeholder log path without any I/O."""
        self.events.append("configure_logging")
        return Path("app.log")


@pytest.fixture(autouse=True)
def replace_configure_logging(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace ``configure_logging`` so no test configures the root logger or a log file.

    Both the entry module attribute (used by ``main``) and the source module
    attribute (read when ``runpy`` re-executes the entry module) are replaced.
    """
    events: list[str] = []
    recorder = ConfigureLoggingRecorder(events)
    monkeypatch.setattr(entry, "configure_logging", recorder)
    monkeypatch.setattr(config_logging, "configure_logging", recorder)
    return events


def capture_stderr(monkeypatch: pytest.MonkeyPatch) -> io.StringIO:
    """Replace ``sys.stderr`` with an in-memory stream for the rest of the test.

    The replacement is made in the test body, because pytest's own capture
    resets ``sys.stderr`` between the setup and call phases.
    """
    stream = io.StringIO()
    monkeypatch.setattr(sys, "stderr", stream)
    return stream


def run_main(*lines: bytes, **kwargs: Any) -> tuple[int, RecordingWriter]:
    """Run ``main`` over ``lines`` with an inline runner unless one is given."""
    sink = RecordingWriter()
    kwargs.setdefault("runner", TaskRunner(InlineExecutor()))
    code = entry.main(stdin=input_stream(*lines), stdout=sink, **kwargs)
    return code, sink


class LevelProbe:
    """Fake ``load_qif`` that records the package logger level and can print.

    Attributes:
        levels: The effective level seen at each call.
        text: Printed to ``sys.stdout`` during the call when not empty.
    """

    def __init__(self, text: str = "") -> None:
        """Create the probe; ``text`` is printed during each call when set."""
        self.levels: list[int] = []
        self.text = text

    def __call__(
        self,
        session: DataSession,
        path: Path,
        encoding: str,
        progress: ProgressReporter,
        token: CancellationToken,
    ) -> list[ITransaction]:
        """Record the level, print the text if any, and load nothing."""
        self.levels.append(logging.getLogger(entry.PACKAGE_LOGGER).getEffectiveLevel())
        # Only a probe built with text simulates a stray print during handling.
        if self.text:
            print(self.text)
        return []


LOAD = request_line("session.load_qif", {"path": "a.qif"}, request_id=2)


def test_in_memory_session_handshake_load_shutdown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A handshake, a real QIF load, and a shutdown complete over the injected streams."""

    # Arrange
    def open_for_read(**kwargs: object) -> io.StringIO:
        """Return a new stream of the QIF text for each read."""
        return io.StringIO(QIF_TEXT)

    monkeypatch.setattr(qif_loader, "open_for_read", open_for_read)

    # Act
    code, sink = run_main(HANDSHAKE, LOAD, SHUTDOWN)

    # Assert
    assert code == 0
    assert all(m["jsonrpc"] == "2.0" for m in sink.messages)
    assert len(sink.raw) == len(sink.messages)
    finished = [m for m in sink.messages if m.get("method") == "task.finished"]
    assert finished[0]["params"]["result"]["transaction_count"] == 1
    assert sink.messages[-1] == {
        "jsonrpc": "2.0",
        "id": 99,
        "result": {"status": "shutting_down"},
    }
    assert sink.flush_count >= 1


def test_end_of_input_returns_zero_and_finishes_running_task() -> None:
    """At end of input the held task is cancelled and its ``task.finished`` is written."""
    # Arrange
    services = SidecarServices(load_qif=LevelProbe())

    # Act
    code, sink = run_main(LOAD, services=services, runner=TaskRunner(QueuedExecutor()))

    # Assert
    assert code == 0
    methods = [m.get("method", "response") for m in sink.messages]
    assert methods == ["response", "task.finished"]
    assert sink.messages[-1]["params"]["outcome"] == "cancelled"


def test_shutdown_cancels_running_task_before_exit() -> None:
    """After ``system.shutdown`` the held task finishes cancelled and later lines are not read."""
    # Arrange
    services = SidecarServices(load_qif=LevelProbe())
    after = request_line("system.ping", request_id=100)

    # Act
    code, sink = run_main(
        LOAD, SHUTDOWN, after, services=services, runner=TaskRunner(QueuedExecutor())
    )

    # Assert
    assert code == 0
    assert [m.get("id", m.get("method")) for m in sink.messages] == [
        2,
        99,
        "task.finished",
    ]
    assert sink.messages[-1]["params"]["error"]["code"] == -32006


def test_print_during_handling_reaches_stderr(monkeypatch: pytest.MonkeyPatch) -> None:
    """A ``print`` inside a handler goes to standard error, never to the protocol stream."""
    # Arrange
    stderr_stream = capture_stderr(monkeypatch)
    services = SidecarServices(load_qif=LevelProbe(text="stray output"))

    # Act
    code, sink = run_main(LOAD, SHUTDOWN, services=services)

    # Assert
    assert code == 0
    assert "stray output" in stderr_stream.getvalue()
    assert all(b"stray output" not in line for line in sink.raw)
    assert all(m["jsonrpc"] == "2.0" for m in sink.messages)


def test_logs_reach_stderr_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """Log records go to standard error; the protocol stream holds JSON-RPC only."""
    # Arrange
    stderr_stream = capture_stderr(monkeypatch)

    # Act
    code, sink = run_main(HANDSHAKE, SHUTDOWN)

    # Assert
    assert code == 0
    log_text = stderr_stream.getvalue()
    assert "Sidecar started (protocol 1.0)" in log_text
    assert "Sidecar stopped" in log_text
    assert all(b"Sidecar" not in line for line in sink.raw)


def test_end_of_input_is_logged(monkeypatch: pytest.MonkeyPatch) -> None:
    """Empty input ends the loop at once with exit code 0 and an INFO record."""
    # Arrange
    stderr_stream = capture_stderr(monkeypatch)

    # Act
    code, sink = run_main()

    # Assert
    assert code == 0
    assert sink.messages == []
    assert "End of input" in stderr_stream.getvalue()


def test_invalid_log_level_falls_back_to_info(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unknown level name falls back to INFO with a WARNING record."""
    # Arrange
    stderr_stream = capture_stderr(monkeypatch)
    monkeypatch.setenv(entry.LOG_LEVEL_ENV, "LOUD")
    probe = LevelProbe()

    # Act
    code, _ = run_main(LOAD, SHUTDOWN, services=SidecarServices(load_qif=probe))

    # Assert
    assert code == 0
    assert probe.levels == [logging.INFO]
    assert "WARNING" in stderr_stream.getvalue()
    assert "'LOUD'" in stderr_stream.getvalue()


@pytest.mark.parametrize(
    ("value", "expected"),
    [("DEBUG", logging.DEBUG), (None, logging.INFO)],
    ids=["debug", "unset"],
)
def test_valid_log_level_env_overrides_level(
    monkeypatch: pytest.MonkeyPatch, value: str | None, expected: int
) -> None:
    """The level variable sets the package level during handling; unset means INFO."""
    # Arrange
    if value is not None:
        monkeypatch.setenv(entry.LOG_LEVEL_ENV, value)
    probe = LevelProbe()

    # Act
    run_main(LOAD, SHUTDOWN, services=SidecarServices(load_qif=probe))

    # Assert
    assert probe.levels == [expected]


def test_main_restores_stdout_and_removes_handler() -> None:
    """After ``main`` returns, ``sys.stdout``, the handlers, and the level are as before."""
    # Arrange
    package_logger = logging.getLogger(entry.PACKAGE_LOGGER)
    stdout_before = sys.stdout
    handlers_before = list(package_logger.handlers)
    level_before = package_logger.level

    # Act
    run_main(HANDSHAKE, SHUTDOWN)

    # Assert
    assert sys.stdout is stdout_before
    assert package_logger.handlers == handlers_before
    assert package_logger.level == level_before


def test_main_configures_logging_before_serving(
    monkeypatch: pytest.MonkeyPatch, replace_configure_logging: list[str]
) -> None:
    """``main`` calls ``configure_logging`` once, before ``serve`` reads any request."""
    # Arrange
    events = replace_configure_logging

    def record_serve(reader: object, dispatcher: object) -> None:
        """Record that serving started; read nothing."""
        events.append("serve")

    monkeypatch.setattr(entry, "serve", record_serve)

    # Act
    code, sink = run_main(HANDSHAKE, SHUTDOWN)

    # Assert
    assert code == 0
    assert events == ["configure_logging", "serve"]
    assert sink.messages == []


def imported_modules(path: Path) -> set[str]:
    """Return every module name imported by the Python file at ``path``."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    # Collect the module of each import statement in the file.
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            names.add(node.module)
    return names


def test_sidecar_modules_import_no_network_or_schema_module() -> None:
    """No sidecar module imports a network, server, or schema-validation module."""
    # Arrange
    files = sorted(PACKAGE_DIR.glob("*.py"))

    # Act
    offending = {
        f"{path.name}: {name}"
        for path in files
        for name in imported_modules(path)
        if name.split(".")[0] in DENIED_MODULES
    }

    # Assert
    assert len(files) == 19
    assert offending == set()


def test_entry_module_import_chain_loads_anthropic_adapter() -> None:
    """Importing the entry module loads the Claude adapter module (D15)."""
    # Arrange
    adapter = "quicken_helper.categorization.anthropic_adapter"
    context_module = "quicken_helper.sidecar.context"

    # Act
    entry_imports = imported_modules(Path(entry.__file__))
    context_imports = imported_modules(PACKAGE_DIR / "context.py")

    # Assert
    assert context_module in entry_imports
    assert adapter in context_imports
    assert adapter in sys.modules


@dataclass
class ProcessStream:
    """Stand-in for ``sys.stdin`` or ``sys.stdout`` exposing a binary ``buffer``."""

    buffer: Any


def test_module_entry_point_runs_main(monkeypatch: pytest.MonkeyPatch) -> None:
    """``python -m quicken_helper.sidecar`` runs the real ``main`` to exit code 0 (SD25)."""
    # Arrange
    sink = RecordingWriter()
    monkeypatch.setattr(sys, "stdin", ProcessStream(input_stream(SHUTDOWN)))
    monkeypatch.setattr(sys, "stdout", ProcessStream(sink))
    monkeypatch.delitem(sys.modules, "quicken_helper.sidecar.__main__", raising=False)

    # Act
    with pytest.raises(SystemExit) as exited:
        runpy.run_module("quicken_helper.sidecar", run_name="__main__")

    # Assert
    assert exited.value.code == 0
    assert sink.messages == [
        {"jsonrpc": "2.0", "id": 99, "result": {"status": "shutting_down"}}
    ]
