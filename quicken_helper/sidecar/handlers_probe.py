"""Handler of the ``probe.run`` method of the sidecar protocol.

``probe.run`` is long-running and exposes the function of the QDX probe
command line (``python -m quicken_helper.legacy.qdx_probe``) without changing
that module.

Flow: read the params (-32602), check that the QDX file exists through
``SidecarServices.path_exists`` (-32003 ``not_found``, the protocol form of the
command line's ``QDX not found`` exit), and only then return
``HandlerContext.tasks.begin(operation)``. A rejected request therefore starts
no task and calls no service. The operation checks the cancellation token once,
calls the injected ``SidecarServices.run_probe``, and returns the
``task.finished`` result; its exceptions are mapped by
``tasks.error_for_exception`` (``OSError`` to -32003, anything else to -32603).

The output path is not checked for existence: an existing report is replaced,
as the command line replaces it. A data-model path that does not exist is
passed to the probe unchanged, which then reports that no QIF was provided.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from quicken_helper.sidecar.context import Handler, HandlerContext
from quicken_helper.sidecar.framing import IO_ERROR, JsonObject, RpcError
from quicken_helper.sidecar.payloads import ParamReader
from quicken_helper.sidecar.tasks import DeferredStart
from quicken_helper.utilities.progress import (
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)

# File name of the report when the output path is a directory, as the probe
# command line names it.
REPORT_FILE_NAME = "qdx_probe_report.txt"


@dataclass(frozen=True)
class ProbeParams:
    """``probe.run`` params.

    Attributes:
        qdx_path: The QDX file to probe.
        data_model_path: The optional QIF file to compare, or ``None``.
        out_path: The optional report file (``.txt``) or directory, or ``None``.
    """

    qdx_path: str
    data_model_path: str | None
    out_path: str | None


def read_probe_params(params: JsonObject) -> ProbeParams:
    """Read ``probe.run`` params.

    Args:
        params: ``{"qdx_path", "data_model_path"?, "out_path"?}``.

    Returns:
        ProbeParams: The three paths; an omitted optional path is ``None``.

    Raises:
        RpcError: -32602 for an unknown key, a missing ``qdx_path``, or a
            non-string value.
    """
    reader = ParamReader(params, ("qdx_path", "data_model_path", "out_path"))
    return ProbeParams(
        qdx_path=reader.text("qdx_path"),
        data_model_path=(
            reader.text("data_model_path") if reader.has("data_model_path") else None
        ),
        out_path=reader.text("out_path") if reader.has("out_path") else None,
    )


def report_locations(out: Path | None) -> tuple[str | None, str | None]:
    """Return the report path and the artifacts directory of an output path.

    The derivation is the one the probe command line prints: a path ending in
    ``.txt`` (any letter case) is the report and its parent holds the
    artifacts; any other path is the artifacts directory and the report is
    ``qdx_probe_report.txt`` inside it.

    Args:
        out: The output path, or ``None`` when no output was requested.

    Returns:
        tuple[str | None, str | None]: ``(report_path, artifacts_dir)`` as
        ``str(Path(...))`` values, or ``(None, None)`` without an output path.
    """
    if out is None:
        return None, None
    # The suffix decides whether the path names the report or its directory.
    if out.suffix.lower() == ".txt":
        return str(out), str(out.parent)
    return str(out / REPORT_FILE_NAME), str(out)


def handle_probe_run(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``probe.run`` through the injected ``run_probe`` service.

    The result is ``{"report_text", "report_path", "artifacts_dir",
    "artifacts"}``. The token is checked once before the probe starts; a
    cancel received later does not interrupt the probe, which then finishes
    ``succeeded``.

    Args:
        context: The handler context.
        params: ``{"qdx_path", "data_model_path"?, "out_path"?}``.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for invalid params; -32003 with
            ``data = {"path", "reason": "not_found"}`` for a missing QDX file.
    """
    request = read_probe_params(params)
    qdx = Path(request.qdx_path)
    if not context.services.path_exists(qdx):
        raise RpcError(IO_ERROR, data={"path": request.qdx_path, "reason": "not_found"})
    data_model = (
        Path(request.data_model_path) if request.data_model_path is not None else None
    )
    out = Path(request.out_path) if request.out_path is not None else None

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Run the probe and report its text, output locations, and artifacts.

        Args:
            progress: Progress reporter of the task (the probe reports none).
            token: Cancellation token of the task, checked once before the probe.

        Returns:
            JsonObject: ``report_text``, ``report_path``, ``artifacts_dir``,
            and ``artifacts`` (the written artifact paths, in order).

        Raises:
            OperationCancelledError: When the task was cancelled before the
                probe started.
        """
        check_cancelled(token)
        report_text, artifacts = context.services.run_probe(qdx, data_model, out)
        report_path, artifacts_dir = report_locations(out)
        return {
            "report_text": report_text,
            "report_path": report_path,
            "artifacts_dir": artifacts_dir,
            # Each artifact path crosses the protocol as its string form.
            "artifacts": [str(path) for path in artifacts],
        }

    return context.tasks.begin(operation)


# Method table of this module, merged into the dispatcher's table.
PROBE_HANDLERS: dict[str, Handler] = {"probe.run": handle_probe_run}
