"""Tests for ``quicken_helper.sidecar.receipt_handlers`` (``orders.receipts.import``).

The handler runs through ``make_handler_context`` with the inline executor over
an in-memory orders database (``memory_backend``). Receipt texts are the
synthetic story receipt of ``user-story.md`` and variants of it; PDF input is
built in memory by ``build_pdf`` of the PDF extraction tests.
"""

from __future__ import annotations

import base64
import logging
import re
from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from categories_fakes import storage_unavailable_error
from orders_harness import MemoryBackend, memory_backend
from sidecar_harness import RecordingWriter, finished_of, make_handler_context

from quicken_helper.sidecar.context import OrdersBackend, SidecarServices
from quicken_helper.sidecar.framing import JsonObject, RpcError
from quicken_helper.sidecar.receipt_handlers import RECEIPT_HANDLERS
from quicken_helper.sidecar.tasks import DeferredStart
from tests.orders.adapters.receipts.test_receipt_pdf_text import build_pdf

STORY_LINES = [
    "EXAMPLE MARKET",
    "2026-01-15",
    "Example Widget 6 PK 4.00",
    "Example Soda 2.00",
    "2 @ 1.00",
    "BOTTLE DEP 0.10",
    "SUBTOTAL 6.00",
    "TAX 0.25",
    "TOTAL 6.35",
]
STORY = "\n".join(STORY_LINES)
IMPORT = RECEIPT_HANDLERS["orders.receipts.import"]


@pytest.fixture
def memory() -> Iterator[MemoryBackend]:
    """Yield an in-memory orders backend and dispose its engine after the test."""
    created = memory_backend()
    yield created
    created.database.engine.dispose()


def services(backend: OrdersBackend) -> SidecarServices:
    """Return services whose orders backend is ``backend``."""
    return SidecarServices(orders_backend=lambda: backend)


def run_import(backend: OrdersBackend, params: JsonObject) -> dict[str, Any]:
    """Run ``orders.receipts.import`` to completion and return its finished params."""
    context, sink = make_handler_context(services(backend))
    started = IMPORT(context, params)
    assert isinstance(started, DeferredStart), "the import is long-running"
    started.start()
    return finished_of(sink)[-1]


def text_source(text: str, **extra: object) -> JsonObject:
    """Return import params of a text source with optional overrides."""
    return {"source": {"kind": "text", "text": text}, **extra}


def pdf_source(data: bytes) -> JsonObject:
    """Return import params of a base64 PDF source."""
    return {"source": {"kind": "pdf_base64", "data": base64.b64encode(data).decode()}}


def test_text_import_stores_story_order(memory: MemoryBackend) -> None:
    """The story receipt is imported: every line is reported and one order is stored."""
    # Arrange
    params = text_source(STORY)

    # Act
    finished = run_import(memory.backend, params)

    # Assert
    result = finished["result"]
    assert finished["outcome"] == "succeeded"
    assert (result["status"], result["stored"], result["flags"]) == (
        "imported",
        True,
        [],
    )
    assert (result["line_count"], result["item_count"]) == (9, 2)
    assert [line["text"] for line in result["lines"]] == STORY_LINES
    assert [line["number"] for line in result["lines"]] == list(range(1, 10))
    assert result["lines"][5]["kind"] == "deposit"
    assert result["not_imported"] is None
    (order,) = memory.backend.orders.list_orders()
    assert order.order_id == result["order_identifier"]
    assert (order.retailer, order.fees, order.total) == (
        "EXAMPLE MARKET",
        Decimal("0.10"),
        Decimal("6.35"),
    )
    assert order.order_date == date(2026, 1, 15)
    assert [
        (item.description, item.quantity, item.unit_price, item.line_total)
        for item in order.items
    ] == [
        ("Example Widget 6 PK", Decimal("1"), Decimal("4.00"), Decimal("4.00")),
        ("Example Soda", Decimal("2"), Decimal("1.00"), Decimal("2.00")),
    ]


@pytest.mark.parametrize(
    ("body", "subtotal", "fees", "discounts"),
    [
        (
            "Example Soda 2.00\nDEPOSIT 0.10\nSUBTOTAL 2.10\nTAX 0.20\nTOTAL 2.30",
            "2.10",
            "0",
            "0",
        ),
        (
            "Example Widget 4.00\nSUBTOTAL 4.00\nBAG FEE 0.10\nTOTAL 4.10",
            "4.00",
            "0.10",
            "0",
        ),
        (
            "Example Widget 4.00\nSUBTOTAL 4.00\nTIP 1.00\nTOTAL 5.00",
            "4.00",
            "1.00",
            "0",
        ),
        (
            "Example Widget 4.00\nCOUPON 0.50\nSUBTOTAL 3.50\nTOTAL 3.50",
            "4.00",
            "0",
            "0.50",
        ),
    ],
    ids=["deposit_inside", "bag_fee", "tip", "discount_line"],
)
def test_legitimate_receipts_are_imported_and_stored(
    memory: MemoryBackend, body: str, subtotal: str, fees: str, discounts: str
) -> None:
    """Deposit-inside, bag fee, tip, and discount receipts are each stored (R9)."""
    # Arrange
    params = text_source("EXAMPLE MARKET\n2026-01-15\n" + body)

    # Act
    result = run_import(memory.backend, params)["result"]

    # Assert
    assert (result["status"], result["stored"], result["flags"]) == (
        "imported",
        True,
        [],
    )
    (order,) = memory.backend.orders.list_orders()
    assert (order.subtotal, order.fees, order.discounts) == (
        Decimal(subtotal),
        Decimal(fees),
        Decimal(discounts),
    )
    assert order.unverified_checks == ()


def test_same_text_twice_creates_no_additional_order(memory: MemoryBackend) -> None:
    """The same text yields the same content-derived identifier and no second order."""
    # Arrange
    params = text_source(STORY)

    # Act
    first = run_import(memory.backend, params)["result"]
    second = run_import(memory.backend, text_source(STORY.replace("\n", "\r\n")))[
        "result"
    ]

    # Assert
    assert first["order_identifier"] == second["order_identifier"]
    assert re.fullmatch(r"receipt-[0-9a-f]{16}", first["order_identifier"])
    assert len(memory.backend.orders.list_orders()) == 1


def test_merchant_and_date_params_override_text(memory: MemoryBackend) -> None:
    """``merchant`` and ``purchase_date`` params replace the header and date lines."""
    # Arrange
    params = text_source(STORY, merchant="EXAMPLE SHOP", purchase_date="2026-02-01")

    # Act
    result = run_import(memory.backend, params)["result"]

    # Assert
    assert result["status"] == "imported"
    (order,) = memory.backend.orders.list_orders()
    assert (order.retailer, order.order_date) == ("EXAMPLE SHOP", date(2026, 2, 1))


def test_receipt_dated_before_sync_start_date_is_imported() -> None:
    """A receipt dated before the sync start date is stored (receipts use ``date.min``)."""
    # Arrange
    late_start = memory_backend(sync_start=date(2026, 6, 1))
    params = text_source(STORY.replace("2026-01-15", "2024-06-01"))

    # Act
    result = run_import(late_start.backend, params)["result"]

    # Assert
    assert (result["status"], result["stored"]) == ("imported", True)
    (order,) = late_start.backend.orders.list_orders()
    assert order.order_date == date(2024, 6, 1)
    late_start.database.engine.dispose()


def test_flagged_receipt_is_not_imported_and_reported(memory: MemoryBackend) -> None:
    """A changed subtotal is reported with every line and stores no order."""
    # Arrange
    params = text_source(STORY.replace("SUBTOTAL 6.00", "SUBTOTAL 6.50"))

    # Act
    result = run_import(memory.backend, params)["result"]

    # Assert
    assert (result["status"], result["stored"]) == ("not_imported", False)
    assert result["flags"] == ["unreconciled"]
    assert result["line_count"] == 9
    assert len(result["lines"]) == 9
    assert result["not_imported"] == {
        "order_identifier": result["order_identifier"],
        "reason": "receipt_flagged",
        "flags": ["unreconciled"],
        "stated": {
            "subtotal": "6.50",
            "tax": "0.25",
            "shipping": None,
            "fees": "0",
            "discounts": "0",
            "total": "6.35",
        },
    }
    assert memory.backend.orders.list_orders() == ()


@pytest.mark.parametrize(
    ("body", "flag"),
    [
        (
            "Example Soda 2.00\n2 @ 1.00\nExample Juice 2.00\nSUBTOTAL 4.00\nTOTAL 4.00",
            "ambiguous",
        ),
        ("Example Widget 4.00\nTOTAL 4.00", "subtotal_missing"),
        ("Example Widget 4.00\nSUBTOTAL 4.00", "total_missing"),
    ],
)
def test_ambiguous_or_missing_line_receipt_is_not_imported(
    memory: MemoryBackend, body: str, flag: str
) -> None:
    """Ambiguous, subtotal-missing, and total-missing receipts store no order."""
    # Arrange
    params = text_source("EXAMPLE MARKET\n2026-01-15\n" + body)

    # Act
    result = run_import(memory.backend, params)["result"]

    # Assert
    assert (result["status"], result["stored"], result["flags"]) == (
        "not_imported",
        False,
        [flag],
    )
    assert memory.backend.orders.list_orders() == ()


@pytest.mark.parametrize(
    ("text", "flag"),
    [
        (
            "2026-01-15\nExample Widget 4.00\nSUBTOTAL 4.00\nTOTAL 4.00",
            "merchant_missing",
        ),
        (
            "EXAMPLE MARKET\nExample Widget 4.00\nSUBTOTAL 4.00\nTOTAL 4.00",
            "date_missing",
        ),
    ],
)
def test_merchant_or_date_missing_is_not_imported(
    memory: MemoryBackend, text: str, flag: str
) -> None:
    """A receipt without a merchant or a date is reported and stores nothing."""
    # Arrange
    params = text_source(text)

    # Act
    result = run_import(memory.backend, params)["result"]

    # Assert
    assert (result["status"], result["stored"], result["flags"]) == (
        "not_imported",
        False,
        [flag],
    )
    assert result["not_imported"]["reason"] == "receipt_flagged"
    assert memory.backend.orders.list_orders() == ()


def test_pdf_import_equals_text_import(memory: MemoryBackend) -> None:
    """A PDF holding the story receipt imports the same order as the pasted text."""
    # Arrange
    pdf = build_pdf([STORY_LINES])
    other = memory_backend()

    # Act
    from_pdf = run_import(memory.backend, pdf_source(pdf))["result"]
    from_text = run_import(other.backend, text_source(STORY))["result"]

    # Assert
    assert (from_pdf["status"], from_pdf["flags"], from_pdf["item_count"]) == (
        from_text["status"],
        from_text["flags"],
        from_text["item_count"],
    )
    (pdf_order,) = memory.backend.orders.list_orders()
    (text_order,) = other.backend.orders.list_orders()
    assert (pdf_order.retailer, pdf_order.order_date, pdf_order.items) == (
        text_order.retailer,
        text_order.order_date,
        text_order.items,
    )
    assert (pdf_order.subtotal, pdf_order.fees, pdf_order.total) == (
        text_order.subtotal,
        text_order.fees,
        text_order.total,
    )
    other.database.engine.dispose()


def unreadable_pdf(reason: str) -> bytes:
    """Return synthetic PDF bytes that fail extraction with ``reason``.

    The bytes are built inside the test, because an encrypted file differs on
    every build and parametrize identifiers must match across workers.
    """
    builders = {
        "encrypted_pdf": lambda: build_pdf([STORY_LINES], encrypt_with="synthetic"),
        "no_text_layer": lambda: build_pdf([[]]),
        "invalid_pdf": lambda: b"%PDF-1.7\nsynthetic broken body",
    }
    return builders[reason]()


@pytest.mark.parametrize("reason", ["encrypted_pdf", "no_text_layer", "invalid_pdf"])
def test_pdf_failures_fail_task_with_reason_and_store_nothing(
    memory: MemoryBackend, reason: str
) -> None:
    """Each unreadable PDF fails the task with -32004 and its reason; nothing is stored."""
    # Arrange
    params = pdf_source(unreadable_pdf(reason))

    # Act
    finished = run_import(memory.backend, params)

    # Assert
    assert finished["outcome"] == "failed"
    assert finished["error"]["code"] == -32004
    assert finished["error"]["data"] == {"reason": reason}
    assert memory.backend.orders.list_orders() == ()


def test_oversize_text_starts_no_task(memory: MemoryBackend) -> None:
    """Text above the cap is -32602 ``too_large`` and starts no task."""
    # Arrange
    context, sink = make_handler_context(services(memory.backend))
    params = text_source("x" * 1_048_577)

    # Act
    with pytest.raises(RpcError) as caught:
        IMPORT(context, params)

    # Assert
    assert caught.value.code == -32602
    assert caught.value.data == {"param": "source.text", "reason": "too_large"}
    assert sink.messages == []
    assert context.tasks.is_busy is False


def test_receipt_dependency_unavailable_returns_invalid_state() -> None:
    """Storage that is not ready answers -32002 before any task starts."""

    # Arrange
    def raise_storage() -> OrdersBackend:
        """Raise the synthetic storage outage."""
        raise storage_unavailable_error()

    context, sink = make_handler_context(SidecarServices(orders_backend=raise_storage))

    # Act
    with pytest.raises(RpcError) as caught:
        IMPORT(context, text_source(STORY))

    # Assert
    assert caught.value.code == -32002
    assert caught.value.data == {"required": "storage"}
    assert isinstance(sink, RecordingWriter) and sink.messages == []


def test_receipt_import_logs_no_text_or_base64(
    memory: MemoryBackend, caplog: pytest.LogCaptureFixture
) -> None:
    """No log record of a text or PDF import holds a receipt line or the base64 data."""
    # Arrange
    caplog.set_level(logging.DEBUG)
    pdf_params = pdf_source(build_pdf([STORY_LINES]))
    encoded = str(pdf_params["source"]["data"])

    # Act
    run_import(memory.backend, text_source(STORY))
    run_import(memory.backend, pdf_params)
    run_import(
        memory.backend, text_source(STORY.replace("SUBTOTAL 6.00", "SUBTOTAL 6.50"))
    )

    # Assert
    messages = [record.getMessage() for record in caplog.records]
    assert any("Receipt import: status=imported" in message for message in messages)
    # No message may hold a receipt line or the start of the base64 data.
    for message in messages:
        assert all(line not in message for line in STORY_LINES), message
        assert encoded[:40] not in message
