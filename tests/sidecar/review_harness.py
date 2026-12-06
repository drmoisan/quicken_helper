"""In-memory services and a synthetic scenario for the ``review.*`` sidecar tests.

This is a plain helper module, not a ``conftest.py``; it defines no fixture.
It provides:

- ``FakeCategorizationRepository`` and ``FakeCategorization``: the stored
  categorization results, the recorded corrections, and a recording
  ``record_correction``, reached as ``categorization().repository``.
- ``example_order`` and ``pin``: a synthetic order whose item line totals,
  subtotal, total, and single charge reconcile, and a manual match of its
  charge to a loaded QIF transaction.
- ``make_review_rig``: a handler context over an in-memory orders backend, the
  review repository over the same in-memory database, the in-memory category
  services, a settings holder, and a recording sink.
- ``ContractReviewer``: the review repository and the drive steps that
  ``test_sidecar_contract.py`` uses for the seven ``review.*`` methods.

Every value is synthetic (payee ``Example Store``, amount ``-42.10``). No
helper creates a file, a thread, a network connection, or a child process.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from concurrent.futures import Executor
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any, cast

from categories_fakes import CategoryServicesFactory
from orders_harness import (
    FIXED_TIME,
    SYNTHETIC_QIF_PATH,
    MemoryBackend,
    loaded,
    memory_backend,
    qif_txn,
    seed,
)
from sidecar_harness import RecordingWriter, finished_of, make_handler_context

from quicken_helper.categories.model import BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY
from quicken_helper.categorization.matched_items import item_ref
from quicken_helper.categorization.records import ItemResult
from quicken_helper.categorization.service import CategorizationService
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.orders.matching.targets import TargetRef
from quicken_helper.orders.model import Order, OrderCharge, OrderItem
from quicken_helper.settings.model import DEFAULT_SETTINGS, Settings
from quicken_helper.settings.store import SettingsSnapshot
from quicken_helper.settings.validation import apply_changes
from quicken_helper.sidecar.context import (
    HandlerContext,
    OrdersBackend,
    SidecarServices,
    SidecarState,
)
from quicken_helper.sidecar.framing import JsonObject
from quicken_helper.sidecar.handlers_review import REVIEW_HANDLERS
from quicken_helper.sidecar.tasks import DeferredStart
from quicken_helper.splits.repository import SplitReviewRepository
from quicken_helper.storage.database import Database
from tests.orders.strategies import ORDER_DATE, RETAILER

PAYEE = "Example Store"
WIDGET = "Example Widget"
GADGET = "Example Gadget"
ORDER_1 = "SYN-ORDER-0001"
ORDER_2 = "SYN-ORDER-0002"
ORDER_3 = "SYN-ORDER-0003"
# The categorizer's contract order on the second bank row, and its replacement.
CONTRACT_PREVIOUS_ORDER = "SYN-ORDER-0003"
CONTRACT_ORDER = "SYN-ORDER-0004"


class FakeCategorizationRepository:
    """In-memory categorization results and corrections.

    Attributes:
        results: The stored results, of every definition version.
        correction_map: The recorded manual category by item reference.
        recorded: Every ``record_correction`` call as its four arguments.
    """

    def __init__(self) -> None:
        """Start with no results, corrections, or calls."""
        self.results: list[ItemResult] = []
        self.correction_map: dict[str, str] = {}
        self.recorded: list[tuple[str, str, str, str]] = []

    def item_results(
        self, definition_version: str, *, transaction_id: str | None = None
    ) -> tuple[ItemResult, ...]:
        """Return the results of one version, optionally of one transaction."""
        # Keep the results of the version (and of the transaction when given).
        return tuple(
            result
            for result in self.results
            if result.definition_version == definition_version
            and transaction_id in (None, result.transaction_id)
        )

    def corrections(self) -> dict[str, str]:
        """Return a copy of the recorded corrections."""
        return dict(self.correction_map)

    def record_correction(
        self, item_ref: str, description: str, merchant: str, category: str
    ) -> object:
        """Record the call and store the correction, as the categorizer does."""
        self.recorded.append((item_ref, description, merchant, category))
        self.correction_map[item_ref] = category
        return None


@dataclass
class FakeCategorization:
    """Stand-in for ``CategorizationService``; only ``repository`` is read."""

    repository: FakeCategorizationRepository = field(
        default_factory=FakeCategorizationRepository
    )


def example_order(
    order_id: str = ORDER_1, items: tuple[tuple[str, str], ...] = ((WIDGET, "42.10"),)
) -> Order:
    """Return a synthetic order whose line totals, total, and charge reconcile.

    Args:
        order_id: The order identifier.
        items: ``(description, line total)`` per item, in position order.

    Returns:
        The order with one charge equal to the sum of the line totals.
    """
    # One item per description with its line total; no tax, fees, or refunds.
    order_items = tuple(
        OrderItem(
            description=description,
            quantity=Decimal(1),
            unit_price=None,
            line_total=Decimal(amount),
            item_tax=None,
            returned=False,
        )
        for description, amount in items
    )
    total = sum((Decimal(amount) for _, amount in items), Decimal("0.00"))
    return Order(
        retailer=RETAILER,
        order_id=order_id,
        order_date=ORDER_DATE,
        items=order_items,
        charges=(OrderCharge(amount=total, charge_date=None),),
        refunds=(),
        subtotal=total,
        tax=None,
        shipping=None,
        fees=None,
        discounts=None,
        total=total,
        charges_complete=True,
    )


def pin(
    backend: OrdersBackend, order_id: str, qif: list[ITransaction], index: int
) -> str:
    """Match the charge of ``order_id`` to the loaded transaction at ``index``.

    Returns:
        The key of the matched transaction.
    """
    transaction = loaded(qif)[index]
    backend.matches.pin(TargetRef(RETAILER, order_id, "charge", 0), transaction)
    return transaction.key


@dataclass
class ReviewRig:
    """A handler context over the review scenario and its collaborators.

    Attributes:
        context: The handler context given to every handler.
        sink: The sink of every notification.
        orders: The in-memory orders backend and its database.
        categorization: The fake categorization service.
        categories: The category services factory.
        settings: The current settings, changed by ``update_settings``.
        qif: The loaded (or loadable) QIF transactions.
        version: The version of the active category definition.
        category: A category name of the active definition.
        other_category: A second category name of the active definition.
    """

    context: HandlerContext
    sink: RecordingWriter
    orders: MemoryBackend
    categorization: FakeCategorization
    categories: CategoryServicesFactory
    settings: list[Settings]
    qif: list[ITransaction]
    version: str
    category: str
    other_category: str

    def call(self, method: str, params: JsonObject | None = None) -> Any:
        """Call the handler of ``method`` and return its result."""
        return REVIEW_HANDLERS[method](self.context, params or {})

    def decide(
        self, order_id: str, position: int, category: str | None, **extra: Any
    ) -> str:
        """Store a categorization result for one item and return its reference."""
        reference = item_ref(RETAILER, order_id, position)
        self.categorization.repository.results.append(
            ItemResult(
                item_ref=reference,
                definition_version=self.version,
                run_id="run-0001",
                transaction_id="",
                category=category,
                **extra,
            )
        )
        return reference

    def add(self, order: Order, index: int, *categories: str | None) -> str:
        """Store ``order``, match it to QIF row ``index``, and categorize its items.

        Returns:
            The key of the matched transaction.
        """
        seed(self.orders.backend, order)
        # One result per item, in position order.
        for position, category in enumerate(categories):
            self.decide(order.order_id, position, category)
        return pin(self.orders.backend, order.order_id, self.qif, index)

    def build(self, params: JsonObject | None = None) -> dict[str, Any]:
        """Start ``review.splits.build`` and return its ``task.finished`` params."""
        deferred = self.call("review.splits.build", params)
        assert isinstance(deferred, DeferredStart)
        deferred.start()
        return finished_of(self.sink)[-1]

    def close(self) -> None:
        """Dispose the in-memory database engine."""
        self.orders.database.engine.dispose()


def plain_repository(memory: MemoryBackend) -> SplitReviewRepository:
    """Return a review repository over the rig database with the fixed clock."""
    return SplitReviewRepository(memory.database, clock=lambda: FIXED_TIME)


def make_review_rig(
    *amounts: str,
    qif_loaded: bool = True,
    executor: Executor | None = None,
    repository: Callable[[MemoryBackend], SplitReviewRepository] | None = None,
) -> ReviewRig:
    """Return a rig whose QIF file holds one outflow per amount.

    Args:
        amounts: The signed amounts of the QIF rows; ``-42.10`` when none.
        qif_loaded: Whether the session holds the loaded QIF.
        executor: The task executor; ``InlineExecutor`` when ``None``.
        repository: Builds the review repository over the backend; a plain
            repository with the fixed clock when ``None``.

    Returns:
        The rig; call ``close`` after the test.
    """
    orders = memory_backend(sync_start=date(2024, 1, 1))
    # Distinct payees give distinct transaction keys.
    qif = [
        qif_txn(amount, payee=PAYEE if index == 0 else f"{PAYEE} {index}")
        for index, amount in enumerate(amounts or ("-42.10",))
    ]
    categorization = FakeCategorization()
    factory = CategoryServicesFactory()
    settings = [DEFAULT_SETTINGS]

    def update(changes: Mapping[str, object]) -> SettingsSnapshot:
        """Apply a change set to the held settings and return the snapshot."""
        settings[0] = apply_changes(settings[0], changes)
        return SettingsSnapshot(settings[0], "file", ())

    build = repository or plain_repository
    services = SidecarServices(
        orders_backend=lambda: orders.backend,
        open_category_services=factory,
        categorization=lambda: cast("CategorizationService", categorization),
        read_settings=lambda: SettingsSnapshot(settings[0], "file", ()),
        update_settings=update,
        review_repository=lambda: build(orders),
    )
    state = SidecarState(orders_backend=orders.backend)
    # A loaded QIF needs only the path, the transactions, and the statistics.
    if qif_loaded:
        state.data.qif_path = SYNTHETIC_QIF_PATH
        state.data.qif_txns = qif
        state.data.qif_stats = ParseStats(lines_read=5 * len(qif))
    context, sink = make_handler_context(services, executor, state)
    active = factory().configuration.active
    # The date-rule targets are left out, so no test depends on a date rule.
    names = sorted(
        active.definition.category_names() - {BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY}
    )
    return ReviewRig(
        context=context,
        sink=sink,
        orders=orders,
        categorization=categorization,
        categories=factory,
        settings=settings,
        qif=qif,
        version=active.content_hash,
        category=names[0],
        other_category=names[1],
    )


class ContractReviewer:
    """The review repository and drive steps of the protocol contract test.

    The contract session owns the orders backend and the loaded bank rows; this
    class provides a review repository over the same database and sends each of
    the seven ``review.*`` methods so that each answers with a result.

    Attributes:
        database: The in-memory database of the contract session.
        category: A category name of the active definition, used for the
            category edit.
    """

    def __init__(self, database: Database) -> None:
        """Hold ``database`` and choose the category of the edit.

        Args:
            database: The in-memory database of the contract session.
        """
        self.database = database
        definition = CategoryServicesFactory()().configuration.active.definition
        self.category = min(
            definition.category_names() - {BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY}
        )

    def provide(self) -> SplitReviewRepository:
        """Return a review repository over the session database (fixed clock)."""
        return SplitReviewRepository(self.database, clock=lambda: FIXED_TIME)

    def drive(
        self,
        send: Callable[[str, JsonObject], None],
        backend: OrdersBackend,
        qif: list[ITransaction],
    ) -> None:
        """Send each ``review.*`` method over a reconciling matched order.

        The second bank row (``-9``) is unpinned from the categorizer's order
        and pinned to a new reconciling one-item order. Its item has no result
        until the category edit records a correction, so the build flags it
        and the edit gives it the split that the tag edit and approval use.

        Args:
            send: Dispatches one method with its params.
            backend: The orders backend of the session.
            qif: The loaded bank rows.

        Side effects:
            Replaces one match and stores one order, one correction, and the
            review rows of the matched transactions.
        """
        backend.matches.unpin(TargetRef(RETAILER, CONTRACT_PREVIOUS_ORDER, "charge", 0))
        seed(backend, example_order(CONTRACT_ORDER, ((WIDGET, "9.00"),)))
        key = pin(backend, CONTRACT_ORDER, qif, 1)
        reference = item_ref(RETAILER, CONTRACT_ORDER, 0)
        send("review.splits.build", {})
        send(
            "review.items.set_category",
            {"transaction_key": key, "item_key": reference, "category": self.category},
        )
        send(
            "review.splits.set_tag",
            {"transaction_key": key, "position": 0, "tag": "Gift"},
        )
        send("review.rows.list", {})
        send("review.rows.approve", {"transaction_key": key})
        send("review.rows.approve_unflagged", {})
        send("review.settings.set_split_mode", {"split_mode": "per_item"})
