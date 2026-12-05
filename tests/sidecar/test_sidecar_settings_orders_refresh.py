"""Tests that ``settings.update`` discards the cached orders backend.

The ``orders.*`` handlers cache the ``OrdersBackend`` in ``SidecarState``. A
successful ``settings.update`` must drop it, so the next ``orders.*`` request
rebuilds it from the current storage selection and ``orders.sync_start_date``;
a failed update keeps it. The settings services are an in-memory fake, the
backends use in-memory databases disposed by each test, and all values are
synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from datetime import date
from typing import Any

import pytest
from orders_harness import (
    FIXED_TIME,
    O1,
    MemoryBackend,
    error_of,
    loaded,
    memory_backend,
    orders_harness,
    qif_txn,
    seed,
    target,
)
from sidecar_harness import make_dispatch_harness

from quicken_helper.settings.model import OrdersSettings, Settings
from quicken_helper.settings.store import SettingsIOError, SettingsSnapshot
from quicken_helper.settings.validation import FieldError, SettingsValidationError
from quicken_helper.sidecar.context import (
    OrdersBackend,
    SidecarServices,
    SidecarState,
    default_orders_backend,
)
from quicken_helper.sidecar.framing import JsonObject
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import create_memory_database
from tests.orders.strategies import matching_order

SYNC_START = date(2025, 1, 1)
LATE_START = date(2025, 6, 1)
STORAGE_CHANGE: JsonObject = {"changes": {"storage": {"engine": "sqlite"}}}
SYNC_CHANGE: JsonObject = {"changes": {"orders": {"sync_start_date": "2025-06-01"}}}


def snapshot_with(sync_start: date) -> SettingsSnapshot:
    """Return a ``file`` snapshot whose ``orders.sync_start_date`` is ``sync_start``."""
    settings = Settings(orders=OrdersSettings(sync_start_date=sync_start))
    return SettingsSnapshot(settings, "file", ())


class SettingsFake:
    """In-memory settings services for ``read_settings`` and ``update_settings``.

    ``read_settings`` returns the current snapshot. ``update_settings`` raises
    the configured error or replaces the current snapshot with the configured
    next snapshot and returns it. No file is read or written.

    Attributes:
        current: The snapshot returned by ``read_settings``.
        next_snapshot: The snapshot that a successful update makes current.
        error: Raised by ``update_settings`` when set.
    """

    def __init__(
        self,
        *,
        next_snapshot: SettingsSnapshot | None = None,
        error: Exception | None = None,
    ) -> None:
        """Start at sync start 2025-01-01; ``next_snapshot`` defaults to it."""
        self.current = snapshot_with(SYNC_START)
        self.next_snapshot = next_snapshot or self.current
        self.error = error

    def read_settings(self) -> SettingsSnapshot:
        """Return the current snapshot."""
        return self.current

    def update_settings(self, changes: Mapping[str, object]) -> SettingsSnapshot:
        """Fail with the configured error, or make the next snapshot current.

        Args:
            changes: The partial settings document (not inspected).

        Returns:
            SettingsSnapshot: The new current snapshot.

        Raises:
            Exception: The configured error, when set; the snapshot is unchanged.
        """
        del changes
        # A configured error models a validation or write failure, which leaves
        # the stored settings unchanged.
        if self.error is not None:
            raise self.error
        self.current = self.next_snapshot
        return self.current


class CountingFactory:
    """An ``orders_backend`` factory that builds a new in-memory backend per call.

    Attributes:
        built: Every backend built, in call order; ``len(built)`` is the call count.
    """

    def __init__(self) -> None:
        """Start with no backend built."""
        self.built: list[MemoryBackend] = []

    def __call__(self) -> OrdersBackend:
        """Build, record, and return a new in-memory backend."""
        built = memory_backend()
        self.built.append(built)
        return built.backend

    def dispose(self) -> None:
        """Dispose the engine of every backend built."""
        # Each build owns its own in-memory database.
        for built in self.built:
            built.database.engine.dispose()


class SharedFactory:
    """An ``orders_backend`` factory over one shared in-memory database.

    Each call runs ``default_orders_backend`` over the shared database, the
    fake's ``read_settings``, and ``FIXED_TIME``, so a rebuilt backend sees the
    stored orders and the current sync start.

    Attributes:
        settings: The settings fake read at each build.
        database: The shared database; the fixture disposes its engine.
    """

    def __init__(self, settings: SettingsFake) -> None:
        """Create the shared database for ``settings``."""
        self.settings = settings
        self.database = create_memory_database(
            build_registry(), clock=lambda: FIXED_TIME
        )

    def __call__(self) -> OrdersBackend:
        """Build a backend over the shared database and the current settings."""
        return default_orders_backend(
            database=lambda: self.database,
            read_settings=self.settings.read_settings,
            clock=lambda: FIXED_TIME,
        )


def services_for(
    factory: CountingFactory | SharedFactory, settings: SettingsFake
) -> SidecarServices:
    """Return services over the settings fake and ``factory``; defaults elsewhere."""
    return SidecarServices(
        read_settings=settings.read_settings,
        update_settings=settings.update_settings,
        orders_backend=factory,
    )


def statuses(answer: JsonObject) -> list[tuple[str, str]]:
    """Return ``(order_id, match_status)`` of each order of an ``orders.list`` answer."""
    orders: list[dict[str, Any]] = answer["result"]["orders"]
    # One pair per listed order, in list order.
    return [(order["order_id"], order["match_status"]) for order in orders]


@pytest.fixture
def counting() -> Iterator[CountingFactory]:
    """Yield a counting factory; dispose every backend it built after the test."""
    factory = CountingFactory()
    yield factory
    factory.dispose()


@pytest.fixture
def shared() -> Iterator[SharedFactory]:
    """Yield a shared-database factory whose next update moves the sync start to 2025-06-01."""
    factory = SharedFactory(SettingsFake(next_snapshot=snapshot_with(LATE_START)))
    yield factory
    factory.database.engine.dispose()


def test_settings_update_storage_change_rebuilds_orders_backend(
    counting: CountingFactory,
) -> None:
    """A successful storage change makes the next ``orders.*`` request build a new backend."""
    # Arrange
    settings = SettingsFake()
    harness = make_dispatch_harness(
        services=services_for(counting, settings), state=SidecarState()
    )
    harness.send("orders.list", {}, request_id=1)

    # Act
    updated = harness.send("settings.update", STORAGE_CHANGE, request_id=2)
    harness.send("orders.list", {}, request_id=3)

    # Assert
    assert "result" in updated
    assert len(counting.built) == 2


def test_settings_update_sync_start_excludes_order_in_list(
    shared: SharedFactory,
) -> None:
    """After the sync start moves past an order's date, ``orders.list`` reports it excluded."""
    # Arrange
    seed(shared(), matching_order(O1, charges=("20.00",)))
    harness = make_dispatch_harness(
        services=services_for(shared, shared.settings), state=SidecarState()
    )
    before = harness.send("orders.list", {}, request_id=1)

    # Act
    harness.send("settings.update", SYNC_CHANGE, request_id=2)
    after = harness.send("orders.list", {}, request_id=3)

    # Assert
    assert statuses(before) == [(O1, "unmatched")]
    assert statuses(after) == [(O1, "excluded")]


def test_settings_update_sync_start_refuses_pair_with_order_excluded(
    shared: SharedFactory,
) -> None:
    """After the sync start moves past an order's date, pairing it is refused."""
    # Arrange
    backend = shared()
    seed(backend, matching_order(O1, charges=("20.00",)))
    qif = [qif_txn("-20.00")]
    key = loaded(qif)[0].key
    harness = orders_harness(
        backend, qif=qif, services=services_for(shared, shared.settings)
    )

    # Act
    harness.send("settings.update", SYNC_CHANGE, request_id=1)
    answer = harness.send(
        "orders.match.pair", {**target(O1), "transaction_key": key}, request_id=2
    )

    # Assert
    assert "error" in answer, answer.get("result")
    assert error_of(answer)["code"] == -32602
    assert error_of(answer)["data"]["reason"] == "order_excluded"


@pytest.mark.parametrize(
    ("params", "error", "code"),
    [
        (
            SYNC_CHANGE,
            SettingsValidationError(
                (FieldError("orders.sync_start_date", "must be a date"),)
            ),
            -32602,
        ),
        (STORAGE_CHANGE, SettingsIOError("synthetic write failure"), -32003),
        ({"changes": ["storage"]}, None, -32602),
    ],
    ids=["validation-error", "io-error", "non-object-changes"],
)
def test_failed_settings_update_keeps_orders_backend(
    counting: CountingFactory,
    params: JsonObject,
    error: Exception | None,
    code: int,
) -> None:
    """A failed ``settings.update`` returns its error and keeps the cached backend."""
    # Arrange
    settings = SettingsFake(error=error)
    harness = make_dispatch_harness(
        services=services_for(counting, settings), state=SidecarState()
    )
    harness.send("orders.list", {}, request_id=1)

    # Act
    failed = harness.send("settings.update", params, request_id=2)
    harness.send("orders.list", {}, request_id=3)

    # Assert
    assert error_of(failed)["code"] == code
    assert len(counting.built) == 1
