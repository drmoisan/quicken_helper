"""Shared in-memory helpers for the sidecar tests.

This is a plain helper module, not a ``conftest.py``; it defines no fixture.
It provides:

- ``request_line`` and ``input_stream``: build newline-delimited JSON-RPC input
  as an in-memory binary stream.
- ``RecordingWriter``: a binary sink that keeps every written line and parses
  it as JSON, so a test reads the messages the sidecar wrote.
- ``QueuedExecutor``: an executor whose ``submit`` returns a pending future
  that runs only when the test calls ``run_next``, so a task can be held
  pending or cancelled before it starts without a thread.
- ``load_schema_registry``: reads every schema file of the v1 contract tree
  from the repository into a ``referencing.Registry`` keyed by ``$id``.
- ``make_handler_context`` and ``finished_of``: a ``HandlerContext`` over
  injected services, an executor, and a recording sink, and the
  ``task.finished`` params written to that sink.
- ``make_dispatch_harness``: a ``Dispatcher`` over the same parts, with a
  ``send`` helper that returns the response of one request.
- Fakes shared by several test files: ``bank_rows``, ``qif_loader_returning``,
  ``excel_loader``, ``SaveRecorder``, and the ``D3_METHODS`` and ``QIF_TEXT``
  constants.

No helper creates a file, a thread, a network connection, or a child process.
"""

from __future__ import annotations

import io
import json
from collections.abc import Callable
from concurrent.futures import Executor, Future
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

from categorize_methods import CATEGORIZE_METHODS
from referencing import Registry, Resource
from review_methods import REVIEW_METHODS

from quicken_helper.controllers.category_match_session import CategoryMatchSession
from quicken_helper.controllers.data_session import DataSession
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.controllers.task_runner import InlineExecutor, TaskRunner
from quicken_helper.data_model.excel import ExcelRow, ExcelTransaction, ExcelTxnGroup
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.data_model.q_wrapper import QTransaction
from quicken_helper.sidecar.context import (
    HandlerContext,
    SidecarServices,
    SidecarState,
)
from quicken_helper.sidecar.dispatcher import Dispatcher
from quicken_helper.sidecar.framing import JsonObject, MessageWriter
from quicken_helper.sidecar.tasks import TaskManager
from quicken_helper.utilities.progress import (
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)

# Root of the v1 contract tree, resolved from this file's location in the
# repository (tests/sidecar/ -> repository root).
CONTRACT_ROOT: Path = (
    Path(__file__).resolve().parents[2] / "contracts" / "sidecar-protocol" / "v1"
)


def request_line(
    method: str,
    params: dict[str, Any] | None = None,
    *,
    request_id: int | str | None = 1,
) -> bytes:
    """Return one encoded JSON-RPC request line terminated by ``\\n``.

    Args:
        method: The method name.
        params: The params object; omitted from the message when ``None``.
        request_id: The request id; omitted (a client notification) when
            ``None``.

    Returns:
        bytes: The UTF-8 encoded line.
    """
    message: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
    # Only present values become members, so a test can build both a request
    # without params and a notification without an id.
    if params is not None:
        message["params"] = params
    if request_id is not None:
        message["id"] = request_id
    return (json.dumps(message) + "\n").encode("utf-8")


def input_stream(*lines: bytes | str) -> io.BytesIO:
    """Return an in-memory binary stream holding ``lines`` in order.

    Args:
        lines: Raw lines; ``str`` items are encoded as UTF-8 and used as given
            (the caller supplies any line terminator).

    Returns:
        io.BytesIO: A stream positioned at its start.
    """
    chunks: list[bytes] = []
    # Encode text lines so the stream holds bytes only, as standard input does.
    for line in lines:
        chunks.append(line.encode("utf-8") if isinstance(line, str) else line)
    return io.BytesIO(b"".join(chunks))


class RecordingWriter:
    """Binary sink that records each written line and its parsed JSON value.

    Purpose:
        Stand in for the binary standard output handle in tests.

    Usage:
        Pass an instance where the sidecar expects a binary output stream;
        read ``messages`` afterwards. Each ``write`` call must contain whole
        lines, which is what ``MessageWriter`` produces.

    Attributes:
        raw: Every byte string passed to ``write``, in order.
        messages: The parsed JSON value of every written line, in order.
        flush_count: Number of ``flush`` calls.
    """

    def __init__(self) -> None:
        """Create an empty recorder.

        Returns:
            None.
        """
        self.raw: list[bytes] = []
        self.messages: list[dict[str, Any]] = []
        self.flush_count = 0

    def write(self, data: bytes) -> int:
        """Record ``data`` and parse each complete line it holds.

        Args:
            data: Bytes written by the sidecar.

        Returns:
            int: The number of bytes accepted.
        """
        self.raw.append(data)
        # Parse every non-empty line; the sidecar writes one message per line.
        for line in data.split(b"\n"):
            if line:
                self.messages.append(
                    cast("dict[str, Any]", json.loads(line.decode("utf-8")))
                )
        return len(data)

    def flush(self) -> None:
        """Count a flush call.

        Returns:
            None.
        """
        self.flush_count += 1


class QueuedExecutor(Executor):
    """Executor that queues each callable until the test runs it.

    Purpose:
        Hold a submitted task in the pending state deterministically, so a
        test can observe busy state or cancel the task before it starts.

    Usage:
        ``TaskRunner(QueuedExecutor())``; call ``run_next()`` to run the oldest
        queued callable on the calling thread.

    Attributes:
        queue: Pending ``(future, callable)`` entries in submission order.
    """

    def __init__(self) -> None:
        """Create an executor with an empty queue.

        Returns:
            None.
        """
        self.queue: list[tuple[Future[Any], Callable[[], Any]]] = []

    def submit[**P, T](
        self, fn: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs
    ) -> Future[T]:
        """Queue ``fn(*args, **kwargs)`` and return its pending future.

        Args:
            fn: The callable to run later.
            *args: Positional arguments for ``fn``.
            **kwargs: Keyword arguments for ``fn``.

        Returns:
            Future[T]: A pending future.
        """
        future: Future[T] = Future()

        def call() -> T:
            """Run the queued callable with its bound arguments."""
            return fn(*args, **kwargs)

        self.queue.append((cast("Future[Any]", future), call))
        return future

    def run_next(self) -> bool:
        """Run the oldest queued callable unless its future was cancelled.

        Returns:
            bool: ``True`` when the callable ran; ``False`` when its future had
            been cancelled before it started.

        Raises:
            IndexError: When the queue is empty.
        """
        future, call = self.queue.pop(0)
        # A future cancelled while pending must not run; the cancel already
        # completed it and ran its done callbacks.
        if not future.set_running_or_notify_cancel():
            return False
        # The executor boundary stores every exception in the future, as the
        # standard-library worker does.
        try:
            result = call()
        except BaseException as exc:
            future.set_exception(exc)
        else:
            future.set_result(result)
        return True


def schema_paths() -> list[Path]:
    """Return every ``*.schema.json`` file of the v1 contract tree, sorted.

    Returns:
        list[Path]: Schema paths under ``CONTRACT_ROOT``.
    """
    return sorted(CONTRACT_ROOT.rglob("*.schema.json"))


def read_json(path: Path) -> Any:
    """Return the parsed JSON content of one repository file.

    Args:
        path: The file to read.

    Returns:
        Any: The parsed JSON value.
    """
    return json.loads(path.read_text(encoding="utf-8"))


def load_schema_registry() -> Registry[Any]:
    """Return a registry of every v1 schema keyed by its ``$id``.

    Returns:
        Registry: A ``referencing.Registry`` holding one resource per schema
        file; the draft is taken from each schema's ``$schema``.

    Raises:
        KeyError: When a schema file has no ``$id``.
    """
    resources: list[tuple[str, Resource[Any]]] = []
    # Register each schema under its own $id so relative $ref values resolve.
    for path in schema_paths():
        contents = cast("dict[str, Any]", read_json(path))
        resources.append((str(contents["$id"]), Resource[Any].from_contents(contents)))
    return Registry[Any]().with_resources(resources)


def make_handler_context(
    services: SidecarServices | None = None,
    executor: Executor | None = None,
    state: SidecarState | None = None,
) -> tuple[HandlerContext, RecordingWriter]:
    """Return a handler context and the sink its notifications are written to.

    Args:
        services: Injected services; production defaults when ``None``.
        executor: Executor of the task runner; ``InlineExecutor`` when ``None``.
        state: Session state; a new empty state when ``None``.

    Returns:
        tuple[HandlerContext, RecordingWriter]: The context and its sink.
    """
    sink = RecordingWriter()
    runner = TaskRunner(executor if executor is not None else InlineExecutor())
    context = HandlerContext(
        state=state if state is not None else SidecarState(),
        services=services if services is not None else SidecarServices(),
        tasks=TaskManager(runner, MessageWriter(sink)),
    )
    return context, sink


def finished_of(sink: RecordingWriter) -> list[dict[str, Any]]:
    """Return the params of every ``task.finished`` notification in ``sink``."""
    # Keep only the terminal notifications, in write order.
    return [m["params"] for m in sink.messages if m.get("method") == "task.finished"]


# The 57 request methods, sorted as system.handshake reports them.
D3_METHODS: list[str] = [
    *CATEGORIZE_METHODS,
    *REVIEW_METHODS,
    "categories.definition.reload",
    "categories.definition.status",
    "categories.definition.validation",
    "categories.profile.get",
    "categories.profile.set",
    "categories.versions.list",
    "convert.run",
    "grocery.analysis.run",
    "grocery.lists.correct",
    "grocery.lists.get",
    "grocery.overrides.status",
    "grocery.report.get",
    "match.categories.list",
    "match.categories.pair",
    "match.categories.run",
    "match.categories.unpair",
    "match.transactions.list",
    "match.transactions.pair",
    "match.transactions.run",
    "match.transactions.unpair",
    "orders.amazon.import",
    "orders.get",
    "orders.list",
    "orders.match.list",
    "orders.match.pair",
    "orders.match.run",
    "orders.match.unpair",
    "orders.receipts.import",
    "orders.sync.clear_login",
    "orders.sync.login_secret",
    "orders.sync.set_login",
    "orders.sync.status",
    "orders.sync.submit",
    "probe.run",
    "session.load_excel",
    "session.load_qif",
    "session.save",
    "settings.get",
    "settings.update",
    "storage.status",
    "system.handshake",
    "system.ping",
    "system.shutdown",
    "task.cancel",
]
D3_METHODS.sort()
# The methods that the probe view and grocery baseline feature adds.
ADDED_METHODS: tuple[str, ...] = (
    "probe.run",
    "grocery.analysis.run",
    "grocery.report.get",
    "grocery.lists.get",
    "grocery.lists.correct",
    "grocery.overrides.status",
)
# A one-account QIF file with one transaction, for the real loader.
QIF_TEXT = (
    "!Account\nNChecking\nTBank\n^\n!Type:Bank\n"
    "D01/03/2024\nT-12.50\nPCoffee Grocer\nLFood\n^\n"
)
type QifLoad = Callable[
    [DataSession, Path, str, ProgressReporter, CancellationToken], list[ITransaction]
]


def bank_rows() -> list[ITransaction]:
    """Return two bank transactions with distinct dates, amounts, and payees."""
    return [
        QTransaction(date=date(2024, 1, 2), amount=Decimal("-5"), payee="Cafe"),
        QTransaction(date=date(2024, 1, 3), amount=Decimal("-9"), payee="Shop"),
    ]


def qif_loader_returning(
    txns: list[ITransaction],
    stats: ParseStats,
    before: Callable[[], None] = lambda: None,
) -> QifLoad:
    """Return a fake ``load_qif`` that reports one item, runs ``before``, and commits ``txns``.

    Args:
        txns: The transactions the load commits and returns.
        stats: The statistics the load commits.
        before: Called after ``progress.start``; the token is checked after it.

    Returns:
        QifLoad: The fake, which stores its result in the session as the
        controller does.
    """

    def load(
        session: DataSession,
        path: Path,
        encoding: str,
        progress: ProgressReporter,
        token: CancellationToken,
    ) -> list[ITransaction]:
        """Report progress, run the hook, check the token, and store the result."""
        progress.start(1, label="Parsing")
        before()
        check_cancelled(token)
        progress.advance(1)
        session.qif_path, session.qif_txns, session.qif_stats = path, txns, stats
        return txns

    return load


def excel_loader(
    session: DataSession,
    path: Path,
    progress: ProgressReporter,
    token: CancellationToken,
) -> list[ExcelTransaction]:
    """Fake ``load_excel`` committing three rows in two groups as two transactions.

    The row and group lists hold placeholders, because the handlers read only
    their lengths.
    """
    session.excel_path = path
    session.excel_rows = cast("list[ExcelRow]", [object(), object(), object()])
    session.excel_groups = cast("list[ExcelTxnGroup]", [object(), object()])
    session.excel_txns = [
        ExcelTransaction(
            date=date(2024, 1, 2), amount=Decimal("-5"), payee="Cafe", txn_id="G1"
        ),
        ExcelTransaction(
            date=date(2024, 1, 3), amount=Decimal("-9"), payee="Shop", txn_id="G2"
        ),
    ]
    return session.excel_txns


class SaveRecorder:
    """Fake save services that record their calls in order.

    Attributes:
        calls: ``(name, arguments)`` of every call.
        matched: The list returned by ``build_matched_only_txns``.
    """

    def __init__(self, matched: list[ITransaction], *, skipped: int = 0) -> None:
        """Create a recorder whose matched-only list is ``matched``.

        Args:
            matched: The list returned by ``build_matched_only_txns``.
            skipped: The skipped-transfer count returned by ``apply_excel_splits``.
        """
        self.calls: list[tuple[str, tuple[object, ...]]] = []
        self.matched = matched
        self.skipped = skipped

    def services(self, *, exists: bool = False) -> SidecarServices:
        """Return services whose save callables record here; ``exists`` is the path check."""

        def apply_splits(session: MatchSession) -> int:
            """Record the split application and return the configured skipped count."""
            self.calls.append(("apply_excel_splits", (session,)))
            return self.skipped

        def matched_only(session: MatchSession) -> list[ITransaction]:
            """Record the selection and return the matched rows."""
            self.calls.append(("build_matched_only_txns", (session,)))
            return self.matched

        def write(rows: object, path: Path) -> None:
            """Record the QIF write."""
            self.calls.append(("write_qif", (rows, path)))

        def apply_categories(
            session: CategoryMatchSession, src: Path, out: Path
        ) -> Path:
            """Record the workbook write."""
            self.calls.append(("apply_categories_to_excel", (session, src, out)))
            return out

        return SidecarServices(
            apply_excel_splits=apply_splits,
            build_matched_only_txns=matched_only,
            write_qif=write,
            path_exists=lambda path: exists,
            apply_categories_to_excel=apply_categories,
        )


@dataclass
class DispatchHarness:
    """A dispatcher, its context, and the sink of every written message."""

    dispatcher: Dispatcher
    context: HandlerContext
    sink: RecordingWriter

    def send(
        self, method: str, params: JsonObject | None = None, request_id: int | str = 1
    ) -> JsonObject:
        """Dispatch one request and return the response written for ``request_id``."""
        request: JsonObject = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            request["params"] = params
        self.dispatcher.dispatch_value(request)
        # The answer is the last message carrying this request's id.
        answers = [m for m in self.sink.messages if m.get("id") == request_id]
        return answers[-1]


def make_dispatch_harness(
    services: SidecarServices | None = None,
    executor: Executor | None = None,
    state: SidecarState | None = None,
) -> DispatchHarness:
    """Return a dispatcher whose handlers and tasks share one recording writer."""
    sink = RecordingWriter()
    writer = MessageWriter(sink)
    runner = TaskRunner(executor if executor is not None else InlineExecutor())
    context = HandlerContext(
        state=state if state is not None else SidecarState(),
        services=services if services is not None else SidecarServices(),
        tasks=TaskManager(runner, writer),
    )
    return DispatchHarness(Dispatcher(context, writer), context, sink)
