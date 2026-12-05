"""In-memory services and a seeded scenario for the ``categorize.*`` sidecar tests.

This is a plain helper module, not a ``conftest.py``; it defines no fixture.
It provides:

- ``build_categorization``: a ``CategorizationService`` over a given in-memory
  database, a scripted ``FakeCategorizerLlm``, the in-memory credential store,
  a stepping clock, and a counting id factory.
- ``item_order`` and ``pin``: a synthetic order with named items and a manual
  match of one of its targets to a loaded QIF transaction.
- ``answers``: a scripted model step that answers each item by description.
- ``make_rig``: a handler context over the scenario below, with the category
  services of ``categories_fakes`` and a recording sink.
- ``ContractCategorizer``: the service and the drive steps that
  ``test_sidecar_contract.py`` uses for the six ``categorize.*`` methods.

Scenario of ``make_rig`` (all values synthetic):

- order ``SYN-ORDER-0001``: items ``Synthetic widget`` (returned) and
  ``Synthetic gadget``; its charge is matched to an outflow (``key_a``) and
  its refund of item 0 to an inflow (``key_refund``);
- order ``SYN-ORDER-0002``: item ``Synthetic transfer item``; its charge is
  matched to a transaction that holds a transfer (``key_transfer``);
- order ``SYN-ORDER-0003``: a second ``Synthetic widget`` item, which has the
  description and merchant of the first; its charge is matched to another
  outflow (``key_second``).

No helper creates a file, a thread, a network connection, or a child process.
The API key is a sentinel that no real service accepts.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from concurrent.futures import Executor
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from categories_fakes import CategoryServicesFactory
from categorize_methods import CATEGORIZE_METHODS as CATEGORIZE_METHODS
from orders_harness import (
    O1,
    O2,
    SYNTHETIC_QIF_PATH,
    MemoryBackend,
    loaded,
    memory_backend,
    qif_txn,
    seed,
)
from sidecar_harness import RecordingWriter, finished_of, make_handler_context

from quicken_helper.categories.model import BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY
from quicken_helper.categorization.llm_client import CategorizerLlm, LlmResponse
from quicken_helper.categorization.request_builder import ClassificationRequest
from quicken_helper.categorization.service import CategorizationService
from quicken_helper.categorization.settings import CategorizationSettings
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.credentials.store import CLAUDE_API_KEY, InMemoryCredentialStore
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.orders.matching.targets import TargetKind, TargetRef
from quicken_helper.orders.model import Order, OrderCharge, OrderItem, OrderRefund
from quicken_helper.sidecar.context import (
    HandlerContext,
    OrdersBackend,
    SidecarServices,
    SidecarState,
)
from quicken_helper.sidecar.framing import JsonObject
from quicken_helper.sidecar.handlers_categorize import CATEGORIZE_HANDLERS
from quicken_helper.sidecar.tasks import DeferredStart
from quicken_helper.storage.database import Database
from tests.categorization.categorization_storage_support import (
    counting_ids,
    stepping_clock,
)
from tests.categorization.fakes import FakeCategorizerLlm, Script, entry, llm_response
from tests.orders.strategies import ORDER_DATE, RETAILER

SENTINEL_KEY = "SENTINEL-API-KEY-0001"
WIDGET = "Synthetic widget"
GADGET = "Synthetic gadget"
TRANSFER_ITEM = "Synthetic transfer item"
WIDGET_REF = f"{RETAILER}:{O1}:item:0"
GADGET_REF = f"{RETAILER}:{O1}:item:1"
REFUND_REF = f"{RETAILER}:{O1}:refund:0"
TRANSFER_REF = f"{RETAILER}:{O2}:item:0"
O3 = "SYN-ORDER-0003"
SECOND_WIDGET_REF = f"{RETAILER}:{O3}:item:0"


def build_categorization(
    database: Database,
    llm: CategorizerLlm,
    *,
    key: str | None = SENTINEL_KEY,
    settings: CategorizationSettings | None = None,
) -> tuple[CategorizationService, InMemoryCredentialStore]:
    """Return a categorization service over in-memory collaborators.

    Args:
        database: The in-memory database that holds every registered table.
        llm: The model client the factory returns.
        key: The stored API key, or ``None`` to store none.
        settings: The categorization settings; the defaults when omitted.

    Returns:
        tuple[CategorizationService, InMemoryCredentialStore]: The service and
        its credential store.
    """
    credentials = InMemoryCredentialStore()
    if key is not None:
        credentials.set(CLAUDE_API_KEY, key)
    chosen = settings if settings is not None else CategorizationSettings()
    service = CategorizationService(
        database=lambda: database,
        credentials=lambda: credentials,
        settings=lambda: chosen,
        llm_factory=lambda api_key, used: llm,
        clock=stepping_clock(),
        id_factory=counting_ids(),
    )
    return service, credentials


def item_order(
    order_id: str,
    descriptions: tuple[str, ...],
    *,
    charge: str,
    refund_of: int | None = None,
    order_date: date = ORDER_DATE,
) -> Order:
    """Return a synthetic order with one charge and the named items.

    Args:
        order_id: The order identifier.
        descriptions: One item per description, in position order.
        charge: The amount of the single charge as decimal text.
        refund_of: The position of a returned item that gets one refund of
            1.00, or ``None`` for no refund.
        order_date: The order date.

    Returns:
        Order: The order; line amounts and totals are omitted, so no total
        check applies.
    """
    # One item per description; only the refunded item is marked returned.
    items = tuple(
        OrderItem(
            description=description,
            quantity=Decimal(1),
            unit_price=None,
            line_total=None,
            item_tax=None,
            returned=position == refund_of,
        )
        for position, description in enumerate(descriptions)
    )
    refunds = (
        ()
        if refund_of is None
        else (
            OrderRefund(
                item_position=refund_of, amount=Decimal("1.00"), refund_date=None
            ),
        )
    )
    return Order(
        retailer=RETAILER,
        order_id=order_id,
        order_date=order_date,
        items=items,
        charges=(OrderCharge(amount=Decimal(charge), charge_date=None),),
        refunds=refunds,
        subtotal=None,
        tax=None,
        shipping=None,
        fees=None,
        discounts=None,
        total=None,
        charges_complete=False,
    )


def pin(
    backend: OrdersBackend,
    order_id: str,
    qif: list[ITransaction],
    index: int,
    *,
    kind: TargetKind = "charge",
) -> str:
    """Match target 0 of ``order_id`` to the loaded transaction at ``index``.

    Args:
        backend: The orders backend that stores the match.
        order_id: The order identifier.
        qif: The loaded QIF transactions.
        index: The position of the matched transaction in ``qif``.
        kind: The target kind.

    Returns:
        str: The key of the matched transaction.
    """
    transaction = loaded(qif)[index]
    backend.matches.pin(TargetRef(RETAILER, order_id, kind, 0), transaction)
    return transaction.key


def answers(
    category: str, overrides: Mapping[str, Mapping[str, object]] | None = None
) -> Callable[[ClassificationRequest], LlmResponse]:
    """Return a scripted step that answers every item of a request.

    Args:
        category: The category of every answer without an override.
        overrides: Response members per item description that replace the
            defaults (confidence 0.9, no targeted child).

    Returns:
        Callable: A step for ``FakeCategorizerLlm``.
    """
    replaced = overrides or {}

    def step(request: ClassificationRequest) -> LlmResponse:
        """Answer each item of ``request`` by its description."""
        # One entry per requested item, with the members of its description.
        entries = [
            {
                **entry(sent.item_id, category=category),
                **replaced.get(sent.item.description, {}),
            }
            for sent in request.items
        ]
        return llm_response(*entries)

    return step


class ContractCategorizer:
    """The categorization service and drive steps of the protocol contract test.

    The contract session owns the orders backend and the loaded bank rows;
    this class adds a service over the same database and sends each of the six
    ``categorize.*`` methods once, in an order that succeeds.

    Attributes:
        service: The service returned by ``SidecarServices.categorization``.
        _category: The category the scripted model and the correction use.
    """

    def __init__(self, database: Database) -> None:
        """Build the service over ``database`` with a model that answers once.

        Args:
            database: The in-memory database of the contract session.
        """
        definition = CategoryServicesFactory()().configuration.active.definition
        self._category = min(
            definition.category_names() - {BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY}
        )
        llm = FakeCategorizerLlm(answers(self._category))
        self.service, _ = build_categorization(database, llm)

    def provide(self) -> CategorizationService:
        """Return the service (the ``categorization`` field of the services)."""
        return self.service

    def drive(
        self,
        send: Callable[[str, JsonObject], None],
        backend: OrdersBackend,
        qif: list[ITransaction],
    ) -> None:
        """Send each ``categorize.*`` method once over a newly matched item.

        Args:
            send: Dispatches one method with its params.
            backend: The orders backend of the session.
            qif: The loaded bank rows; the second row is matched to a new
                order with one item.

        Side effects:
            Stores one order, one manual match, one run, one correction, and
            one rule, and deletes that rule.
        """
        seed(backend, item_order(O3, (WIDGET,), charge="9.00"))
        key = pin(backend, O3, qif, 1)
        send("categorize.run", {})
        send("categorize.results.list", {"transaction_id": key})
        send(
            "categorize.correction.record",
            {"item_ref": SECOND_WIDGET_REF, "category": self._category},
        )
        send("categorize.rules.list", {})
        rule_id = self.service.repository.list_rules()[0].rule_id
        send("categorize.rules.delete", {"rule_id": rule_id})
        send("categorize.cost.summary", {"limit": 5})


@dataclass
class CategorizeRig:
    """A handler context over the seeded scenario and its collaborators.

    Attributes:
        context: The handler context given to every handler.
        sink: The sink of every notification.
        llm: The scripted model client.
        credentials: The in-memory credential store.
        service: The categorization service the context returns.
        orders: The in-memory orders backend and its database.
        categories: The sorted category names of the active definition,
            without the two date-rule targets.
        version: The version of the active definition.
        key_a: The key of the outflow matched to the first order's charge.
        key_transfer: The key of the transfer matched to the second order.
        key_refund: The key of the inflow matched to the first order's refund.
        key_second: The key of the outflow matched to the third order's charge.
    """

    context: HandlerContext
    sink: RecordingWriter
    llm: FakeCategorizerLlm
    credentials: InMemoryCredentialStore
    service: CategorizationService
    orders: MemoryBackend
    categories: tuple[str, ...]
    version: str
    key_a: str
    key_transfer: str
    key_refund: str
    key_second: str

    def call(self, method: str, params: JsonObject | None = None) -> Any:
        """Call the handler of ``method`` and return its result.

        Args:
            method: One of the six ``categorize.*`` names.
            params: The params object; empty when omitted.

        Returns:
            Any: The result object, or the ``DeferredStart`` of ``categorize.run``.
        """
        return CATEGORIZE_HANDLERS[method](self.context, params or {})

    def run(self, params: JsonObject | None = None) -> dict[str, Any]:
        """Start ``categorize.run`` and return its ``task.finished`` params.

        Args:
            params: The params object; empty when omitted.

        Returns:
            dict[str, Any]: The params of the last ``task.finished`` written.
        """
        deferred = self.call("categorize.run", params)
        assert isinstance(deferred, DeferredStart)
        deferred.start()
        return finished_of(self.sink)[-1]

    def close(self) -> None:
        """Dispose the in-memory database engine."""
        self.orders.database.engine.dispose()


def make_rig(
    *script: Script,
    key: str | None = SENTINEL_KEY,
    settings: CategorizationSettings | None = None,
    executor: Executor | None = None,
    qif_loaded: bool = True,
) -> CategorizeRig:
    """Return a rig over the module scenario whose model follows ``script``.

    Args:
        script: The scripted answers, one per expected request.
        key: The stored API key, or ``None`` to store none.
        settings: The categorization settings; the defaults when omitted.
        executor: The task executor; ``InlineExecutor`` when ``None``.
        qif_loaded: Whether the session holds the loaded QIF.

    Returns:
        CategorizeRig: The context and its collaborators; call ``close`` after.
    """
    orders = memory_backend()
    qif = [
        qif_txn("-50.00", payee="Synthetic Store A"),
        qif_txn("-20.00", payee="Synthetic Store B", category="[Savings]"),
        qif_txn("1.00", payee="Synthetic Store A refund"),
        qif_txn("-30.00", payee="Synthetic Store C"),
    ]
    seed(
        orders.backend,
        item_order(O1, (WIDGET, GADGET), charge="50.00", refund_of=0),
        item_order(O2, (TRANSFER_ITEM,), charge="20.00"),
        item_order(O3, (WIDGET,), charge="30.00"),
    )
    key_a = pin(orders.backend, O1, qif, 0)
    key_transfer = pin(orders.backend, O2, qif, 1)
    key_refund = pin(orders.backend, O1, qif, 2, kind="refund")
    key_second = pin(orders.backend, O3, qif, 3)
    llm = FakeCategorizerLlm(*script)
    service, credentials = build_categorization(
        orders.database, llm, key=key, settings=settings
    )
    factory = CategoryServicesFactory()
    services = SidecarServices(
        orders_backend=lambda: orders.backend,
        open_category_services=factory,
        categorization=lambda: service,
    )
    state = SidecarState(orders_backend=orders.backend)
    # A loaded QIF needs only the path, the transactions, and the statistics.
    if qif_loaded:
        state.data.qif_path = SYNTHETIC_QIF_PATH
        state.data.qif_txns = qif
        state.data.qif_stats = ParseStats(lines_read=5 * len(qif))
    context, sink = make_handler_context(services, executor, state)
    active = factory().configuration.active
    names = active.definition.category_names()
    # The date-rule targets are left out, so no test depends on a date rule.
    categories = sorted(names - {BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY})
    return CategorizeRig(
        context=context,
        sink=sink,
        llm=llm,
        credentials=credentials,
        service=service,
        orders=orders,
        categories=tuple(categories),
        version=active.content_hash,
        key_a=key_a,
        key_transfer=key_transfer,
        key_refund=key_refund,
        key_second=key_second,
    )
