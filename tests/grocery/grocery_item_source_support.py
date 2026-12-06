"""Shared storage harness for the grocery item-source tests.

The harness holds the real upstream repositories over one in-memory database
built from the upstream registry builder. Every order, match, categorizer
result, and key is synthetic; no file is created.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from quicken_helper.categorization.matched_items import item_ref
from quicken_helper.categorization.records import ItemResult
from quicken_helper.categorization.repository import CategorizationRepository
from quicken_helper.grocery.item_source import (
    GROCERY_CATEGORY,
    OrdersGroceryItemSource,
)
from quicken_helper.orders.match_repository import MatchRepository
from quicken_helper.orders.matching.targets import TargetKind, TargetRef
from quicken_helper.orders.model import Order, OrderCharge, OrderItem, OrderRefund
from quicken_helper.orders.repository import OrderRepository
from quicken_helper.orders.transactions import SourceTransaction
from tests.categorization.categorization_storage_support import (
    FIXED_TIME,
    VERSION_ONE,
    make_repository,
)

RETAILER = "example-grocer"
OTHER_CATEGORY = "Home: Supplies"
ORDER_DATE = date(2026, 1, 10)
DATE_FROM = date(2026, 1, 5)
DATE_TO = date(2026, 1, 20)
ONE_DAY = timedelta(days=1)


@dataclass
class Storage:
    """The three upstream repositories of one in-memory database.

    Attributes:
        orders: The order repository.
        matches: The match repository.
        categorization: The categorization repository.
        version_calls: One entry per call of the version callable.
    """

    orders: OrderRepository
    matches: MatchRepository
    categorization: CategorizationRepository
    version_calls: list[str]

    def source(self, version: str = VERSION_ONE) -> OrdersGroceryItemSource:
        """Return the adapter over the three repositories.

        Args:
            version: The definition version the version callable returns.

        Returns:
            OrdersGroceryItemSource: The adapter under test.
        """

        def definition_version() -> str:
            """Record the call and return the configured version."""
            self.version_calls.append(version)
            return version

        return OrdersGroceryItemSource(
            orders=lambda: self.orders,
            matches=lambda: self.matches,
            categorization=lambda: self.categorization,
            definition_version=definition_version,
        )

    def add_order(self, order: Order) -> None:
        """Store one synthetic order.

        Args:
            order: The order to store.
        """
        self.orders.upsert(order)

    def match(
        self, order_id: str, key: str, *, kind: TargetKind = "charge", position: int = 0
    ) -> None:
        """Store a manual match of one target of an order.

        Args:
            order_id: The order identifier.
            key: The transaction key of the match.
            kind: The target kind.
            position: The target position.
        """
        self.matches.pin(
            TargetRef(RETAILER, order_id, kind, position),
            SourceTransaction(
                key=key,
                account="Checking",
                account_type="Bank",
                date=ORDER_DATE,
                amount=Decimal("-10.00"),
                payee="Synthetic Grocer",
                check_number="",
                is_transfer=False,
            ),
        )

    def categorize(
        self,
        order_id: str,
        position: int,
        category: str = GROCERY_CATEGORY,
        *,
        version: str = VERSION_ONE,
        key: str = "key-1",
    ) -> None:
        """Store the categorizer result of one order item.

        Args:
            order_id: The order identifier.
            position: The item position.
            category: The stored category.
            version: The definition version of the result.
            key: The transaction key of the result.
        """
        self.categorization.save_item_results(
            [
                ItemResult(
                    item_ref(RETAILER, order_id, position),
                    version,
                    "run-synthetic-1",
                    key,
                    category=category,
                )
            ]
        )


def make_storage() -> Storage:
    """Return the repositories over a new in-memory database.

    Returns:
        Storage: The repositories and an empty version-call record.
    """
    categorization, database = make_repository()
    return Storage(
        orders=OrderRepository(database, clock=lambda: FIXED_TIME),
        matches=MatchRepository(database),
        categorization=categorization,
        version_calls=[],
    )


def make_item(
    description: str = "Synthetic apples",
    *,
    quantity: str = "2",
    unit_price: str | None = "1.50",
    line_total: str | None = "3.00",
    returned: bool = False,
) -> OrderItem:
    """Return one synthetic order item.

    Args:
        description: The item text.
        quantity: The quantity as decimal text.
        unit_price: The unit price as decimal text, or ``None``.
        line_total: The line total as decimal text, or ``None``.
        returned: The returned flag.

    Returns:
        OrderItem: The item.
    """
    return OrderItem(
        description=description,
        quantity=Decimal(quantity),
        unit_price=None if unit_price is None else Decimal(unit_price),
        line_total=None if line_total is None else Decimal(line_total),
        item_tax=None,
        returned=returned,
    )


def make_order(
    order_id: str,
    *items: OrderItem,
    order_date: date = ORDER_DATE,
    charge_count: int = 1,
    refunds: tuple[int, ...] = (),
) -> Order:
    """Return one synthetic order.

    Args:
        order_id: The order identifier.
        items: The item lines; one default item when none is given.
        order_date: The order date.
        charge_count: The number of charges of 10.00.
        refunds: The positions of the returned items, one refund of 1.00 each.

    Returns:
        Order: The order, with every order-level amount omitted.
    """
    return Order(
        retailer=RETAILER,
        order_id=order_id,
        order_date=order_date,
        items=items or (make_item(),),
        # One charge of 10.00 per requested charge.
        charges=tuple(
            OrderCharge(amount=Decimal("10.00"), charge_date=None)
            for _ in range(charge_count)
        ),
        # One refund of 1.00 per returned item position.
        refunds=tuple(
            OrderRefund(
                item_position=position, amount=Decimal("1.00"), refund_date=None
            )
            for position in refunds
        ),
        subtotal=None,
        tax=None,
        shipping=None,
        fees=None,
        discounts=None,
        total=None,
        charges_complete=False,
    )
