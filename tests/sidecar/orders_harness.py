"""In-memory orders backends and loaded-QIF state for the ``orders.*`` sidecar tests.

This is a plain helper module, not a ``conftest.py``. It provides:

- ``memory_backend``: an ``OrdersBackend`` built by ``default_orders_backend``
  over a new in-memory database (``create_memory_database``) with an injected
  ``sync_start`` and a fixed clock; the caller disposes ``database.engine``.
- ``seed``: upserts orders through the backend.
- ``qif_txn``: a QIF bank transaction of account ``Checking``.
- ``orders_harness``: a dispatcher over a state that holds the backend and,
  optionally, a loaded QIF, writing to a given recording sink.

No helper creates a file, a thread, a network connection, or a child process.
All values are synthetic.
"""

from __future__ import annotations

from concurrent.futures import Executor
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from sidecar_harness import DispatchHarness, RecordingWriter

from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.controllers.task_runner import InlineExecutor, TaskRunner
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.data_model.q_wrapper import QAccount, QTransaction
from quicken_helper.orders.model import Order
from quicken_helper.settings.model import OrdersSettings, Settings
from quicken_helper.settings.store import SettingsSnapshot
from quicken_helper.sidecar.context import (
    HandlerContext,
    OrdersBackend,
    SidecarServices,
    SidecarState,
    default_orders_backend,
)
from quicken_helper.sidecar.dispatcher import Dispatcher
from quicken_helper.sidecar.framing import MessageWriter
from quicken_helper.sidecar.tasks import TaskManager
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import Database, create_memory_database

FIXED_TIME = datetime(2025, 6, 1, 12, 0, tzinfo=UTC)
SYNTHETIC_QIF_PATH = Path("synthetic-orders.qif")


@dataclass(frozen=True)
class MemoryBackend:
    """An in-memory orders backend and the database it owns."""

    backend: OrdersBackend
    database: Database


def memory_backend(sync_start: date = date(2025, 1, 1)) -> MemoryBackend:
    """Return an orders backend over a new in-memory database.

    Args:
        sync_start: The sync start date read through the injected settings.

    Returns:
        MemoryBackend: The backend and its database (dispose ``engine`` after).
    """
    database = create_memory_database(build_registry(), clock=lambda: FIXED_TIME)
    settings = Settings(orders=OrdersSettings(sync_start_date=sync_start))
    backend = default_orders_backend(
        database=lambda: database,
        read_settings=lambda: SettingsSnapshot(settings, "file", ()),
        clock=lambda: FIXED_TIME,
    )
    return MemoryBackend(backend, database)


def seed(backend: OrdersBackend, *orders: Order) -> None:
    """Upsert each order through the backend's repository."""
    # Store every order in its own transaction.
    for order in orders:
        backend.orders.upsert(order)


def qif_txn(
    amount: str,
    txn_date: date | None = date(2025, 3, 4),
    *,
    payee: str = "Synthetic Store",
    category: str = "",
) -> ITransaction:
    """Return a QIF transaction of account ``Checking`` (type ``Bank``).

    Args:
        amount: Signed amount as decimal text.
        txn_date: The date, or ``None`` for an undated transaction.
        payee: The payee; vary it to obtain distinct keys.
        category: The category; ``[Savings]`` makes a transfer.

    Returns:
        ITransaction: The transaction.
    """
    txn = QTransaction(
        account=QAccount(name="Checking", type="Bank"),
        amount=Decimal(amount),
        payee=payee,
        category=category,
    )
    if txn_date is not None:
        txn.date = txn_date
    return txn


def orders_harness(
    backend: OrdersBackend,
    *,
    qif: list[ITransaction] | None = None,
    lines_read: int | None = None,
    sink: RecordingWriter | None = None,
    executor: Executor | None = None,
) -> DispatchHarness:
    """Return a dispatcher over a state that holds ``backend`` and a loaded QIF.

    Args:
        backend: The orders backend placed in the state.
        qif: The loaded QIF transactions, or ``None`` for no loaded QIF.
        lines_read: The loaded line count; five per transaction when ``None``.
        sink: The recording sink; a new one when ``None``.
        executor: The task executor; ``InlineExecutor`` when ``None``.

    Returns:
        DispatchHarness: The dispatcher, its context, and its sink.
    """
    state = SidecarState(orders_backend=backend)
    # A loaded QIF needs only the path, the transactions, and the statistics.
    if qif is not None:
        state.data.qif_path = SYNTHETIC_QIF_PATH
        state.data.qif_txns = qif
        lines = 5 * len(qif) if lines_read is None else lines_read
        state.data.qif_stats = ParseStats(lines_read=lines)
    writer_sink = sink if sink is not None else RecordingWriter()
    writer = MessageWriter(writer_sink)
    runner = TaskRunner(executor if executor is not None else InlineExecutor())
    context = HandlerContext(
        state=state, services=SidecarServices(), tasks=TaskManager(runner, writer)
    )
    return DispatchHarness(Dispatcher(context, writer), context, writer_sink)
