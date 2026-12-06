"""Tests for ``quicken_helper.sidecar.order_sync_handlers`` and ``order_sync_login``.

Handlers run through ``make_handler_context`` with the inline executor over an
in-memory orders database (``memory_backend``), an ``InMemoryCredentialStore``,
and a settings fake that applies changes with the real validation and the
child 1 retailer password policy. Every capture, order identifier, user name,
and password is synthetic.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from categories_fakes import storage_unavailable_error
from orders_harness import FIXED_TIME, MemoryBackend, memory_backend
from sidecar_harness import RecordingWriter, finished_of, make_handler_context

from quicken_helper.credentials.policy import apply_retailer_password_policy
from quicken_helper.credentials.store import (
    CredentialKey,
    InMemoryCredentialStore,
    retailer_password_key,
)
from quicken_helper.orders.adapters.sync_history import SyncHistoryRepository
from quicken_helper.settings.model import Settings
from quicken_helper.settings.store import SettingsSnapshot
from quicken_helper.settings.validation import apply_changes
from quicken_helper.sidecar.context import (
    HandlerContext,
    OrdersBackend,
    SidecarServices,
)
from quicken_helper.sidecar.framing import JsonObject, RpcError
from quicken_helper.sidecar.order_sync_handlers import ORDER_SYNC_HANDLERS
from quicken_helper.sidecar.order_sync_login import retailer_username_key
from quicken_helper.sidecar.tasks import DeferredStart

CAPTURED_AT = "2026-01-20T09:30:00+00:00"
USER = "synthetic-user"
VAULT_VALUE = "synthetic-password"
O1, O2 = "SYN-ORDER-0001", "SYN-ORDER-0002"
HANDLER_LOGGER = "quicken_helper.sidecar.order_sync_handlers"
COUNT_KEYS = {
    "orders_parsed",
    "orders_created",
    "orders_updated",
    "orders_unchanged",
    "orders_before_start_date",
    "orders_not_imported",
}


def number(value: object) -> str:
    """Mark a ``Decimal`` so that ``encode`` writes it as a bare JSON number."""
    return f"@@{value}@@"


def encode(payload: object) -> str:
    """Return JSON text in which every ``Decimal`` is a JSON number literal."""
    return json.dumps(payload, default=number).replace('"@@', "").replace('@@"', "")


def target_order(
    order_number: str, placed: str = "2026-01-15", subtotal: str = "6.00"
) -> dict[str, object]:
    """Return a synthetic Target order; a subtotal other than 6.00 fails reconciliation."""
    total = Decimal(subtotal) + Decimal("0.25")
    return {
        "order_number": order_number,
        "placed_date": placed,
        "order_status": "DELIVERED",
        "order_lines": [
            {
                "item_title": "Example Widget 6 PK",
                "quantity": 1,
                "line_total": Decimal("4.00"),
            },
            {
                "item_title": "Example Soda",
                "quantity": 2,
                "line_total": Decimal("2.00"),
            },
        ],
        "order_summary": {
            "subtotal": Decimal(subtotal),
            "total_tax": Decimal("0.25"),
            "shipping_total": Decimal("0.00"),
            "grand_total": total,
        },
        "payment_transactions": [{"amount": total, "transaction_date": placed}],
    }


def history_capture(*orders: dict[str, object]) -> JsonObject:
    """Return a Target order-history capture envelope holding ``orders``."""
    return {
        "kind": "json",
        "rule": "order_history",
        "body": encode({"orders": list(orders)}),
    }


# A detail capture whose order lacks every required key except its identifier.
BAD_CAPTURE: JsonObject = {
    "kind": "json",
    "rule": "order_detail",
    "body": encode({"order": {"order_number": "SYN-ORDER-0009"}}),
}


def submit_params(*captures: JsonObject, retailer: str = "target") -> JsonObject:
    """Return ``orders.sync.submit`` params with the given capture envelopes."""
    return {
        "retailer": retailer,
        "captured_at": CAPTURED_AT,
        "captures": list(captures),
    }


class FlakyStore(InMemoryCredentialStore):
    """An in-memory store that becomes unreachable after its first read."""

    def get(self, key: CredentialKey) -> str | None:
        """Answer the first read, then mark the store unavailable."""
        value = super().get(key)
        self.unavailable = True
        return value


@dataclass
class Rig:
    """The handler context and the fakes behind its services.

    Attributes:
        memory: The in-memory orders backend and database.
        store: The credential store returned by the services.
        settings: The current settings, read at call time.
        updates: Every change set passed to ``update_settings``.
        overrides: Service fields replaced for one test.
    """

    memory: MemoryBackend
    store: InMemoryCredentialStore = field(default_factory=InMemoryCredentialStore)
    settings: Settings = field(default_factory=Settings)
    updates: list[Mapping[str, object]] = field(
        default_factory=list[Mapping[str, object]]
    )
    overrides: dict[str, Any] = field(default_factory=dict[str, Any])

    def update(self, changes: Mapping[str, object]) -> SettingsSnapshot:
        """Apply ``changes`` with validation and the retailer password policy."""
        self.updates.append(changes)
        previous = self.settings
        self.settings = apply_changes(previous, changes)
        apply_retailer_password_policy(self.store, previous, self.settings)
        return SettingsSnapshot(self.settings, "file", ())

    def context(self) -> tuple[HandlerContext, RecordingWriter]:
        """Return a handler context over the fakes and its recording sink."""
        fields: dict[str, Any] = {
            "orders_backend": lambda: self.memory.backend,
            "sync_history": lambda: SyncHistoryRepository(
                self.memory.database, clock=lambda: FIXED_TIME
            ),
            "credential_store": lambda: self.store,
            "read_settings": lambda: SettingsSnapshot(self.settings, "file", ()),
            "update_settings": self.update,
            **self.overrides,
        }
        return make_handler_context(SidecarServices(**fields))

    def call(self, method: str, params: JsonObject) -> JsonObject:
        """Call a synchronous method and return its result."""
        result = ORDER_SYNC_HANDLERS[method](self.context()[0], params)
        assert not isinstance(result, DeferredStart), f"{method} is synchronous"
        return result

    def submit(self, params: JsonObject) -> tuple[dict[str, Any], RecordingWriter]:
        """Run ``orders.sync.submit`` to completion; return finished params and sink."""
        context, sink = self.context()
        started = ORDER_SYNC_HANDLERS["orders.sync.submit"](context, params)
        assert isinstance(started, DeferredStart), "submit is long-running"
        started.start()
        return finished_of(sink)[-1], sink


@pytest.fixture
def rig() -> Iterator[Rig]:
    """Yield a rig over a new in-memory database and dispose the engine after."""
    created = Rig(memory_backend())
    yield created
    created.memory.database.engine.dispose()


def stored_ids(rig: Rig) -> list[str]:
    """Return the identifiers of every stored order, sorted."""
    return sorted(order.order_id for order in rig.memory.backend.orders.list_orders())


def test_submit_imports_and_reports_counts(rig: Rig) -> None:
    """A valid submission imports both orders and reports the seven counts."""
    # Arrange
    params = submit_params(history_capture(target_order(O1), target_order(O2)))

    # Act
    finished, _ = rig.submit(params)

    # Assert
    assert finished["outcome"] == "succeeded"
    assert finished["result"] == {
        "retailer": "target",
        "orders_parsed": 2,
        "orders_created": 2,
        "orders_updated": 0,
        "orders_unchanged": 0,
        "orders_before_start_date": 0,
        "orders_not_imported": 0,
        "not_imported": [],
    }
    assert stored_ids(rig) == [O1, O2]


@pytest.mark.parametrize("bad_first", [False, True], ids=["bad_last", "bad_first"])
def test_submit_unknown_shape_fails_task_and_stores_nothing(
    rig: Rig, caplog: pytest.LogCaptureFixture, bad_first: bool
) -> None:
    """An unknown shape fails with exact data, stores nothing, and logs one warning."""
    # Arrange
    caplog.set_level(logging.DEBUG)
    good = history_capture(target_order(O1), target_order(O2))
    captures = (BAD_CAPTURE, good) if bad_first else (good, BAD_CAPTURE)
    params = submit_params(*captures)

    # Act
    finished, _ = rig.submit(params)

    # Assert
    assert finished["outcome"] == "failed"
    assert finished["error"]["code"] == -32004
    assert finished["error"]["data"] == {
        "retailer": "target",
        "reason": "unknown_shape",
        "rule": "order_detail",
    }
    assert stored_ids(rig) == []
    target_row = rig.call("orders.sync.status", {})["retailers"][0]
    assert target_row["last_error"] == {
        "code": -32004,
        "reason": "unknown_shape",
        "rule": "order_detail",
    }
    shape = SyncHistoryRepository(rig.memory.database, clock=lambda: FIXED_TIME)
    report = shape.read_all()[0].last_error_shape
    assert report is not None and len(report) > 0
    assert "SYN-ORDER-0009" not in json.dumps(report)
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert warnings[0].name == HANDLER_LOGGER
    assert json.dumps(list(report)) in warnings[0].getMessage()


def test_submit_undecodable_page_stores_empty_shape_report(rig: Rig) -> None:
    """A Walmart page without its embedded block fails with an empty shape report."""
    # Arrange
    page = {"kind": "html", "rule": "order_document", "body": "<html>synthetic</html>"}

    # Act
    finished, _ = rig.submit(submit_params(page, retailer="walmart"))

    # Assert
    assert finished["error"]["data"] == {
        "retailer": "walmart",
        "reason": "unknown_shape",
        "rule": "order_document",
    }
    history = SyncHistoryRepository(rig.memory.database, clock=lambda: FIXED_TIME)
    assert history.read_all()[1].last_error_shape == ()


def test_submit_unknown_rule_fails_task(rig: Rig) -> None:
    """A capture rule outside the retailer's rules fails the task and stores nothing."""
    # Arrange
    capture = history_capture(target_order(O1))
    capture["rule"] = "example_rule"

    # Act
    finished, _ = rig.submit(submit_params(capture))

    # Assert
    assert finished["error"]["code"] == -32004
    assert finished["error"]["data"] == {
        "retailer": "target",
        "reason": "unknown_rule",
        "rule": "example_rule",
    }
    assert stored_ids(rig) == []


def test_submit_skips_orders_before_start_date_default(rig: Rig) -> None:
    """With empty settings the start date is 2025-01-01; an earlier order is skipped."""
    # Arrange
    params = submit_params(
        history_capture(
            target_order(O1, placed="2024-12-31"), target_order(O2, placed="2025-01-01")
        )
    )

    # Act
    finished, _ = rig.submit(params)

    # Assert
    assert Settings().orders.sync_start_date == date(2025, 1, 1)
    assert finished["result"]["orders_before_start_date"] == 1
    assert finished["result"]["orders_created"] == 1
    assert stored_ids(rig) == [O2]


def test_submit_twice_creates_no_additional_order(rig: Rig) -> None:
    """Submitting the same captures twice reports no created order the second time."""
    # Arrange
    params = submit_params(history_capture(target_order(O1), target_order(O2)))

    # Act
    rig.submit(params)
    second, _ = rig.submit(params)

    # Assert
    assert second["result"]["orders_created"] == 0
    assert second["result"]["orders_unchanged"] == 2
    assert stored_ids(rig) == [O1, O2]


def test_submit_reports_unreconciled_order_and_stores_the_rest(rig: Rig) -> None:
    """A subtotal mismatch is reported and not stored; the other order is stored."""
    # Arrange
    params = submit_params(
        history_capture(target_order(O1), target_order(O2, subtotal="9.00"))
    )

    # Act
    finished, _ = rig.submit(params)

    # Assert
    result = finished["result"]
    assert stored_ids(rig) == [O1]
    assert (result["orders_parsed"], result["orders_not_imported"]) == (2, 1)
    assert result["not_imported"] == [
        {
            "order_identifier": O2,
            "reason": "items_subtotal",
            "flags": [],
            "stated": {
                "subtotal": "9.00",
                "tax": "0.25",
                "shipping": "0.00",
                "fees": None,
                "discounts": None,
                "total": "9.25",
            },
        }
    ]


def test_submit_history_success_and_failure(rig: Rig) -> None:
    """A success records time and counts; a failure keeps them; a success clears the error."""
    # Arrange
    good = submit_params(history_capture(target_order(O1)))
    bad = submit_params(BAD_CAPTURE)

    # Act
    rig.submit(good)
    after_success = rig.call("orders.sync.status", {})["retailers"][0]
    rig.submit(bad)
    after_failure = rig.call("orders.sync.status", {})["retailers"][0]
    rig.submit(good)
    after_recovery = rig.call("orders.sync.status", {})["retailers"][0]

    # Assert
    assert after_success["last_success_at"] == CAPTURED_AT
    assert after_success["last_result"]["orders_created"] == 1
    assert after_success["last_error"] is None
    assert after_failure["last_success_at"] == CAPTURED_AT
    assert after_failure["last_result"] == after_success["last_result"]
    assert after_failure["last_error"]["reason"] == "unknown_shape"
    assert after_recovery["last_error"] is None


def test_status_returns_last_not_imported_entries(rig: Rig) -> None:
    """The status of the submitted retailer lists the stored not-imported entries."""
    # Arrange
    rig.submit(
        submit_params(
            history_capture(target_order(O1), target_order(O2, "2026-01-15", "9.00"))
        )
    )

    # Act
    target_row, walmart_row = rig.call("orders.sync.status", {})["retailers"]

    # Assert
    entries = target_row["last_result"]["not_imported"]
    assert [entry["order_identifier"] for entry in entries] == [O2]
    assert entries[0]["reason"] == "items_subtotal"
    assert walmart_row["last_result"] is None


def test_submit_progress_holds_counts_and_finished_holds_counts_and_report(
    rig: Rig,
) -> None:
    """Progress holds enumerated values only; finished holds counts, retailer, report."""
    # Arrange
    params = submit_params(
        history_capture(target_order(O1), target_order(O2, "2026-01-15", "9.00"))
    )

    # Act
    finished, sink = rig.submit(params)

    # Assert
    # Collect the params of every progress notification the task wrote.
    progress = [
        m["params"] for m in sink.messages if m.get("method") == "task.progress"
    ]
    assert progress, "the import reports progress"
    assert all(set(p) == {"task_id", "fraction", "message"} for p in progress)
    assert {p["message"] for p in progress} == {"Importing orders"}
    assert set(finished["result"]) == COUNT_KEYS | {"retailer", "not_imported"}
    assert all(
        set(entry) == {"order_identifier", "reason", "flags", "stated"}
        for entry in finished["result"]["not_imported"]
    )
    written = json.dumps(sink.messages)
    assert '"path"' not in written
    assert "Example Widget" not in written


def test_status_defaults_with_empty_settings_and_store(rig: Rig) -> None:
    """With empty settings and store, each retailer reports defaults and no login."""
    # Arrange / Act
    result = rig.call("orders.sync.status", {})

    # Assert
    # Both retailers report the same default row, in identifier order.
    assert result == {
        "retailers": [
            {
                "retailer": retailer,
                "last_success_at": None,
                "last_result": None,
                "last_error": None,
                "sync_start_date": "2025-01-01",
                "store_password": False,
                "login_stored": False,
            }
            for retailer in ("target", "walmart")
        ]
    }


def test_set_login_updates_store_password_and_writes_both_keys_for_named_retailer_only(
    rig: Rig,
) -> None:
    """``set_login`` turns the named opt-in on, then stores both values for it only."""
    # Arrange
    params = {"retailer": "target", "username": USER, "password": VAULT_VALUE}

    # Act
    result = rig.call("orders.sync.set_login", params)

    # Assert
    assert result == {"stored": True}
    assert rig.updates == [{"retailers": {"target": {"store_password": True}}}]
    assert rig.store.get(retailer_password_key("target")) == VAULT_VALUE
    assert rig.store.get(retailer_username_key("target")) == USER
    assert rig.store.get(retailer_password_key("walmart")) is None
    assert rig.store.get(retailer_username_key("walmart")) is None
    assert rig.settings.retailers.walmart.store_password is False
    statuses = rig.call("orders.sync.status", {})["retailers"]
    assert [(s["store_password"], s["login_stored"]) for s in statuses] == [
        (True, True),
        (False, False),
    ]


def test_clear_login_turns_store_password_off_and_succeeds_when_empty(rig: Rig) -> None:
    """``clear_login`` turns the opt-in off, deletes both values, and succeeds when empty."""
    # Arrange
    rig.call(
        "orders.sync.set_login",
        {"retailer": "target", "username": USER, "password": VAULT_VALUE},
    )

    # Act
    cleared = rig.call("orders.sync.clear_login", {"retailer": "target"})
    empty = rig.call("orders.sync.clear_login", {"retailer": "walmart"})

    # Assert
    assert cleared == {"cleared": True}
    assert empty == {"cleared": True}
    assert rig.updates[1] == {"retailers": {"target": {"store_password": False}}}
    assert rig.settings.retailers.target.store_password is False
    assert rig.store.get(retailer_password_key("target")) is None
    assert rig.store.get(retailer_username_key("target")) is None


def test_renderer_callable_results_hold_no_secret(rig: Rig) -> None:
    """After ``set_login`` no renderer-callable result holds the user name or password."""
    # Arrange
    login = {"retailer": "walmart", "username": USER, "password": VAULT_VALUE}

    # Act
    results = [
        rig.call("orders.sync.set_login", login),
        rig.call("orders.sync.status", {}),
        rig.call("orders.sync.clear_login", {"retailer": "walmart"}),
    ]

    # Assert
    text = json.dumps(results)
    assert USER not in text
    assert VAULT_VALUE not in text


def test_login_secret_disabled_enabled_and_missing_value(rig: Rig) -> None:
    """The secret is returned only when the opt-in is on and both values are stored."""
    # Arrange
    secret_params = {"retailer": "target"}

    # Act
    before = rig.call("orders.sync.login_secret", secret_params)
    rig.call(
        "orders.sync.set_login",
        {"retailer": "target", "username": USER, "password": VAULT_VALUE},
    )
    enabled = rig.call("orders.sync.login_secret", secret_params)
    rig.store.delete(retailer_username_key("target"))
    missing = rig.call("orders.sync.login_secret", secret_params)
    rig.store.set(retailer_username_key("target"), USER)
    rig.settings = Settings()
    opted_out = rig.call("orders.sync.login_secret", secret_params)

    # Assert
    assert before == {"enabled": False}
    assert enabled == {"enabled": True, "username": USER, "password": VAULT_VALUE}
    assert missing == {"enabled": False}
    assert opted_out == {"enabled": False}


def raise_storage() -> Any:
    """Raise the synthetic storage outage."""
    raise storage_unavailable_error()


def opted_in() -> Settings:
    """Return settings with the Target opt-in turned on."""
    return apply_changes(
        Settings(), {"retailers": {"target": {"store_password": True}}}
    )


STORAGE = {"required": "storage"}
VAULT = {"required": "credential_store"}
LOGIN = {"retailer": "target", "username": USER, "password": VAULT_VALUE}


@pytest.mark.parametrize(
    ("method", "params", "overrides", "store", "expected"),
    [
        (
            "orders.sync.submit",
            "submit",
            {"orders_backend": raise_storage},
            None,
            STORAGE,
        ),
        (
            "orders.sync.submit",
            "submit",
            {"sync_history": raise_storage},
            None,
            STORAGE,
        ),
        ("orders.sync.status", {}, {"sync_history": raise_storage}, None, STORAGE),
        ("orders.sync.status", {}, {}, "down", VAULT),
        ("orders.sync.status", {}, {}, "flaky", VAULT),
        ("orders.sync.login_secret", {"retailer": "target"}, {}, "down", VAULT),
        ("orders.sync.login_secret", {"retailer": "target"}, {}, "flaky", VAULT),
        ("orders.sync.set_login", LOGIN, {}, "down", VAULT),
        ("orders.sync.set_login", LOGIN, {}, "flaky", VAULT),
        ("orders.sync.clear_login", {"retailer": "target"}, {}, "down", VAULT),
        ("orders.sync.clear_login", {"retailer": "target"}, {}, "flaky", VAULT),
    ],
)
def test_each_method_returns_invalid_state_when_dependency_unavailable(
    rig: Rig,
    method: str,
    params: JsonObject | str,
    overrides: dict[str, Callable[[], OrdersBackend]],
    store: str | None,
    expected: dict[str, str],
) -> None:
    """Each method answers -32002 naming the unavailable storage or credential store."""
    # Arrange
    rig.overrides = dict(overrides)
    rig.settings = opted_in()
    # The store is unreachable from the start ("down") or after its probe read.
    if store == "down":
        rig.store = InMemoryCredentialStore(unavailable=True)
    elif store == "flaky":
        rig.store = FlakyStore()
    request = (
        submit_params(history_capture(target_order(O1)))
        if params == "submit"
        else params
    )
    assert isinstance(request, dict)

    # Act
    with pytest.raises(RpcError) as caught:
        ORDER_SYNC_HANDLERS[method](rig.context()[0], request)

    # Assert
    assert caught.value.code == -32002
    assert caught.value.data == expected
    assert stored_ids(rig) == []


def test_handlers_log_no_secret_or_body(
    rig: Rig, caplog: pytest.LogCaptureFixture
) -> None:
    """No log record of the stored-login handlers or the submit path holds a secret or body."""
    # Arrange
    caplog.set_level(logging.DEBUG)

    # Act
    rig.call("orders.sync.set_login", LOGIN)
    rig.call("orders.sync.login_secret", {"retailer": "target"})
    rig.call("orders.sync.status", {})
    rig.submit(submit_params(history_capture(target_order(O1))))
    rig.submit(submit_params(BAD_CAPTURE))
    rig.call("orders.sync.clear_login", {"retailer": "target"})

    # Assert
    messages = [record.getMessage() for record in caplog.records]
    assert any("retailer=target" in message for message in messages)
    # Check each secret or capture fragment against every log message.
    for forbidden in (USER, VAULT_VALUE, "Example Widget", "SYN-ORDER", "order_lines"):
        assert all(forbidden not in message for message in messages), forbidden
