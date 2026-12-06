"""Tests of ``quicken_helper.orders.adapters.amazon.adapter``.

The import tests run against the in-memory SQLite ``database`` fixture and a
real ``OrderRepository`` through the unchanged ``OrderImportService``. Every
export is built as in-memory bytes; no file is written.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from datetime import date

import pytest
from export_builders import (
    HISTORY_FILE,
    ORDER_ONE,
    ORDER_THREE,
    ORDER_TWO,
    csv_bytes,
    order_history_bytes,
    order_row,
    zip_bytes,
)
from fake_clock import FakeClock

from quicken_helper.orders.adapters.amazon.adapter import (
    READ_LABEL,
    AmazonExportAdapter,
    import_amazon_export,
)
from quicken_helper.orders.adapters.amazon.columns import REQUIRED_COLUMNS
from quicken_helper.orders.adapters.amazon.errors import (
    ExportLayoutError,
    ExportValueError,
)
from quicken_helper.orders.adapters.amazon.source import ZipExportSource
from quicken_helper.orders.import_service import IMPORT_LABEL
from quicken_helper.orders.model import Order
from quicken_helper.orders.repository import OrderRepository, UpsertOutcome
from quicken_helper.storage.database import Database
from quicken_helper.utilities.progress import (
    CancellationToken,
    OperationCancelledError,
)

SYNC_START = date(2025, 1, 1)
SENTINEL = "PLANTEDVALUE-0110"
REFUND_FILE = "Retail.OrderHistory.1/Z-Refund Details.csv"
REFUND_HEADER = ["Order ID", "ASIN", "Refund Amount", "Refund Date"]
DIGITAL_FILE = "Digital-Ordering.1/Digital Items.csv"
DIGITAL_HEADER = ["Order ID", "Digital Order Item ID", "Order Date"]
ORDER_FOUR = "111-0000000-0000100"
ORDER_FIVE = "111-0000000-0000101"
ORDER_UNKNOWN = "111-0000000-0000111"


class SyntheticWriteError(Exception):
    """The failure a ``RecordingRepository`` raises on its configured upsert."""


class RecordingRepository(OrderRepository):
    """An ``OrderRepository`` that records upserts and can fail one of them once.

    Attributes:
        outcomes: The order identifier and outcome of each completed upsert.
        failure: The error raised by the failing call, once raised.
    """

    def __init__(
        self, database: Database, *, clock: FakeClock, fail_on_call: int | None = None
    ) -> None:
        """Create the repository.

        Args:
            database: The test database.
            clock: The fixed clock.
            fail_on_call: The 1-based upsert call that raises once, or ``None``.
        """
        super().__init__(database, clock=clock)
        self.outcomes: list[tuple[str, UpsertOutcome]] = []
        self.failure: SyntheticWriteError | None = None
        self._fail_on_call = fail_on_call
        self._calls = 0

    def upsert(self, order: Order) -> UpsertOutcome:
        """Record the upsert, raising instead on the configured call."""
        self._calls += 1
        if self._calls == self._fail_on_call:
            self._fail_on_call = None
            self.failure = SyntheticWriteError("synthetic write failure")
            raise self.failure
        outcome = super().upsert(order)
        self.outcomes.append((order.order_id, outcome))
        return outcome


class RecordingProgress:
    """A progress reporter that records calls and can cancel a token.

    Attributes:
        calls: The recorded calls.
        token: The token to cancel, or ``None``.
        cancel_label: The label of the run whose first advance cancels.
    """

    def __init__(
        self, token: CancellationToken | None = None, cancel_label: str = ""
    ) -> None:
        """Hold the token and the cancelling run label.

        Args:
            token: The token to cancel, or ``None`` to never cancel.
            cancel_label: The run label whose first advance cancels the token.
        """
        self.calls: list[tuple[str, object]] = []
        self.token = token
        self.cancel_label = cancel_label
        self._label = ""

    def start(self, total: int | None, *, label: str = "") -> None:
        """Record the start and remember the run label."""
        self._label = label
        self.calls.append(("start", (total, label)))

    def advance(self, count: int = 1) -> None:
        """Record the advance; cancel the token in the configured run."""
        self.calls.append(("advance", count))
        if self.token is not None and self._label == self.cancel_label:
            self.token.cancel()

    def finish(self) -> None:
        """Record the finish."""
        self.calls.append(("finish", None))


def _source(members: Mapping[str, bytes]) -> ZipExportSource:
    """Return a ZIP export source over in-memory members.

    Args:
        members: Member names and bytes.

    Returns:
        A source whose archive bytes come from memory.
    """
    archive = zip_bytes(members)
    return ZipExportSource("export.zip", read_bytes=lambda _path: archive)


def _history_source(rows: Sequence[Mapping[str, str]]) -> ZipExportSource:
    """Return a source holding one order-history file.

    Args:
        rows: The order-history rows.

    Returns:
        The source.
    """
    return _source({HISTORY_FILE: order_history_bytes(rows)})


def _two_orders() -> list[dict[str, str]]:
    """Return rows of two shipped orders dated after the sync start."""
    return [order_row(), order_row(Order_ID=ORDER_TWO, ASIN="B000SYNTH2")]


@pytest.fixture
def repository(database: Database, clock: FakeClock) -> RecordingRepository:
    """Return a recording repository over the test database."""
    return RecordingRepository(database, clock=clock)


def _sorted_orders(source: ZipExportSource) -> list[Order]:
    """Return the orders one read of a source yields, in repository order."""
    orders = AmazonExportAdapter(source).read()
    return sorted(orders, key=lambda order: (order.order_date, order.order_id))


def test_adapter_retailer_is_amazon() -> None:
    """The adapter reports the retailer ``amazon``."""
    # Arrange
    adapter = AmazonExportAdapter(_history_source([order_row()]))

    # Act / Assert
    assert adapter.retailer == "amazon"


def test_reimport_is_idempotent(repository: RecordingRepository) -> None:
    """A second import leaves identical rows and reports every order unchanged."""
    # Arrange
    source = _history_source(_two_orders())
    import_amazon_export(source, repository=repository, sync_start=SYNC_START)
    stored = repository.list_orders()
    repository.outcomes.clear()

    # Act
    result = import_amazon_export(source, repository=repository, sync_start=SYNC_START)

    # Assert
    assert repository.list_orders() == stored
    assert repository.outcomes == [
        (ORDER_ONE, UpsertOutcome.UNCHANGED),
        (ORDER_TWO, UpsertOutcome.UNCHANGED),
    ]
    assert result.orders_imported == 2


@pytest.mark.parametrize(
    ("order_date", "imported"),
    [
        ("2024-12-31T23:59:59Z", False),
        ("2025-01-01T00:00:00Z", True),
        ("2025-01-02T12:00:00Z", True),
    ],
)
def test_start_date_boundary_through_import_service(
    repository: RecordingRepository, order_date: str, imported: bool
) -> None:
    """The day before the start is skipped; the start date and after are imported."""
    # Arrange
    source = _history_source([order_row(Order_Date=order_date)])

    # Act
    result = import_amazon_export(source, repository=repository, sync_start=SYNC_START)

    # Assert
    assert (repository.get_order("amazon", ORDER_ONE) is not None) is imported
    assert result.skipped_before_start_count == (0 if imported else 1)
    assert result.orders_imported == (1 if imported else 0)


def test_late_bad_row_raises_export_value_error_before_any_upsert(
    repository: RecordingRepository,
) -> None:
    """A bad cell in a late row fails the read before the service writes anything."""
    # Arrange
    rows = [*_two_orders(), order_row(Order_ID=ORDER_THREE, Unit_Price="12.3.4")]
    source = _history_source(rows)

    # Act
    with pytest.raises(ExportValueError) as caught:
        import_amazon_export(source, repository=repository, sync_start=SYNC_START)

    # Assert
    assert caught.value.file_name == HISTORY_FILE
    assert caught.value.column == "Unit Price"
    assert caught.value.row_number == 4
    assert repository.outcomes == []


def test_failed_upsert_keeps_earlier_orders_and_rerun_repairs(
    database: Database, clock: FakeClock
) -> None:
    """A write failure surfaces unchanged, keeps the first order, and a re-run repairs."""
    # Arrange
    repository = RecordingRepository(database, clock=clock, fail_on_call=2)
    source = _history_source(_two_orders())

    # Act
    with pytest.raises(SyntheticWriteError) as caught:
        import_amazon_export(source, repository=repository, sync_start=SYNC_START)
    kept = repository.get_order("amazon", ORDER_ONE)
    import_amazon_export(source, repository=repository, sync_start=SYNC_START)

    # Assert
    assert caught.value is repository.failure
    assert kept is not None
    assert list(repository.list_orders()) == _sorted_orders(source)


def test_cancel_after_first_order_keeps_it_and_rerun_repairs(
    repository: RecordingRepository,
) -> None:
    """A cancel on the service's first advance keeps the first order; a re-run repairs."""
    # Arrange
    source = _history_source(_two_orders())
    token = CancellationToken()
    progress = RecordingProgress(token, cancel_label=IMPORT_LABEL)

    # Act
    with pytest.raises(OperationCancelledError):
        import_amazon_export(
            source,
            repository=repository,
            sync_start=SYNC_START,
            progress=progress,
            cancellation=token,
        )
    saved = [order.order_id for order in repository.list_orders()]
    import_amazon_export(source, repository=repository, sync_start=SYNC_START)

    # Assert
    assert saved == [ORDER_ONE]
    assert list(repository.list_orders()) == _sorted_orders(source)


def test_planted_sentinel_appears_in_no_error_or_log_record(
    repository: RecordingRepository, caplog: pytest.LogCaptureFixture
) -> None:
    """A planted cell value is absent from the error text and every log record."""
    # Arrange
    caplog.set_level(logging.DEBUG)
    source = _history_source([order_row(), order_row(Total_Owed=SENTINEL)])

    # Act
    with pytest.raises(ExportValueError) as caught:
        import_amazon_export(source, repository=repository, sync_start=SYNC_START)

    # Assert
    assert SENTINEL not in str(caught.value)
    assert SENTINEL not in caught.value.detail
    assert all(SENTINEL not in record.getMessage() for record in caplog.records)


def test_export_without_order_history_csv_raises_layout_error_before_import(
    repository: RecordingRepository,
) -> None:
    """An export holding only a refund file is a layout error with no upsert."""
    # Arrange
    refund = csv_bytes(
        REFUND_HEADER,
        [{"Order ID": ORDER_ONE, "Refund Amount": SENTINEL, "Refund Date": SENTINEL}],
    )
    source = _source({REFUND_FILE: refund})

    # Act
    with pytest.raises(ExportLayoutError) as caught:
        import_amazon_export(source, repository=repository, sync_start=SYNC_START)

    # Assert
    assert SENTINEL not in str(caught.value)
    assert repository.outcomes == []


def test_non_utf8_entry_raises_layout_error_naming_the_file() -> None:
    """A CSV entry that is not UTF-8 text is a layout error naming the entry."""
    # Arrange
    source = _source({HISTORY_FILE: b"\xff\xfe\x00bad"})

    # Act
    with pytest.raises(ExportLayoutError) as caught:
        AmazonExportAdapter(source).read()

    # Assert
    assert caught.value.file_name == HISTORY_FILE


def test_invalid_csv_header_raises_layout_error_naming_the_file() -> None:
    """A header field above the CSV reader limit is a layout error naming the entry."""
    # Arrange
    source = _source({HISTORY_FILE: b'"' + b"x" * 200_000 + b'"\n'})

    # Act
    with pytest.raises(ExportLayoutError) as caught:
        AmazonExportAdapter(source).read()

    # Assert
    assert caught.value.file_name == HISTORY_FILE
    assert "x" * 20 not in caught.value.detail


def _first_run_rows() -> list[dict[str, str]]:
    """Return the rows of the first import of the result-count scenario."""
    return [order_row(), order_row(Order_ID=ORDER_TWO, ASIN="B000SYNTH2")]


def _second_run_source() -> ZipExportSource:
    """Return the second export of the result-count scenario.

    Order one is unchanged, order two is updated (renamed and unshipped), order
    three is new with a gift payment and one cancelled row, order four is
    before the start, order five is non-USD, one refund row is an orphan, and the
    export holds a digital file, a non-CSV file, and an extra column.
    """
    unshipped = {"Ship_Date": "Not Available", "Carrier_Name_and_Tracking_Number": ""}
    rows = [
        order_row(),
        order_row(
            Order_ID=ORDER_TWO,
            ASIN="B000SYNTH2",
            Product_Name="Synthetic Gadget",
            **unshipped,
        ),
        order_row(Order_ID=ORDER_THREE, Payment_Instrument_Type="Synthetic Gift Card"),
        order_row(Order_ID=ORDER_THREE, ASIN="B000SYNTH3"),
        order_row(Order_ID=ORDER_THREE, Order_Status="Cancelled"),
        order_row(
            Order_ID=ORDER_FOUR,
            Order_Date="2024-12-31T10:00:00Z",
            Payment_Instrument_Type="Synthetic Promo Balance",
        ),
        order_row(Order_ID=ORDER_FIVE, Currency="EUR"),
    ]
    header = [*REQUIRED_COLUMNS, "Synthetic Extra"]
    refund = csv_bytes(
        REFUND_HEADER, [{"Order ID": ORDER_UNKNOWN, "Refund Amount": "1.00"}]
    )
    digital = csv_bytes(DIGITAL_HEADER, [{"Order ID": ORDER_ONE}])
    return _source(
        {
            HISTORY_FILE: order_history_bytes(rows, header=header),
            REFUND_FILE: refund,
            DIGITAL_FILE: digital,
            "Retail.OrderHistory.1/notes.txt": b"synthetic",
        }
    )


def test_import_result_counts_flags_ignored_files_and_unrecognized_columns(
    repository: RecordingRepository,
) -> None:
    """The result counts every case of one export, with flags of imported orders."""
    # Arrange
    first = _history_source(_first_run_rows())
    import_amazon_export(first, repository=repository, sync_start=SYNC_START)
    repository.outcomes.clear()

    # Act
    result = import_amazon_export(
        _second_run_source(), repository=repository, sync_start=SYNC_START
    )

    # Assert
    assert repository.outcomes == [
        (ORDER_ONE, UpsertOutcome.UNCHANGED),
        (ORDER_TWO, UpsertOutcome.UPDATED),
        (ORDER_THREE, UpsertOutcome.INSERTED),
    ]
    assert result.orders_imported == 3
    assert result.items_imported == 4
    assert result.charges_imported == 2
    assert result.skipped_before_start_count == 1
    assert result.cancelled_row_count == 1
    assert result.orphan_refund_count == 1
    assert result.skipped_non_usd_count == 1
    assert result.flagged_order_count == 2
    assert dict(result.flags) == {"partial_gift_payment": 1, "unshipped_items": 1}
    assert result.ignored_files == (DIGITAL_FILE, "Retail.OrderHistory.1/notes.txt")
    assert result.unrecognized_columns == ("Synthetic Extra",)


def test_read_reports_progress_per_classified_file(
    repository: RecordingRepository,
) -> None:
    """The read starts with the classified count and advances once per file."""
    # Arrange
    refund = csv_bytes(REFUND_HEADER, [{"Order ID": ORDER_ONE, "Refund Amount": "0"}])
    digital = csv_bytes(DIGITAL_HEADER, [{"Order ID": ORDER_ONE}])
    source = _source(
        {
            HISTORY_FILE: order_history_bytes([order_row()]),
            REFUND_FILE: refund,
            DIGITAL_FILE: digital,
        }
    )
    progress = RecordingProgress()

    # Act
    import_amazon_export(
        source, repository=repository, sync_start=SYNC_START, progress=progress
    )

    # Assert
    assert progress.calls[:5] == [
        ("start", (2, READ_LABEL)),
        ("advance", 1),
        ("advance", 1),
        ("finish", None),
        ("start", (1, IMPORT_LABEL)),
    ]


def test_read_uses_a_reporter_passed_to_read() -> None:
    """A reporter passed to ``read`` replaces the construction reporter."""
    # Arrange
    constructed = RecordingProgress()
    passed = RecordingProgress()
    adapter = AmazonExportAdapter(_history_source([order_row()]), progress=constructed)

    # Act
    adapter.read(progress=passed)

    # Assert
    assert constructed.calls == []
    assert passed.calls[0] == ("start", (1, READ_LABEL))


def test_read_checks_cancellation_between_files(
    repository: RecordingRepository,
) -> None:
    """A cancel on the first file's advance stops the read before the second file."""
    # Arrange: the second file is unparsable, so parsing it would raise a
    # layout error instead of the cancellation.
    bad_refund = b"Order ID,Refund Amount\n" + b'"' + b"x" * 200_000 + b'"\n'
    source = _source(
        {HISTORY_FILE: order_history_bytes([order_row()]), REFUND_FILE: bad_refund}
    )
    token = CancellationToken()
    progress = RecordingProgress(token, cancel_label=READ_LABEL)

    # Act
    with pytest.raises(OperationCancelledError):
        import_amazon_export(
            source,
            repository=repository,
            sync_start=SYNC_START,
            progress=progress,
            cancellation=token,
        )

    # Assert
    assert progress.calls == [
        ("start", (2, READ_LABEL)),
        ("advance", 1),
        ("finish", None),
    ]
    assert repository.outcomes == []
