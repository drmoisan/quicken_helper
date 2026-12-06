"""Tests for ``quicken_helper.sidecar.dispatcher``.

Requests are passed to ``Dispatcher.dispatch_value`` (or, for raw lines,
read with ``MessageReader`` from an in-memory stream), and every written
message is read back from a ``RecordingWriter``. Services are injected fakes,
except in the session-invalidation test, which runs the real
``DataSession.load_qif`` over a patched ``qif_loader.open_for_read``. Tasks run
on ``InlineExecutor`` or the harness ``QueuedExecutor``.
"""

from __future__ import annotations

import io
import logging
from pathlib import Path

import pytest
from categories_fakes import CategoryServicesFactory
from sidecar_harness import (
    D3_METHODS,
    QIF_TEXT,
    DispatchHarness,
    QueuedExecutor,
    bank_rows,
    finished_of,
    input_stream,
    make_dispatch_harness,
    qif_loader_returning,
)

from quicken_helper.controllers import qif_loader
from quicken_helper.controllers.category_match_session import CategoryMatchSession
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.sidecar.context import SidecarServices, SidecarState
from quicken_helper.sidecar.framing import (
    ERROR_NAMES,
    JsonObject,
    MessageReader,
)


def test_handshake_lists_sorted_d3_methods() -> None:
    """The handshake reports version 1.0, the package version, and the 57 sorted names."""
    # Arrange
    harness = make_dispatch_harness()

    # Act
    answer = harness.send("system.handshake", {"protocol_version": "1.0"})

    # Assert
    result = answer["result"]
    assert result["protocol_version"] == "1.0"
    assert isinstance(result["sidecar_version"], str) and result["sidecar_version"]
    assert result["methods"] == D3_METHODS


def test_handshake_lists_categorize_methods() -> None:
    """The handshake lists the six ``categorize.*`` methods under protocol 1.0."""
    # Arrange
    harness = make_dispatch_harness()

    # Act
    answer = harness.send("system.handshake", {"protocol_version": "1.0"})

    # Assert
    result = answer["result"]
    assert result["protocol_version"] == "1.0"
    assert {
        "categorize.correction.record",
        "categorize.cost.summary",
        "categorize.results.list",
        "categorize.rules.delete",
        "categorize.rules.list",
        "categorize.run",
    } <= set(result["methods"])


def test_handshake_major_mismatch_returns_32001() -> None:
    """A different major version is refused with the supported versions."""
    # Arrange
    harness = make_dispatch_harness()

    # Act
    answer = harness.send("system.handshake", {"protocol_version": "2.0"})

    # Assert
    assert answer["error"] == {
        "code": -32001,
        "message": "protocol_version_mismatch",
        "data": {"supported_versions": ["1.0"]},
    }


def test_handshake_minor_difference_is_accepted() -> None:
    """A matching major with another minor is accepted and reports 1.0."""
    # Arrange
    harness = make_dispatch_harness()

    # Act
    answer = harness.send(
        "system.handshake", {"protocol_version": "1.7", "client_name": "shell"}
    )

    # Assert
    assert answer["result"]["protocol_version"] == "1.0"


def test_handshake_malformed_version_returns_32602() -> None:
    """A version not of the form ``<major>.<minor>`` returns -32602."""
    # Arrange
    harness = make_dispatch_harness()

    # Act
    answer = harness.send("system.handshake", {"protocol_version": "one"})

    # Assert
    assert answer["error"]["code"] == -32602
    assert answer["error"]["data"]["param"] == "protocol_version"


def test_ping_and_shutdown_results() -> None:
    """Ping answers ``ok``; shutdown answers ``shutting_down`` and sets the flag."""
    # Arrange
    harness = make_dispatch_harness()

    # Act
    ping = harness.send("system.ping", request_id=1)
    flag_before = harness.dispatcher.shutdown_requested
    shutdown = harness.send("system.shutdown", {}, request_id="s")

    # Assert
    assert ping == {"jsonrpc": "2.0", "id": 1, "result": {"status": "ok"}}
    assert shutdown["result"] == {"status": "shutting_down"}
    assert flag_before is False
    assert harness.dispatcher.shutdown_requested is True


def test_parse_error_line_returns_32700_with_null_id() -> None:
    """A line that is not JSON is answered with -32700 and ``id`` ``null``."""
    # Arrange
    harness = make_dispatch_harness()
    item = MessageReader(input_stream(b"{not json")).read()
    assert item is not None

    # Act
    harness.dispatcher.handle(item)

    # Assert
    (message,) = harness.sink.messages
    assert message["id"] is None
    assert message["error"]["code"] == -32700
    assert message["error"]["message"] == "parse error"


def test_parsed_request_is_dispatched_by_handle() -> None:
    """A parsed request read from a stream is dispatched and answered."""
    # Arrange
    harness = make_dispatch_harness()
    line = b'{"jsonrpc":"2.0","id":4,"method":"system.ping"}'
    item = MessageReader(input_stream(line)).read()
    assert item is not None

    # Act
    harness.dispatcher.handle(item)

    # Assert
    assert harness.sink.messages == [
        {"jsonrpc": "2.0", "id": 4, "result": {"status": "ok"}}
    ]


@pytest.mark.parametrize(
    ("value", "expected_id"),
    [
        ([{"jsonrpc": "2.0", "id": 1, "method": "system.ping"}], None),
        ("system.ping", None),
        ({"jsonrpc": "2.0", "id": None, "method": "system.ping"}, None),
        ({"jsonrpc": "2.0", "id": True, "method": "system.ping"}, None),
        ({"jsonrpc": "2.0", "id": 1.5, "method": "system.ping"}, None),
        ({"jsonrpc": "1.0", "id": 3, "method": "system.ping"}, 3),
        ({"id": 3, "method": "system.ping"}, 3),
        ({"jsonrpc": "2.0", "id": "a", "method": 7}, "a"),
        ({"jsonrpc": "2.0", "id": 3, "method": "system.ping", "params": [1]}, 3),
    ],
    ids=[
        "batch",
        "string",
        "null-id",
        "bool-id",
        "float-id",
        "wrong-jsonrpc",
        "missing-jsonrpc",
        "non-string-method",
        "array-params",
    ],
)
def test_invalid_envelope_returns_32600(value: object, expected_id: object) -> None:
    """Each envelope violation is answered with one -32600 error."""
    # Arrange
    harness = make_dispatch_harness()

    # Act
    harness.dispatcher.dispatch_value(value)

    # Assert
    (message,) = harness.sink.messages
    assert message["id"] == expected_id
    assert message["error"]["code"] == -32600
    assert message["error"]["message"] == "invalid request"


def test_unknown_method_returns_32601() -> None:
    """A method outside the D3 table returns -32601 naming it."""
    # Arrange
    harness = make_dispatch_harness()

    # Act
    answer = harness.send("system.pong")

    # Assert
    assert answer["error"] == {
        "code": -32601,
        "message": "method not found",
        "data": {"method": "system.pong"},
    }


def test_client_notification_writes_nothing(caplog: pytest.LogCaptureFixture) -> None:
    """A request without ``id`` writes nothing and logs one WARNING."""
    # Arrange
    harness = make_dispatch_harness()

    # Act
    with caplog.at_level(logging.WARNING, logger="quicken_helper.sidecar"):
        harness.dispatcher.dispatch_value({"jsonrpc": "2.0", "method": "system.ping"})

    # Assert
    assert harness.sink.messages == []
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert "system.ping" in warnings[0].getMessage()


def test_handler_exception_returns_32603(caplog: pytest.LogCaptureFixture) -> None:
    """An unexpected handler exception is logged with method and id and answered -32603."""

    # Arrange
    def broken_exists(path: Path) -> bool:
        """Raise an unexpected error from a synchronous check."""
        raise RuntimeError("unexpected")

    harness = make_dispatch_harness(SidecarServices(path_exists=broken_exists))

    # Act
    with caplog.at_level(logging.ERROR, logger="quicken_helper.sidecar"):
        answer = harness.send(
            "convert.run", {"input_path": "i", "output_path": "o"}, request_id=7
        )

    # Assert
    assert answer["error"] == {
        "code": -32603,
        "message": "internal error",
        "data": {"exception_type": "RuntimeError"},
    }
    (record,) = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert "convert.run" in record.getMessage()
    assert "7" in record.getMessage()
    assert record.exc_info is not None


def test_response_precedes_task_notifications_inline() -> None:
    """Under an inline executor the task reference is written before progress and finish."""
    # Arrange
    services = SidecarServices(
        load_qif=qif_loader_returning(bank_rows()[:1], ParseStats())
    )
    harness = make_dispatch_harness(services)

    # Act
    harness.send("session.load_qif", {"path": "a.qif"}, request_id=9)

    # Assert
    kinds = [m.get("method", f"response:{m.get('id')}") for m in harness.sink.messages]
    assert kinds == ["response:9", "task.progress", "task.progress", "task.finished"]
    assert harness.sink.messages[0]["result"] == {"task_id": "task-1"}


BUSY_REQUESTS: list[tuple[str, JsonObject]] = [
    ("session.load_qif", {"path": "a.qif"}),
    ("session.load_excel", {"path": "b.xlsx"}),
    ("session.save", {"target": "merged_qif", "output_path": "m.qif"}),
    ("convert.run", {"input_path": "i", "output_path": "o"}),
    ("match.transactions.run", {}),
    ("match.transactions.list", {}),
    ("match.transactions.pair", {"bank_index": 0, "excel_index": 0}),
    ("match.transactions.unpair", {"bank_index": 0}),
    ("match.categories.run", {}),
    ("match.categories.list", {}),
    ("match.categories.pair", {"excel_index": 0, "qif_index": 0}),
    ("match.categories.unpair", {"excel_index": 0}),
]


def held_task_harness() -> tuple[DispatchHarness, QueuedExecutor]:
    """Return a harness whose first ``session.load_qif`` task is held pending."""
    executor = QueuedExecutor()
    services = SidecarServices(
        load_qif=qif_loader_returning(bank_rows()[:1], ParseStats())
    )
    harness = make_dispatch_harness(services, executor)
    harness.send("session.load_qif", {"path": "a.qif"}, request_id=100)
    assert harness.context.tasks.is_busy
    return harness, executor


def test_busy_rejects_long_running_and_session_methods() -> None:
    """While a task is registered every non-control method returns -32007."""
    # Arrange
    harness, _ = held_task_harness()

    # Act
    # Send each gated method once, with distinct ids, and collect the answers.
    answers = [
        harness.send(method, params, request_id=i)
        for i, (method, params) in enumerate(BUSY_REQUESTS)
    ]

    # Assert
    assert [a["error"]["code"] for a in answers] == [-32007] * len(BUSY_REQUESTS)
    assert {a["error"]["message"] for a in answers} == {"busy"}


CATEGORY_REQUESTS: list[tuple[str, JsonObject | None]] = [
    ("categories.definition.status", None),
    ("categories.definition.reload", None),
    ("categories.definition.validation", None),
    ("categories.versions.list", None),
    ("categories.profile.get", None),
    ("categories.profile.set", {"profile": {"schema_version": 1}}),
]


def test_categories_methods_busy_while_task_runs() -> None:
    """Each of the six categories methods returns -32007 while a task runs."""
    # Arrange
    factory = CategoryServicesFactory()
    services = SidecarServices(
        load_qif=qif_loader_returning(bank_rows()[:1], ParseStats()),
        open_category_services=factory,
    )
    harness = make_dispatch_harness(services, QueuedExecutor())
    harness.send("session.load_qif", {"path": "a.qif"}, request_id=100)

    # Act
    # Send each categories method once with a distinct id while the load is held.
    answers = [
        harness.send(method, params, request_id=i)
        for i, (method, params) in enumerate(CATEGORY_REQUESTS)
    ]

    # Assert
    assert [a["error"]["code"] for a in answers] == [-32007] * len(CATEGORY_REQUESTS)
    assert factory.calls == 0


def test_handshake_and_shutdown_construct_no_category_services() -> None:
    """Handshake, ping, and shutdown never call the category services factory."""
    # Arrange
    factory = CategoryServicesFactory()
    harness = make_dispatch_harness(SidecarServices(open_category_services=factory))

    # Act
    harness.send("system.handshake", {"protocol_version": "1.0"}, 1)
    harness.send("system.ping", None, 2)
    harness.send("system.shutdown", None, 3)
    built_before = factory.calls
    harness.send("categories.definition.status", None, 4)
    harness.send("categories.versions.list", None, 5)

    # Assert
    assert built_before == 0
    assert harness.context.state.categories is not None
    assert factory.calls == 1


def test_control_methods_served_while_busy() -> None:
    """Handshake, ping, cancel, and shutdown are served while a task is registered."""
    # Arrange
    harness, executor = held_task_harness()

    # Act
    handshake = harness.send("system.handshake", {"protocol_version": "1.0"}, 1)
    ping = harness.send("system.ping", None, 2)
    unknown = harness.send("task.cancel", {"task_id": "task-9"}, 3)
    cancel = harness.send("task.cancel", {"task_id": "task-1"}, 4)
    shutdown = harness.send("system.shutdown", None, 5)

    # Assert
    assert "result" in handshake and "result" in ping and "result" in shutdown
    assert unknown["error"]["code"] == -32005
    assert cancel["result"] == {"task_id": "task-1", "cancel_requested": True}
    assert executor.run_next() is False
    assert [f["outcome"] for f in finished_of(harness.sink)] == ["cancelled"]


def test_cancel_during_inline_operation_finishes_32006() -> None:
    """A ``task.cancel`` dispatched from inside a running operation finishes it with -32006."""
    # Arrange
    holder: list[DispatchHarness] = []

    def cancel_from_inside() -> None:
        """Dispatch ``task.cancel`` for the running task, as the read loop would."""
        holder[0].send("task.cancel", {"task_id": "task-1"}, request_id=2)

    loader = qif_loader_returning(bank_rows()[:1], ParseStats(), cancel_from_inside)
    harness = make_dispatch_harness(SidecarServices(load_qif=loader))
    holder.append(harness)

    # Act
    harness.send("session.load_qif", {"path": "a.qif"}, request_id=1)

    # Assert
    assert harness.send("system.ping", None, 3)["result"] == {"status": "ok"}
    cancel_answers = [m for m in harness.sink.messages if m.get("id") == 2]
    assert cancel_answers[0]["result"]["cancel_requested"] is True
    (finished,) = finished_of(harness.sink)
    assert finished["outcome"] == "cancelled"
    assert finished["error"] == {"code": -32006, "message": "task_cancelled"}
    assert harness.context.state.data.qif_path is None


@pytest.mark.parametrize("cache_hit", [False, True], ids=["fresh", "cache-hit"])
def test_load_drops_sessions_then_list_returns_32002(
    monkeypatch: pytest.MonkeyPatch, cache_hit: bool
) -> None:
    """A fresh or cached QIF load drops both match sessions; both lists then return -32002."""
    # Arrange
    opened: list[object] = []

    def open_for_read(path: object, **kwargs: object) -> io.StringIO:
        """Record the path and return a new stream of the QIF text."""
        opened.append(path)
        return io.StringIO(QIF_TEXT)

    monkeypatch.setattr(qif_loader, "open_for_read", open_for_read)
    state = SidecarState()
    state.match_session = MatchSession([], [])
    state.category_session = CategoryMatchSession(["Food"], ["Food"])
    # A cache hit needs the same path and a non-empty list already loaded.
    if cache_hit:
        state.data.qif_path = Path("a.qif")
        state.data.qif_txns = bank_rows()[:1]
    harness = make_dispatch_harness(state=state)

    # Act
    harness.send("session.load_qif", {"path": "a.qif"}, request_id=1)
    transactions = harness.send("match.transactions.list", None, 2)
    categories = harness.send("match.categories.list", None, 3)

    # Assert
    (finished,) = finished_of(harness.sink)
    assert finished["outcome"] == "succeeded"
    assert finished["result"]["transaction_count"] == 1
    assert opened == ([] if cache_hit else [Path("a.qif"), Path("a.qif")])
    assert transactions["error"]["code"] == -32002
    assert categories["error"]["code"] == -32002


def test_every_error_message_is_d4_name() -> None:
    """One path per D4 code produces an error object whose message is the D4 name."""

    # Arrange
    def exists(path: Path) -> bool:
        """Report ``exists`` as present and raise for ``boom``."""
        if path == Path("boom"):
            raise RuntimeError("unexpected")
        return path == Path("exists")

    failed_stats = ParseStats(lines_read=1)
    failed_stats.add_error("Parse error: empty")
    services = SidecarServices(
        load_qif=qif_loader_returning([], failed_stats), path_exists=exists
    )
    executor = QueuedExecutor()
    harness = make_dispatch_harness(services, executor)
    bad_line = MessageReader(input_stream(b"{")).read()
    assert bad_line is not None

    # Act
    # Each step below produces one D4 code, in the order of the D4 table.
    harness.dispatcher.handle(bad_line)
    harness.dispatcher.dispatch_value([])
    harness.send("system.pong", None, 1)
    harness.send("system.ping", {"x": 1}, 2)
    harness.send("convert.run", {"input_path": "i", "output_path": "boom"}, 3)
    harness.send("system.handshake", {"protocol_version": "9.0"}, 4)
    harness.send("match.transactions.list", None, 5)
    harness.send("convert.run", {"input_path": "i", "output_path": "exists"}, 6)
    harness.send("session.load_qif", {"path": "bad.qif"}, 7)
    executor.run_next()
    harness.send("task.cancel", {"task_id": "task-99"}, 8)
    harness.send("session.load_qif", {"path": "bad.qif"}, 9)
    harness.send("match.categories.list", None, 10)
    harness.send("task.cancel", {"task_id": "task-2"}, 11)

    # Assert
    errors: dict[int, str] = {}
    # Gather the error objects of responses and of task.finished notifications.
    for message in harness.sink.messages:
        error = message.get("error") or message.get("params", {}).get("error")
        if error is not None:
            errors[error["code"]] = error["message"]
    assert sorted(errors) == sorted(ERROR_NAMES)
    assert errors == ERROR_NAMES
