"""Process entry point of the sidecar: ``python -m quicken_helper.sidecar``.

``main`` wires the binary standard streams, the services, and a task runner to
one ``Dispatcher`` and runs the read loop (spec ``### Lifecycle``, SD14, SD16):

- Standard output carries protocol messages only. The binary handle is
  captured for the ``MessageWriter`` and ``sys.stdout`` is redirected to
  ``sys.stderr`` while ``main`` runs, so a stray ``print`` cannot corrupt the
  stream (SD15).
- The ``quicken_helper.sidecar`` package logger gets one standard-error
  handler at INFO, or at the level named by ``QUICKEN_HELPER_SIDECAR_LOG_LEVEL``;
  an invalid value falls back to INFO with a WARNING record. This handler uses
  no file.
- ``configure_logging`` runs before the first request is served, so the
  application log file is written under ``QUICKEN_HELPER_LOG_DIR`` when it is
  set (the packaged shell sets it to its logs directory).
- The loop ends at end of input or after ``system.shutdown``. Then the running
  task is cancelled, the runner is shut down (waiting for its worker, whose
  done callback writes ``task.finished``), the stream is flushed, and ``main``
  returns 0.
- A ``finally`` block restores ``sys.stdout``, the logger's level, and its
  handlers, so a caller (or a test) is left with no changed global state.

Importing this module configures nothing; the ``__name__`` guard runs ``main``.
"""

from __future__ import annotations

import logging
import os
import sys

from quicken_helper.controllers.task_runner import TaskRunner, create_thread_pool_runner
from quicken_helper.sidecar import PROTOCOL_VERSION
from quicken_helper.sidecar.context import HandlerContext, SidecarServices, SidecarState
from quicken_helper.sidecar.dispatcher import Dispatcher
from quicken_helper.sidecar.framing import (
    BinarySink,
    BinarySource,
    MessageReader,
    MessageWriter,
)
from quicken_helper.sidecar.tasks import TaskManager
from quicken_helper.utilities.config_logging import configure_logging

log = logging.getLogger(__name__)

LOG_LEVEL_ENV = "QUICKEN_HELPER_SIDECAR_LOG_LEVEL"
PACKAGE_LOGGER = "quicken_helper.sidecar"
_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def resolve_log_level(value: str | None) -> int | None:
    """Return the logging level named by ``value``.

    Args:
        value: The environment value, or ``None`` when the variable is unset.

    Returns:
        int | None: INFO for an unset or empty value, the named level for a
        known level name (case-insensitive), or ``None`` for any other value.
    """
    if not value:
        return logging.INFO
    return logging.getLevelNamesMapping().get(value.strip().upper())


def serve(reader: MessageReader, dispatcher: Dispatcher) -> None:
    """Dispatch each input item until end of input or a shutdown request.

    Args:
        reader: Reads the input stream.
        dispatcher: Answers each item.

    Returns:
        None.
    """
    # Read and answer one item per pass; the flag is set by system.shutdown.
    while not dispatcher.shutdown_requested:
        item = reader.read()
        if item is None:
            log.info("End of input")
            return
        dispatcher.handle(item)


def main(
    *,
    stdin: BinarySource | None = None,
    stdout: BinarySink | None = None,
    services: SidecarServices | None = None,
    runner: TaskRunner | None = None,
) -> int:
    """Run the sidecar over binary streams and return the process exit code.

    Args:
        stdin: Binary input stream; ``sys.stdin.buffer`` when ``None``.
        stdout: Binary output stream; ``sys.stdout.buffer`` when ``None``.
        services: Injected services; production defaults when ``None``.
        runner: Task runner; ``create_thread_pool_runner(max_workers=1)`` when
            ``None``.

    Returns:
        int: 0 after ``system.shutdown`` or end of input.

    Side effects:
        Redirects ``sys.stdout`` to ``sys.stderr`` and adds a standard-error
        handler to the package logger until ``main`` returns. Calls
        ``configure_logging`` before serving, which configures the root logger
        and its log file once per process.
    """
    source = stdin if stdin is not None else sys.stdin.buffer
    sink = stdout if stdout is not None else sys.stdout.buffer
    raw_level = os.environ.get(LOG_LEVEL_ENV)
    level = resolve_log_level(raw_level)
    # Configure the package logger and the redirect; the finally block undoes both.
    package_logger = logging.getLogger(PACKAGE_LOGGER)
    prior_level = package_logger.level
    prior_stdout = sys.stdout
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT))
    package_logger.addHandler(handler)
    package_logger.setLevel(level if level is not None else logging.INFO)
    sys.stdout = sys.stderr
    try:
        # Application logging (the rotating log file under QUICKEN_HELPER_LOG_DIR
        # or the default directory) is configured once, before any request is served.
        configure_logging()
        if level is None:
            log.warning("Invalid %s value %r; using INFO", LOG_LEVEL_ENV, raw_level)
        task_runner = runner if runner is not None else create_thread_pool_runner()
        writer = MessageWriter(sink)
        context = HandlerContext(
            state=SidecarState(),
            services=services if services is not None else SidecarServices(),
            tasks=TaskManager(task_runner, writer),
        )
        dispatcher = Dispatcher(context, writer)
        log.info("Sidecar started (protocol %s)", PROTOCOL_VERSION)
        serve(MessageReader(source), dispatcher)
        # Shutdown order (SD16): cancel, wait for the worker, then flush.
        context.tasks.cancel_all()
        task_runner.shutdown()
        sink.flush()
        log.info("Sidecar stopped")
        return 0
    finally:
        sys.stdout = prior_stdout
        package_logger.removeHandler(handler)
        package_logger.setLevel(prior_level)


if __name__ == "__main__":
    raise SystemExit(main())
