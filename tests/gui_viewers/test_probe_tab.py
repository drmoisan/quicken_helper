"""Unit tests for quicken_helper.gui_viewers.probe_tab.ProbeTab.

The tab module is imported through ``headless_tk``. ``qdx_probe``, ``os``,
``sys``, ``subprocess``, and ``decode_best_effort`` are replaced on the module
by recording namespaces, and ``Path.exists`` and ``Path.read_bytes`` are
patched, so no test touches the filesystem, starts a process, or opens a window.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from headless_tk import (
    FileDialogStub,
    ListboxStub,
    MessageBoxRecorder,
    TextStub,
    VarStub,
    import_with_headless_tk,
)

MODULE_NAME = "quicken_helper.gui_viewers.probe_tab"
QDX = Path("in") / "data.qdx"
OUT = Path("out") / "report.txt"
ARTIFACT = Path("artifacts") / "blob_1.bin"


@dataclass
class ProbeEnv:
    """The fresh probe_tab module, its file-dialog stub, and the call log of its seams."""

    module: ModuleType
    dialogs: FileDialogStub
    calls: list[tuple[str, tuple[object, ...]]]


def _recorder(
    env_calls: list[tuple[str, tuple[object, ...]]],
    name: str,
    result: object = None,
    error: Exception | None = None,
) -> Callable[..., object]:
    """Return a function that logs ``(name, args)`` and returns ``result`` or raises."""

    def function(*args: object) -> object:
        """Log the call, then raise ``error`` or return ``result``."""
        env_calls.append((name, args))
        if error is not None:
            raise error
        return result

    return function


@pytest.fixture
def probe_env(monkeypatch: pytest.MonkeyPatch) -> ProbeEnv:
    """Import probe_tab headless and replace its process, platform, and probe seams."""
    dialogs = FileDialogStub()
    module = import_with_headless_tk(monkeypatch, MODULE_NAME, dialogs)
    calls: list[tuple[str, tuple[object, ...]]] = []
    no_artifacts: list[Path] = []
    # Map each module-level dependency to a recording namespace.
    replacements = {
        "qdx_probe": SimpleNamespace(
            run_probe=_recorder(calls, "run_probe", ("", no_artifacts))
        ),
        "os": SimpleNamespace(startfile=_recorder(calls, "startfile")),
        "sys": SimpleNamespace(platform="win32"),
        "subprocess": SimpleNamespace(Popen=_recorder(calls, "Popen")),
        "decode_best_effort": _recorder(calls, "decode", "decoded"),
    }
    for name, value in replacements.items():
        monkeypatch.setattr(module, name, value)
    return ProbeEnv(module=module, dialogs=dialogs, calls=calls)


# Any: the tab class comes from a module executed against stub tkinter, so its
# type is not statically known; the tests drive its handlers dynamically.
def _make_tab(env: ProbeEnv) -> tuple[Any, MessageBoxRecorder]:
    """Construct a ProbeTab with a recording message box."""
    mb = MessageBoxRecorder()
    return env.module.ProbeTab(None, mb), mb


def _patch_path_io(
    monkeypatch: pytest.MonkeyPatch,
    exists: bool,
    data: bytes = b"",
    error: Exception | None = None,
) -> None:
    """Patch Path.exists to return ``exists`` and Path.read_bytes to return ``data`` or raise."""

    def fake_exists(self: Path) -> bool:
        """Report the configured existence for every path."""
        return exists

    def fake_read_bytes(self: Path) -> bytes:
        """Return the configured bytes, or raise the configured error."""
        if error is not None:
            raise error
        return data

    monkeypatch.setattr(Path, "exists", fake_exists)
    monkeypatch.setattr(Path, "read_bytes", fake_read_bytes)


def _select_artifact(tab: Any, artifact: Path = ARTIFACT) -> None:
    """Show one artifact in the list and select it."""
    listbox: ListboxStub = tab.p_artifacts
    listbox.insert("end", str(artifact))
    listbox.selection_set(0)


def test_init_builds_widgets_and_binds_artifact_double_click(
    probe_env: ProbeEnv,
) -> None:
    """The constructor creates empty inputs and binds double-click to preview."""
    tab, mb = _make_tab(probe_env)

    variables: list[VarStub] = [tab.p_qdx, tab.p_qif, tab.p_out]
    assert [v.get() for v in variables] == ["", "", ""]
    report: TextStub = tab.p_report
    assert report.content == ""
    listbox: ListboxStub = tab.p_artifacts
    assert list(listbox.bindings) == ["<Double-Button-1>"]

    listbox.bindings["<Double-Button-1>"](object())

    assert mb.calls == [("showinfo", "Info", "Select an existing artifact to preview.")]


# Each case names the picker, the variable it fills, and the dialog it opens.
PICKERS = [
    pytest.param("_p_browse_qdx", "p_qdx", "askopenfilename", id="qdx"),
    pytest.param("_p_browse_qif", "p_qif", "askopenfilename", id="qif"),
    pytest.param("_p_browse_out", "p_out", "asksaveasfilename", id="out"),
]


@pytest.mark.parametrize(("method", "variable", "dialog"), PICKERS)
def test_browse_pickers_set_chosen_path(
    probe_env: ProbeEnv, method: str, variable: str, dialog: str
) -> None:
    """A chosen path is stored in the picker's variable."""
    probe_env.dialogs.open_result = "chosen/open.file"
    probe_env.dialogs.save_result = "chosen/save.file"
    tab, _ = _make_tab(probe_env)

    getattr(tab, method)()

    expected = (
        "chosen/save.file" if dialog == "asksaveasfilename" else "chosen/open.file"
    )
    assert getattr(tab, variable).get() == expected
    assert [name for name, _ in probe_env.dialogs.calls] == [dialog]


@pytest.mark.parametrize(("method", "variable", "dialog"), PICKERS)
def test_browse_pickers_keep_value_when_cancelled(
    probe_env: ProbeEnv, method: str, variable: str, dialog: str
) -> None:
    """A cancelled dialog leaves the previous value unchanged."""
    tab, _ = _make_tab(probe_env)
    getattr(tab, variable).set("previous")

    getattr(tab, method)()

    assert getattr(tab, variable).get() == "previous"
    assert [name for name, _ in probe_env.dialogs.calls] == [dialog]


def test_run_probe_rejects_missing_qdx(
    probe_env: ProbeEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A QDX path that does not exist is rejected before the probe runs."""
    _patch_path_io(monkeypatch, exists=False)
    tab, mb = _make_tab(probe_env)
    tab.p_qdx.set(str(QDX))

    tab._p_run_probe()

    assert mb.calls == [("showerror", "Error", "Please pick a valid QDX file.")]
    assert probe_env.calls == []


def test_run_probe_fills_report_and_artifacts(
    probe_env: ProbeEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The probe report and artifact list are shown; a blank QIF is passed as None."""
    _patch_path_io(monkeypatch, exists=True)
    artifacts = [ARTIFACT, Path("artifacts") / "blob_2.txt"]
    monkeypatch.setattr(
        probe_env.module,
        "qdx_probe",
        SimpleNamespace(
            run_probe=_recorder(
                probe_env.calls, "run_probe", ("report text", artifacts)
            )
        ),
    )
    tab, mb = _make_tab(probe_env)
    tab.p_qdx.set(f" {QDX} ")
    tab.p_qif.set("   ")
    tab.p_out.set(str(OUT))

    tab._p_run_probe()

    assert probe_env.calls == [("run_probe", (QDX, None, OUT))]
    assert tab.p_report.content == "report text"
    assert tab.p_artifacts.items == [str(a) for a in artifacts]
    assert mb.calls == [("showinfo", "QDX Probe", "Probe completed.")]


def test_run_probe_reports_probe_failure(
    probe_env: ProbeEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An error raised by the probe is shown."""
    _patch_path_io(monkeypatch, exists=True)
    monkeypatch.setattr(
        probe_env.module,
        "qdx_probe",
        SimpleNamespace(
            run_probe=_recorder(
                probe_env.calls, "run_probe", error=RuntimeError("bad qdx")
            )
        ),
    )
    tab, mb = _make_tab(probe_env)
    tab.p_qdx.set(str(QDX))

    tab._p_run_probe()

    assert mb.calls == [("showerror", "Error", "bad qdx")]
    assert tab.p_report.content == "", "no report may be shown after a failure"


def test_open_artifact_folder_requires_selection(probe_env: ProbeEnv) -> None:
    """Opening a folder without a selected artifact shows a hint."""
    tab, mb = _make_tab(probe_env)

    tab._p_open_artifact_folder()

    assert mb.calls == [("showinfo", "Info", "Select an artifact first.")]
    assert probe_env.calls == []


@pytest.mark.parametrize(
    ("platform", "expected_call"),
    [
        pytest.param("win32", ("startfile", (ARTIFACT.parent,)), id="windows"),
        pytest.param(
            "darwin", ("Popen", (["open", str(ARTIFACT.parent)],)), id="macos"
        ),
        pytest.param(
            "linux", ("Popen", (["xdg-open", str(ARTIFACT.parent)],)), id="linux"
        ),
    ],
)
def test_open_artifact_folder_dispatches_by_platform(
    probe_env: ProbeEnv,
    monkeypatch: pytest.MonkeyPatch,
    platform: str,
    expected_call: tuple[str, tuple[object, ...]],
) -> None:
    """The artifact's parent folder is opened with the platform's launcher."""
    monkeypatch.setattr(probe_env.module, "sys", SimpleNamespace(platform=platform))
    tab, mb = _make_tab(probe_env)
    _select_artifact(tab)

    tab._p_open_artifact_folder()

    assert probe_env.calls == [expected_call]
    assert mb.calls == []


def test_open_artifact_folder_reports_launch_error(
    probe_env: ProbeEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A launcher error is shown with the folder-open message."""
    monkeypatch.setattr(
        probe_env.module,
        "os",
        SimpleNamespace(
            startfile=_recorder(
                probe_env.calls, "startfile", error=OSError("no handler")
            )
        ),
    )
    tab, mb = _make_tab(probe_env)
    _select_artifact(tab)

    tab._p_open_artifact_folder()

    assert mb.calls == [("showerror", "Error", "Could not open folder:\nno handler")]


def test_preview_artifact_shows_decoded_text(
    probe_env: ProbeEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Decodable artifact bytes are shown as text."""
    _patch_path_io(monkeypatch, exists=True, data=b"hello")
    tab, mb = _make_tab(probe_env)
    _select_artifact(tab)

    tab._p_preview_artifact()

    assert probe_env.calls == [("decode", (b"hello",))]
    assert tab.p_preview.content == "decoded"
    assert mb.calls == []


def test_preview_artifact_shows_hex_for_binary_data(
    probe_env: ProbeEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bytes that cannot be decoded are shown as grouped hex."""
    _patch_path_io(monkeypatch, exists=True, data=b"\x00\x01\xff")
    monkeypatch.setattr(
        probe_env.module, "decode_best_effort", _recorder(probe_env.calls, "decode")
    )
    tab, _ = _make_tab(probe_env)
    _select_artifact(tab)

    tab._p_preview_artifact()

    assert (
        tab.p_preview.content
        == "[binary data] showing first 3 bytes as hex:\n\n00 01 ff"
    )


def test_preview_artifact_requires_existing_selection(
    probe_env: ProbeEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A selected artifact that no longer exists is not previewed."""
    _patch_path_io(monkeypatch, exists=False)
    tab, mb = _make_tab(probe_env)
    _select_artifact(tab)

    tab._p_preview_artifact()

    assert mb.calls == [("showinfo", "Info", "Select an existing artifact to preview.")]
    assert probe_env.calls == []


def test_preview_artifact_reports_read_error(
    probe_env: ProbeEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A read error is shown and the preview is left unchanged."""
    _patch_path_io(monkeypatch, exists=True, error=OSError("locked"))
    tab, mb = _make_tab(probe_env)
    _select_artifact(tab)

    tab._p_preview_artifact()

    assert mb.calls == [("showerror", "Error", "Failed to read artifact:\nlocked")]
    assert tab.p_preview.content == ""


def test_selected_artifact_returns_none_when_listbox_get_fails(
    probe_env: ProbeEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failing listbox lookup yields no selected artifact."""
    tab, _ = _make_tab(probe_env)
    _select_artifact(tab)

    def failing_get(first: int, last: object = None) -> str:
        """Fail as a stale listbox index would."""
        raise IndexError("stale index")

    monkeypatch.setattr(tab.p_artifacts, "get", failing_get)

    result = tab._p_selected_artifact()

    assert result is None
