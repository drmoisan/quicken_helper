"""Contract tests of the sidecar protocol v1 against ``contracts/sidecar-protocol/v1/``.

The schemas are read from the repository into a ``referencing.Registry`` and
validated with ``jsonschema`` (a development dependency only). The tests
check that every example file validates against the schema its name selects,
that the contract tree is complete for the D3 surface and the D4 codes, and
that every message the dispatcher writes for all 57 methods and both
notifications validates. Services are in-memory fakes, the orders backend runs
over an in-memory database, and tasks run inline.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Protocol, cast

import pytest
from categories_fakes import CategoryServicesFactory
from categorize_harness import ContractCategorizer
from grocery_handler_support import FakeGroceryService
from jsonschema import Draft202012Validator, ValidationError
from orders_harness import FIXED_TIME, memory_backend, seed
from referencing import Registry
from review_harness import ContractReviewer
from sidecar_harness import (
    ADDED_METHODS,
    CONTRACT_ROOT,
    D3_METHODS,
    QueuedExecutor,
    RecordingWriter,
    excel_loader,
    input_stream,
    load_schema_registry,
    read_json,
)

from quicken_helper.controllers.conversion_pipeline import ConversionContext
from quicken_helper.controllers.data_session import DataSession
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.controllers.task_runner import InlineExecutor, TaskRunner
from quicken_helper.credentials.store import InMemoryCredentialStore
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.data_model.q_wrapper import QTransaction
from quicken_helper.grocery.analysis import GroceryAnalysisService
from quicken_helper.orders.adapters.amazon.adapter import AmazonImportResult
from quicken_helper.orders.adapters.sync_history import SyncHistoryRepository
from quicken_helper.orders.qif_source import QifTransactionSource
from quicken_helper.settings.model import DEFAULT_SETTINGS
from quicken_helper.settings.store import SettingsSnapshot
from quicken_helper.settings.validation import apply_changes
from quicken_helper.sidecar.context import HandlerContext, SidecarServices, SidecarState
from quicken_helper.sidecar.dispatcher import Dispatcher
from quicken_helper.sidecar.framing import (
    ERROR_NAMES,
    JsonObject,
    MessageReader,
    MessageWriter,
)
from quicken_helper.sidecar.tasks import TaskManager
from quicken_helper.storage.migrations import SchemaVersion
from quicken_helper.storage.selection import StorageStatus
from quicken_helper.utilities.progress import (
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)
from tests.orders.strategies import ORDER_ID, RETAILER, matching_order

BASE_URI = "https://quicken-helper.invalid/contracts/sidecar-protocol/v1/"
EXAMPLES = sorted((CONTRACT_ROOT / "examples").glob("*.json"))
CATEGORY_PROFILE: JsonObject = {
    "schema_version": 1,
    "children": [{"label": "child-1", "gender": "female", "birth_date": "2016-03-14"}],
    "celebration_dates": [{"month": 9, "day": 10}],
}
LONG_RUNNING = (
    "categorize.run",
    "convert.run",
    "grocery.analysis.run",
    "match.categories.run",
    "match.transactions.run",
    "orders.amazon.import",
    "orders.match.run",
    "orders.receipts.import",
    "orders.sync.submit",
    "probe.run",
    "review.splits.build",
    "session.load_excel",
    "session.load_qif",
    "session.save",
)
NOTIFICATIONS = ("task.finished", "task.progress")
# The bucket amounts of the grocery report, which cross the protocol as decimals.
MONEY_FIELDS = ("subtotal", "necessary", "premium", "discretionary")
# The example-name prefixes of the order sync and receipt methods (issue 69).
ORDER_SYNC_PREFIXES = ("orders.sync.", "orders.receipts.")
# A dotted name with an alphabetic last label, such as a host name.
HOST_LIKE = re.compile(r"\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b", re.IGNORECASE)
RECEIPT_TEXT = (
    "EXAMPLE MARKET\n2026-01-15\nExample Widget 6 PK 4.00\nSUBTOTAL 4.00\nTOTAL 4.00"
)
LOGIN: JsonObject = {
    "retailer": "target",
    "username": "synthetic-user",
    "password": "synthetic-password",
}


def target_capture_order(order_number: str, subtotal: str) -> JsonObject:
    """Return a synthetic Target order of 4.00; another subtotal fails reconciliation."""
    return {
        "order_number": order_number,
        "placed_date": "2026-01-15",
        "order_status": "DELIVERED",
        "order_lines": [
            {"item_title": "Example Widget", "quantity": 1, "line_total": 4.0}
        ],
        "order_summary": {
            "subtotal": float(subtotal),
            "total_tax": 0.0,
            "shipping_total": 0.0,
            "grand_total": float(subtotal),
        },
        "payment_transactions": [
            {"amount": float(subtotal), "transaction_date": "2026-01-15"}
        ],
    }


class SchemaValidator(Protocol):
    """Typed view of the ``jsonschema`` validator method used here."""

    def iter_errors(self, instance: object) -> Iterator[ValidationError]:
        """Yield every validation error of ``instance``."""
        ...


@pytest.fixture(scope="module")
def registry() -> Registry[Any]:
    """Return the registry of every v1 schema, read once per module."""
    return load_schema_registry()


def schema_errors(registry: Registry[Any], uri: str, instance: object) -> list[str]:
    """Return the messages of every error of ``instance`` against the schema at ``uri``."""
    validator = cast(
        "SchemaValidator", Draft202012Validator({"$ref": uri}, registry=registry)
    )
    # Collect each error with the path of the failing value for a clear report.
    return [
        f"{list(error.absolute_path)}: {error.message}"
        for error in validator.iter_errors(instance)
    ]


def example_schema_uri(name: str) -> str:
    """Return the schema URI that the example file ``name`` is validated against.

    Rule: ``error.<code>`` -> the error response envelope;
    ``task.progress.notification`` and ``task.finished.<outcome>`` -> the
    notification schema; ``<method>.<kind>`` -> ``$defs/<kind>`` of the
    method schema, where ``kind`` is ``request``, ``response``, or
    ``finished``.
    """
    stem = name.removesuffix(".json")
    # Route by the file name prefix; the method form is the remaining case.
    if stem.startswith("error."):
        return BASE_URI + "envelope.schema.json#/$defs/error_response"
    if stem == "task.progress.notification":
        return BASE_URI + "notifications/task.progress.schema.json"
    if stem.startswith("task.finished."):
        return BASE_URI + "notifications/task.finished.schema.json"
    method, kind = stem.rsplit(".", 1)
    return f"{BASE_URI}methods/{method}.schema.json#/$defs/{kind}"


@pytest.mark.parametrize("path", EXAMPLES, ids=[p.name for p in EXAMPLES])
def test_every_example_validates(registry: Registry[Any], path: Path) -> None:
    """Each example file validates against the schema selected by its name."""
    # Arrange
    instance = read_json(path)

    # Act
    errors = schema_errors(registry, example_schema_uri(path.name), instance)

    # Assert
    assert errors == []


def test_contract_completeness() -> None:
    """Every D3 method and notification has its schema and examples; every D4 code an example."""
    # Arrange
    names = {path.name for path in EXAMPLES}
    expected: set[str] = set()
    # Each method needs a schema, a request and a response example, and for a
    # long-running method a finished example and a finished_result definition.
    for method in D3_METHODS:
        method_schema = read_json(CONTRACT_ROOT / "methods" / f"{method}.schema.json")
        defs = set(method_schema["$defs"])
        assert {"params", "result", "request", "response"} <= defs, method
        assert ("finished_result" in defs) == (method in LONG_RUNNING), method
        expected |= {f"{method}.request.json", f"{method}.response.json"}
        if method in LONG_RUNNING:
            expected.add(f"{method}.finished.json")
    # Each notification needs a schema; each D4 code needs an error example.
    for notification in NOTIFICATIONS:
        assert (
            CONTRACT_ROOT / "notifications" / f"{notification}.schema.json"
        ).is_file()
    expected.add("task.progress.notification.json")
    expected |= {
        f"task.finished.{o}.json" for o in ("succeeded", "failed", "cancelled")
    }
    expected |= {f"error.{-code}.json" for code in ERROR_NAMES}

    # Act
    missing = expected - names
    unexpected = names - expected

    # Assert
    assert missing == set()
    assert unexpected == set()
    assert len(list(CONTRACT_ROOT.rglob("*.schema.json"))) == 63


def committing_loader(
    txns: list[ITransaction], stats: ParseStats, hook: Callable[[], None]
) -> Callable[[DataSession, Path, str, ProgressReporter, CancellationToken], Any]:
    """Return a fake ``load_qif``; for ``cancel.qif`` it runs ``hook`` and checks the token."""

    def load(
        session: DataSession,
        path: Path,
        encoding: str,
        progress: ProgressReporter,
        token: CancellationToken,
    ) -> list[ITransaction]:
        """Report progress and commit the fixed result, or cancel itself first."""
        progress.start(2, label="Parsing")
        # Only the cancel scenario sends task.cancel from inside the operation.
        if path == Path("cancel.qif"):
            hook()
            check_cancelled(token)
        progress.advance(2)
        session.qif_path, session.qif_txns, session.qif_stats = path, txns, stats
        return txns

    return load


def amazon_import(
    path: str, progress: ProgressReporter, token: CancellationToken
) -> AmazonImportResult:
    """Fake ``import_amazon_export``: report one file and return fixed counts."""
    progress.start(1, label="Reading Amazon export")
    check_cancelled(token)
    progress.advance()
    progress.finish()
    return AmazonImportResult(
        orders_imported=1,
        items_imported=2,
        charges_imported=1,
        skipped_before_start_count=0,
        cancelled_row_count=0,
        orphan_refund_count=0,
        skipped_non_usd_count=0,
        flagged_order_count=1,
        flags={"unshipped_items": 1},
        ignored_files=("Digital Items.csv",),
        unrecognized_columns=(),
    )


def output_exists(path: Path) -> bool:
    """Report ``exists`` as present; raise an unexpected error for ``boom``."""
    if path == Path("boom"):
        raise RuntimeError("unexpected")
    return path == Path("exists")


class Session:
    """A dispatcher over fakes that records the method of each request id.

    The services' ``orders_backend`` factory returns the seeded in-memory
    backend, so a rebuild after ``settings.update`` never reaches
    ``default_orders_backend`` or the host storage. The ``open_category_services``
    factory is the in-memory ``CategoryServicesFactory``.

    Attributes:
        dispatcher: The dispatcher under test.
        sink: The recording sink of every written message.
        methods: Request id to method name.
        orders: The in-memory orders backend and the database it owns.
        first_key: The transaction key of the first bank row.
        store: The in-memory credential store of the stored-login methods.
        bank: The bank rows that ``a.qif`` loads.
        categorizer: The categorization service and its drive steps.
        reviewer: The review repository and its drive steps.
        grocery: The recording fake grocery service.
        next_id: The id of the next request.
    """

    def __init__(self, executor: InlineExecutor | QueuedExecutor | None = None) -> None:
        """Wire a dispatcher to fake services and an inline (or given) executor."""
        stats = ParseStats(lines_read=6, transactions_parsed=2)
        bank: list[ITransaction] = [
            QTransaction(
                date=date(2024, 1, 2),
                amount=Decimal("-5"),
                payee="Cafe",
                category="Food",
            ),
            QTransaction(
                date=date(2024, 1, 3),
                amount=Decimal("-9"),
                payee="Shop",
                category="Home",
            ),
        ]
        failed = ParseStats(lines_read=1)
        failed.add_error("Parse error: empty")
        # The orders backend starts syncing on 2024-01-01 and holds one order whose
        # charge equals the first bank row, so orders.match.run pairs the two.
        self.orders = memory_backend(sync_start=date(2024, 1, 1))
        seed(
            self.orders.backend,
            matching_order(order_date=date(2024, 1, 2), charges=("5.00",)),
        )
        loaded = QifTransactionSource.from_transactions(bank, lines_read=6).read()
        self.first_key = loaded.transactions[0].key
        self.store = InMemoryCredentialStore()
        self.bank = bank
        self.categorizer = ContractCategorizer(self.orders.database)
        self.reviewer = ContractReviewer(self.orders.database)
        self.grocery = FakeGroceryService()

        def load_qif(*args: Any) -> list[ITransaction]:
            """Fail ``bad.qif`` with a parse error; load the bank rows otherwise."""
            failing = args[1] == Path("bad.qif")
            loader = committing_loader(
                [] if failing else bank,
                failed if failing else stats,
                self.cancel_first_task,
            )
            return loader(*args)

        services = SidecarServices(
            load_qif=load_qif,
            load_excel=excel_loader,
            run_conversion=lambda request, progress, token: ConversionContext(
                request, ({"payee": "Cafe"},), stats
            ),
            extract_qif_categories=lambda records: ["Food", "Home"],
            extract_excel_categories=lambda path: ["Food", "Travel"],
            apply_excel_splits=lambda session: 0,
            build_matched_only_txns=lambda session: session.bank_txns[:1],
            write_qif=lambda rows, path: None,
            path_exists=output_exists,
            apply_categories_to_excel=lambda session, src, out: out,
            read_settings=lambda: SettingsSnapshot(DEFAULT_SETTINGS, "defaults", ()),
            update_settings=lambda changes: SettingsSnapshot(
                apply_changes(DEFAULT_SETTINGS, changes), "file", ()
            ),
            storage_status=lambda refresh: StorageStatus(
                "sqlite",
                "ready",
                None,
                (SchemaVersion("quicken_helper.storage", 1),),
                "available",
            ),
            orders_backend=lambda: self.orders.backend,
            open_category_services=CategoryServicesFactory(),
            credential_store=lambda: self.store,
            sync_history=lambda: SyncHistoryRepository(
                self.orders.database, clock=lambda: FIXED_TIME
            ),
            import_amazon_export=amazon_import,
            categorization=self.categorizer.provide,
            review_repository=self.reviewer.provide,
            run_probe=lambda qdx, qif, out: ("# QDX Probe (synthetic)", []),
            grocery_service=lambda: cast("GroceryAnalysisService", self.grocery),
        )
        self.sink = RecordingWriter()
        writer = MessageWriter(self.sink)
        runner = TaskRunner(executor if executor is not None else InlineExecutor())
        state = SidecarState(orders_backend=self.orders.backend)
        context = HandlerContext(state, services, TaskManager(runner, writer))
        self.dispatcher = Dispatcher(context, writer)
        self.methods: dict[int, str] = {}
        self.next_id = 1

    def close(self) -> None:
        """Dispose the in-memory database engine of the orders backend."""
        self.orders.database.engine.dispose()

    def send(self, method: str, params: JsonObject | None = None) -> None:
        """Dispatch ``method`` with a new id and remember the id's method."""
        request: JsonObject = {"jsonrpc": "2.0", "id": self.next_id, "method": method}
        if params is not None:
            request["params"] = params
        self.methods[self.next_id] = method
        self.next_id += 1
        self.dispatcher.dispatch_value(request)

    def cancel_first_task(self) -> None:
        """Send ``task.cancel`` for the running task from inside its operation."""
        task_ids = [
            m["result"]["task_id"]
            for m in self.sink.messages
            if "task_id" in m.get("result", {})
            and "cancel_requested" not in m["result"]
        ]
        self.send("task.cancel", {"task_id": task_ids[-1]})


def drive_all_methods(session: Session) -> None:
    """Send each of the 57 methods at least once, in an order that succeeds."""
    target: JsonObject = {
        "retailer": RETAILER,
        "order_id": ORDER_ID,
        "target_kind": "charge",
        "target_position": 0,
    }
    session.send("system.handshake", {"protocol_version": "1.0"})
    session.send("system.ping")
    session.send("categories.definition.status")
    session.send("categories.definition.reload")
    session.send("categories.definition.validation")
    session.send("categories.versions.list")
    session.send("categories.profile.get")
    session.send("categories.profile.set", {"profile": CATEGORY_PROFILE})
    session.send("settings.get")
    session.send(
        "settings.update", {"changes": {"grocery": {"analysis_enabled": False}}}
    )
    session.send("storage.status", {"refresh": True})
    session.send("session.load_qif", {"path": "cancel.qif"})
    session.send("session.load_qif", {"path": "a.qif"})
    # The orders methods read the loaded QIF: the run pairs the seeded charge, the
    # unpair rejects that pair, and the manual pair restores it.
    session.send("orders.list", {})
    session.send("orders.get", {"retailer": RETAILER, "order_id": ORDER_ID})
    session.send("orders.match.run", {})
    session.send("orders.match.list", {})
    session.send("orders.match.unpair", target)
    session.send("orders.match.pair", {**target, "transaction_key": session.first_key})
    # The sync submission stores one order and reports one; the receipts cover a
    # stored import and a flagged one; the login methods run with the opt-in on.
    body = {
        "orders": [
            target_capture_order("SYN-ORDER-0101", "4.00"),
            target_capture_order("SYN-ORDER-0102", "4.50"),
        ]
    }
    capture = {"kind": "json", "rule": "order_history", "body": json.dumps(body)}
    session.send(
        "orders.sync.submit",
        {
            "retailer": "target",
            "captured_at": "2026-01-20T09:30:00+00:00",
            "captures": [capture],
        },
    )
    session.send("orders.sync.set_login", LOGIN)
    session.send("orders.sync.status", {})
    session.send("orders.sync.login_secret", {"retailer": "target"})
    session.send("orders.sync.clear_login", {"retailer": "target"})
    session.send(
        "orders.receipts.import", {"source": {"kind": "text", "text": RECEIPT_TEXT}}
    )
    session.send(
        "orders.receipts.import",
        {
            "source": {
                "kind": "text",
                "text": RECEIPT_TEXT.replace("SUBTOTAL 4", "SUBTOTAL 5"),
            }
        },
    )
    session.send("orders.amazon.import", {"path": "export.zip"})
    session.categorizer.drive(session.send, session.orders.backend, session.bank)
    session.reviewer.drive(session.send, session.orders.backend, session.bank)
    session.send("session.load_excel", {"path": "b.xlsx"})
    session.send("convert.run", {"input_path": "a.qif", "output_path": "o.csv"})
    session.send("probe.run", {"qdx_path": "exists"})
    session.send("grocery.analysis.run", {"date_from": "2026-01-01"})
    session.send("grocery.report.get", {"date_to": "2026-01-31"})
    session.send("grocery.lists.get")
    session.send(
        "grocery.lists.correct",
        {"description": "synthetic item", "classification": "necessary"},
    )
    session.send("grocery.overrides.status")
    session.send("match.transactions.run", {"min_score": 40})
    session.send("match.transactions.unpair", {"bank_index": 1})
    session.send("match.transactions.list", {"include_reasons": True})
    session.send("match.transactions.pair", {"bank_index": 1, "excel_index": 1})
    session.send("match.categories.run", {"threshold": 0.84})
    session.send("match.categories.list", {})
    session.send("match.categories.pair", {"excel_index": 1, "qif_index": 1})
    session.send("match.categories.unpair", {"excel_index": 1})
    session.send("session.save", {"target": "merged_qif", "output_path": "m.qif"})
    session.send(
        "session.save", {"target": "normalized_excel", "output_path": "n.xlsx"}
    )
    session.send("system.shutdown")


def message_schema_uri(
    session: Session, message: JsonObject, tasks: dict[str, str]
) -> str:
    """Return the schema URI of one written message.

    Responses use their method's ``response`` definition, error responses the
    error envelope, ``task.progress`` its notification schema, and
    ``task.finished`` the ``finished`` definition of the method that started
    the task when it succeeded, otherwise the notification schema.
    """
    # Route by the message shape: error, success response, or notification.
    if "error" in message:
        return BASE_URI + "envelope.schema.json#/$defs/error_response"
    if "result" in message:
        method = session.methods[message["id"]]
        return f"{BASE_URI}methods/{method}.schema.json#/$defs/response"
    params = message["params"]
    if message["method"] == "task.finished" and params["outcome"] == "succeeded":
        return (
            f"{BASE_URI}methods/{tasks[params['task_id']]}.schema.json#/$defs/finished"
        )
    return f"{BASE_URI}notifications/{message['method']}.schema.json"


def test_dispatcher_messages_validate(registry: Registry[Any]) -> None:
    """Every response and notification written for all 57 methods validates."""
    # Arrange
    session = Session()

    # Act
    drive_all_methods(session)
    session.close()

    # Assert
    tasks: dict[str, str] = {}
    answered: set[str] = set()
    failures: list[str] = []
    notifications: set[str] = set()
    # Validate each message in write order; a task's start is seen before its finish.
    for message in session.sink.messages:
        if "result" in message:
            method = session.methods[message["id"]]
            answered.add(method)
            if method in LONG_RUNNING:
                tasks[message["result"]["task_id"]] = method
        if "method" in message:
            notifications.add(message["method"])
        uri = message_schema_uri(session, message, tasks)
        failures += [f"{uri}: {e}" for e in schema_errors(registry, uri, message)]
    assert failures == []
    assert answered == set(D3_METHODS)
    assert notifications == set(NOTIFICATIONS)


def test_added_methods_are_in_handshake() -> None:
    """The handshake ``methods`` result lists every method this feature adds."""
    # Arrange
    session = Session()

    # Act
    session.send("system.handshake", {"protocol_version": "1.0"})
    session.close()

    # Assert
    methods = session.sink.messages[-1]["result"]["methods"]
    assert set(ADDED_METHODS) <= set(methods)
    assert len(ADDED_METHODS) == 6
    assert "probe.run" in ADDED_METHODS


def money_properties(node: object) -> Iterator[tuple[str, object]]:
    """Yield ``(name, schema)`` of every property named as a bucket amount under ``node``."""
    if isinstance(node, dict):
        mapping = cast("dict[str, Any]", node)
        properties = cast("dict[str, Any]", mapping.get("properties", {}))
        # Report the bucket-named properties of this object schema.
        for name in MONEY_FIELDS:
            if name in properties:
                yield name, properties[name]
        # Descend into every member, so nested rows and items are reached.
        for value in mapping.values():
            yield from money_properties(value)
    elif isinstance(node, list):
        # A list holds sub-schemas (``allOf``) or plain values; walk each one.
        for value in cast("list[object]", node):
            yield from money_properties(value)


def test_grocery_money_fields_reference_decimal() -> None:
    """Every grocery money field is exactly a ``$ref`` to the common decimal (FR-28)."""
    # Arrange
    decimal_ref = {"$ref": "../common.schema.json#/$defs/decimal"}
    # Read the schema of each grocery method this feature adds.
    schemas = {
        method: read_json(CONTRACT_ROOT / "methods" / f"{method}.schema.json")
        for method in ADDED_METHODS
        if method.startswith("grocery.")
    }
    report = schemas["grocery.report.get"]["$defs"]["result"]["properties"]
    row = report["transactions"]["items"]["properties"]

    # Act
    # ``grocery.lists.get`` is left out of the walk: its ``necessary`` and
    # ``discretionary`` members are the two entry lists, not amounts.
    found = {
        method: list(money_properties(schema))
        for method, schema in schemas.items()
        if method != "grocery.lists.get"
    }

    # Assert
    assert len(schemas) == 5
    assert [report["totals"]["properties"][name] for name in MONEY_FIELDS] == (
        [decimal_ref] * 4
    )
    assert [row[name] for name in MONEY_FIELDS] == [decimal_ref] * 4
    assert len(found["grocery.report.get"]) == 8
    # No bucket-named property of any walked schema is a plain string.
    for method, properties in found.items():
        assert all(schema == decimal_ref for _, schema in properties), method
    lists = schemas["grocery.lists.get"]["$defs"]["result"]["properties"]
    assert lists["necessary"]["type"] == "array"
    assert lists["discretionary"]["type"] == "array"


def test_each_d4_error_response_validates(registry: Registry[Any]) -> None:
    """One produced error per D4 code validates, as a response or a ``task.finished``."""
    # Arrange
    executor = QueuedExecutor()
    session = Session(executor)
    bad_line = MessageReader(input_stream(b"{")).read()
    assert bad_line is not None

    # Act
    # Each step produces one D4 code, in the order of the D4 table.
    session.dispatcher.handle(bad_line)
    session.dispatcher.dispatch_value([])
    session.send("system.pong")
    session.send("system.ping", {"x": 1})
    session.send("convert.run", {"input_path": "i", "output_path": "boom"})
    session.send("system.handshake", {"protocol_version": "3.1"})
    session.send("match.categories.list")
    session.send("convert.run", {"input_path": "i", "output_path": "exists"})
    session.send("session.load_qif", {"path": "bad.qif"})
    executor.run_next()
    session.send("task.cancel", {"task_id": "task-99"})
    session.send("session.load_qif", {"path": "a.qif"})
    session.send("system.ping")
    session.send("match.transactions.list")
    session.send("task.cancel", {"task_id": "task-2"})
    session.close()

    # Assert
    codes: set[int] = set()
    failures: list[str] = []
    # Validate every message that carries an error object, by its envelope.
    for message in session.sink.messages:
        error = message.get("error") or message.get("params", {}).get("error")
        if error is None:
            continue
        codes.add(error["code"])
        uri = (
            BASE_URI + "envelope.schema.json#/$defs/error_response"
            if "error" in message
            else BASE_URI + "notifications/task.finished.schema.json"
        )
        failures += schema_errors(registry, uri, message)
    assert failures == []
    assert codes == set(ERROR_NAMES)


def string_values(value: object, key: str = "") -> Iterator[tuple[str, str]]:
    """Yield ``(key, text)`` for every string in ``value``; a capture body is decoded."""
    # Route by type: a capture body holds JSON text, so its values are walked too.
    if isinstance(value, dict):
        # Walk each member under its own key.
        for name, item in cast("dict[str, object]", value).items():
            yield from string_values(item, name)
    elif isinstance(value, list):
        # Walk each element under the key of the list.
        for item in cast("list[object]", value):
            yield from string_values(item, key)
    elif isinstance(value, str) and key == "body":
        yield from string_values(json.loads(value), key)
    elif isinstance(value, str):
        yield key, value


def test_order_examples_are_synthetic_and_use_reserved_hosts() -> None:
    """Order sync and receipt examples name only reserved hosts and synthetic orders."""
    # Arrange
    paths = [p for p in EXAMPLES if p.name.startswith(ORDER_SYNC_PREFIXES)]

    # Act
    # Collect every string value except the method names of the envelopes.
    values = [
        (key, text)
        for path in paths
        for key, text in string_values(read_json(path))
        if key != "method"
    ]

    # Assert
    assert len(paths) == 14
    # Every dotted host-like token must use a reserved top-level name.
    hosts = [host for _, text in values for host in HOST_LIKE.findall(text)]
    assert all(host.endswith((".invalid", ".example")) for host in hosts), hosts
    identifiers = [
        text for key, text in values if key in {"order_identifier", "order_number"}
    ]
    assert identifiers, "the examples name order identifiers"
    assert all(text.startswith(("SYN-", "receipt-")) for text in identifiers)
