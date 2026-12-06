"""Tests that ``orders.sync.submit`` stores retailer orders with fee amounts (rule P8).

A synthetic Target submission and a synthetic Walmart submission each carry one
order whose stated total includes a tip, a bag fee, and a bottle deposit, and
one order with no fee-type key. Both orders of each submission must pass every
construction check and be stored, with the fee amounts summed into
``Order.fees`` and every other amount equal to the fixture.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from decimal import Decimal
from typing import Any

import pytest
from orders_harness import FIXED_TIME, MemoryBackend, memory_backend
from sidecar_harness import finished_of, make_handler_context

from quicken_helper.credentials.store import InMemoryCredentialStore
from quicken_helper.orders.adapters.sync_history import SyncHistoryRepository
from quicken_helper.settings.model import Settings
from quicken_helper.settings.store import SettingsSnapshot
from quicken_helper.sidecar.context import SidecarServices
from quicken_helper.sidecar.framing import JsonObject
from quicken_helper.sidecar.order_sync_handlers import ORDER_SYNC_HANDLERS
from quicken_helper.sidecar.tasks import DeferredStart

WITH_FEES, WITHOUT_FEES = "SYN-ORDER-0101", "SYN-ORDER-0102"
PLACED = "2026-01-15"


def number(value: object) -> str:
    """Mark a ``Decimal`` so that ``encode`` writes it as a bare JSON number."""
    return f"@@{value}@@"


def encode(payload: object) -> str:
    """Return JSON text in which every ``Decimal`` is a JSON number literal."""
    return json.dumps(payload, default=number).replace('"@@', "").replace('@@"', "")


def target_order(order_number: str, fees: dict[str, Decimal]) -> dict[str, object]:
    """Return a synthetic Target order whose summary carries ``fees``."""
    total = Decimal("6.25") + sum(fees.values(), Decimal("0"))
    return {
        "order_number": order_number,
        "placed_date": PLACED,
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
            "subtotal": Decimal("6.00"),
            "total_tax": Decimal("0.25"),
            "shipping_total": Decimal("0.00"),
            "grand_total": total,
            **fees,
        },
        "payment_transactions": [{"amount": total, "transaction_date": PLACED}],
    }


def walmart_order(order_id: str, fees: dict[str, Decimal]) -> dict[str, object]:
    """Return a synthetic Walmart order whose price details carry ``fees``."""
    total = Decimal("6.25") + sum(fees.values(), Decimal("0"))
    return {
        "orderId": order_id,
        "orderDate": f"{PLACED}T09:30:00Z",
        "status": "DELIVERED",
        "items": [
            {
                "name": "Example Widget 6 PK",
                "quantity": 1,
                "unitPrice": Decimal("4.00"),
                "linePrice": Decimal("4.00"),
            },
            {
                "name": "Example Soda",
                "quantity": 2,
                "unitPrice": Decimal("1.00"),
                "linePrice": Decimal("2.00"),
            },
        ],
        "priceDetails": {
            "subTotal": Decimal("6.00"),
            "taxTotal": Decimal("0.25"),
            "deliveryCharge": Decimal("0.00"),
            "grandTotal": total,
            **fees,
        },
        "payments": [{"amount": total, "chargeDate": PLACED}],
    }


def target_params() -> JsonObject:
    """Return Target submit params: one order with a tip, bag fee, and deposit, one without."""
    fees = {
        "bag_fee": Decimal("0.10"),
        "bottle_deposit": Decimal("0.20"),
        "driver_tip": Decimal("3.00"),
    }
    orders = [target_order(WITH_FEES, fees), target_order(WITHOUT_FEES, {})]
    capture = {
        "kind": "json",
        "rule": "order_history",
        "body": encode({"orders": orders}),
    }
    return {
        "retailer": "target",
        "captured_at": "2026-01-20T09:30:00+00:00",
        "captures": [capture],
    }


def walmart_params() -> JsonObject:
    """Return Walmart submit params: one order with a tip, bag fee, and deposit, one without."""
    fees = {
        "bagFee": Decimal("0.10"),
        "bottleDeposit": Decimal("0.20"),
        "driverTip": Decimal("3.00"),
    }
    orders = [walmart_order(WITH_FEES, fees), walmart_order(WITHOUT_FEES, {})]
    capture = {"kind": "json", "rule": "order_list", "body": encode({"orders": orders})}
    return {
        "retailer": "walmart",
        "captured_at": "2026-01-20T09:30:00+00:00",
        "captures": [capture],
    }


@pytest.fixture
def memory() -> Iterator[MemoryBackend]:
    """Yield a new in-memory orders backend and dispose its engine after the test."""
    created = memory_backend()
    yield created
    created.database.engine.dispose()


def submit(memory: MemoryBackend, params: JsonObject) -> dict[str, Any]:
    """Run ``orders.sync.submit`` to completion over ``memory`` and return the finished params."""
    services = SidecarServices(
        orders_backend=lambda: memory.backend,
        sync_history=lambda: SyncHistoryRepository(
            memory.database, clock=lambda: FIXED_TIME
        ),
        credential_store=InMemoryCredentialStore,
        read_settings=lambda: SettingsSnapshot(Settings(), "file", ()),
    )
    context, sink = make_handler_context(services)
    started = ORDER_SYNC_HANDLERS["orders.sync.submit"](context, params)
    assert isinstance(started, DeferredStart), "submit is long-running"
    started.start()
    return finished_of(sink)[-1]


@pytest.mark.parametrize(
    "build_params", [target_params, walmart_params], ids=["target", "walmart"]
)
def test_tip_bag_fee_and_deposit_orders_are_stored_with_fees(
    build_params: Any, memory: MemoryBackend
) -> None:
    """Fee-bearing and fee-free orders are both stored; fees sum the three fee keys."""
    # Arrange
    params = build_params()

    # Act
    finished = submit(memory, params)

    # Assert
    assert finished["outcome"] == "succeeded"
    assert finished["result"]["orders_created"] == 2
    assert finished["result"]["not_imported"] == []
    stored = {order.order_id: order for order in memory.backend.orders.list_orders()}
    assert sorted(stored) == [WITH_FEES, WITHOUT_FEES]
    with_fees, without_fees = stored[WITH_FEES], stored[WITHOUT_FEES]
    assert (with_fees.fees, with_fees.total) == (Decimal("3.30"), Decimal("9.55"))
    assert without_fees.fees is None
    # Every other amount equals the fixture for both orders.
    for order in (with_fees, without_fees):
        assert (order.subtotal, order.tax, order.shipping) == (
            Decimal("6.00"),
            Decimal("0.25"),
            Decimal("0.00"),
        )
        assert [item.line_total for item in order.items] == [
            Decimal("4.00"),
            Decimal("2.00"),
        ]
    assert without_fees.total == Decimal("6.25")
