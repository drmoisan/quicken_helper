"""Tests of ``quicken_helper.sidecar.handlers_orders_amazon`` (``orders.amazon.import``).

The import service is a fake injected through ``SidecarServices``, tasks run
inline or on a queued executor, and no file is read or written.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Any

import pytest
from sidecar_harness import (
    DispatchHarness,
    QueuedExecutor,
    finished_of,
    make_dispatch_harness,
)

from quicken_helper.orders.adapters.amazon.adapter import (
    AmazonImportResult,
    import_amazon_export,
)
from quicken_helper.orders.adapters.amazon.errors import (
    AmazonExportError,
    ExportHeaderError,
    ExportLayoutError,
    ExportOrderError,
    ExportValueError,
)
from quicken_helper.orders.adapters.amazon.source import (
    DirectoryExportSource,
    ZipExportSource,
)
from quicken_helper.orders.repository import OrderRepository
from quicken_helper.settings.model import OrdersSettings, Settings
from quicken_helper.settings.store import SettingsSnapshot
from quicken_helper.sidecar.context import (
    SidecarServices,
    amazon_export_source,
    default_import_amazon_export,
)
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import create_memory_database
from quicken_helper.utilities.progress import (
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)

METHOD = "orders.amazon.import"
FIXED_TIME = datetime(2025, 6, 1, 12, 0, tzinfo=UTC)

type Importer = Callable[[str, ProgressReporter, CancellationToken], AmazonImportResult]


def import_result() -> AmazonImportResult:
    """Return a fixed import result with every field set."""
    return AmazonImportResult(
        orders_imported=3,
        items_imported=4,
        charges_imported=2,
        skipped_before_start_count=1,
        cancelled_row_count=1,
        orphan_refund_count=1,
        skipped_non_usd_count=1,
        flagged_order_count=2,
        flags={"partial_gift_payment": 1, "unshipped_items": 1},
        ignored_files=("Digital Items.csv",),
        unrecognized_columns=("Synthetic Extra",),
    )


class FakeImporter:
    """A fake ``import_amazon_export`` that records its calls.

    Attributes:
        calls: The paths it was called with.
        events: The persistence events it recorded (``saved`` per order).
        error: Raised after the progress report when set.
        before_finish: Called before the cancellation check when set.
    """

    def __init__(
        self,
        *,
        error: BaseException | None = None,
        before_finish: Callable[[], None] | None = None,
    ) -> None:
        """Hold the configured behavior.

        Args:
            error: The exception to raise, or ``None`` to succeed.
            before_finish: A hook run before the token is checked.
        """
        self.calls: list[str] = []
        self.events: list[str] = []
        self.error = error
        self.before_finish = before_finish

    def __call__(
        self, path: str, progress: ProgressReporter, token: CancellationToken
    ) -> AmazonImportResult:
        """Report two files, save one order, then fail, cancel, or succeed."""
        self.calls.append(path)
        progress.start(2, label="Reading Amazon export")
        progress.advance()
        progress.advance()
        progress.finish()
        self.events.append("saved")
        if self.before_finish is not None:
            self.before_finish()
        check_cancelled(token)
        if self.error is not None:
            raise self.error
        return import_result()


def harness_for(importer: Importer, executor: Any = None) -> DispatchHarness:
    """Return a dispatch harness whose import service is ``importer``."""
    return make_dispatch_harness(
        SidecarServices(import_amazon_export=importer), executor=executor
    )


def test_import_returns_task_id_then_progress_then_finished_counts() -> None:
    """The response carries a task id; progress precedes the counts result."""
    # Arrange
    importer = FakeImporter()
    harness = harness_for(importer)

    # Act
    answer = harness.send(METHOD, {"path": "data/amazon-export.zip"})

    # Assert
    methods = [m.get("method") for m in harness.sink.messages if "id" not in m]
    assert answer["result"] == {"task_id": "task-1"}
    assert importer.calls == ["data/amazon-export.zip"]
    assert methods == [
        "task.progress",
        "task.progress",
        "task.progress",
        "task.finished",
    ]
    assert finished_of(harness.sink)[0]["result"] == {
        "orders_imported": 3,
        "items_imported": 4,
        "charges_imported": 2,
        "skipped_before_start_count": 1,
        "cancelled_row_count": 1,
        "orphan_refund_count": 1,
        "skipped_non_usd_count": 1,
        "flagged_order_count": 2,
        "flags": {"partial_gift_payment": 1, "unshipped_items": 1},
        "ignored_files": ["Digital Items.csv"],
        "unrecognized_columns": ["Synthetic Extra"],
    }


@pytest.mark.parametrize(
    ("params", "param", "reason"),
    [
        ({"path": "a.zip", "extra": 1}, "extra", "unknown param"),
        ({}, "path", "missing required param"),
        ({"path": 5}, "path", "must be a string"),
        ({"path": ""}, "path", "must not be empty"),
        ({"path": "   "}, "path", "must not be empty"),
    ],
)
def test_invalid_params_are_rejected_before_any_task(
    params: dict[str, Any], param: str, reason: str
) -> None:
    """An unknown key or a missing, non-string, or empty path is -32602 with no task."""
    # Arrange
    importer = FakeImporter()
    harness = harness_for(importer)

    # Act
    answer = harness.send(METHOD, params)

    # Assert
    assert answer["error"]["code"] == -32602
    assert answer["error"]["data"] == {"param": param, "reason": reason}
    assert importer.calls == []
    assert finished_of(harness.sink) == []


@pytest.mark.parametrize(
    ("error", "data"),
    [
        (
            ExportHeaderError(
                file_name="h.csv",
                missing_columns=["ASIN"],
                unexpected_columns=["Extra"],
            ),
            {
                "file": "h.csv",
                "missing_columns": ["ASIN"],
                "unexpected_columns": ["Extra"],
            },
        ),
        (
            ExportValueError(file_name="h.csv", column="Unit Price", row_number=7),
            {"file": "h.csv", "column": "Unit Price", "row": 7},
        ),
        (
            ExportOrderError(file_name="h.csv", row_number=3, check="positivity"),
            {"file": "h.csv", "row": 3, "check": "positivity"},
        ),
        (ExportLayoutError("the export holds no CSV entry"), {}),
    ],
    ids=["header", "value", "order", "layout"],
)
def test_amazon_export_error_maps_to_input_parse_error_with_data(
    error: AmazonExportError, data: dict[str, Any]
) -> None:
    """An export defect is -32004 whose data holds the detail and its location."""
    # Arrange
    harness = harness_for(FakeImporter(error=error))

    # Act
    harness.send(METHOD, {"path": "export.zip"})

    # Assert
    finished = finished_of(harness.sink)[0]
    assert finished["outcome"] == "failed"
    assert finished["error"]["code"] == -32004
    assert finished["error"]["data"] == {"detail": error.detail, **data}


def test_os_error_maps_to_io_error() -> None:
    """An ``OSError`` reading the export is -32003."""
    # Arrange
    harness = harness_for(FakeImporter(error=FileNotFoundError("export.zip")))

    # Act
    harness.send(METHOD, {"path": "export.zip"})

    # Assert
    assert finished_of(harness.sink)[0]["error"]["code"] == -32003


def test_cancellation_maps_to_task_cancelled() -> None:
    """A ``task.cancel`` sent during the import finishes the task with -32006."""
    # Arrange
    holder: list[DispatchHarness] = []

    def cancel() -> None:
        """Cancel the running task through the dispatcher."""
        holder[0].send("task.cancel", {"task_id": "task-1"}, request_id=2)

    harness = harness_for(FakeImporter(before_finish=cancel))
    holder.append(harness)

    # Act
    harness.send(METHOD, {"path": "export.zip"})

    # Assert
    finished = finished_of(harness.sink)[0]
    assert finished["outcome"] == "cancelled"
    assert finished["error"]["code"] == -32006


def test_import_while_a_task_runs_is_busy() -> None:
    """A second import while the first task is registered is -32007."""
    # Arrange
    executor = QueuedExecutor()
    harness = harness_for(FakeImporter(), executor)
    harness.send(METHOD, {"path": "first.zip"})

    # Act
    answer = harness.send(METHOD, {"path": "second.zip"}, request_id=2)

    # Assert
    assert answer["error"]["code"] == -32007
    assert len(executor.queue) == 1


def test_handler_surfaces_partial_import_failure_unchanged() -> None:
    """A failure after one saved order is reported unchanged with no rollback."""
    # Arrange
    importer = FakeImporter(error=OSError("synthetic write failure"))
    harness = harness_for(importer)

    # Act
    harness.send(METHOD, {"path": "export.zip"})

    # Assert
    finished = finished_of(harness.sink)[0]
    assert finished["error"]["code"] == -32003
    assert finished["error"]["data"] == {"detail": "synthetic write failure"}
    assert importer.events == ["saved"]


def test_default_import_amazon_export_passes_settings_start_date() -> None:
    """The default import reads the start date from the settings and passes it on."""
    # Arrange
    start = date(2025, 6, 15)
    settings = Settings(orders=OrdersSettings(sync_start_date=start))
    database = create_memory_database(build_registry(), clock=lambda: FIXED_TIME)
    recorded: dict[str, Any] = {}

    def run_import(source: object, **kwargs: Any) -> AmazonImportResult:
        """Record the arguments of the orchestrating function."""
        recorded["source"] = source
        recorded.update(kwargs)
        return import_result()

    token = CancellationToken()
    progress = FakeProgress()

    # Act
    result = default_import_amazon_export(
        "data/amazon-export.zip",
        progress,
        token,
        read_settings=lambda: SettingsSnapshot(settings, "file", ()),
        database=lambda: database,
        clock=lambda: FIXED_TIME,
        run_import=run_import,
    )
    database.engine.dispose()

    # Assert
    assert result == import_result()
    assert recorded["sync_start"] == start
    assert isinstance(recorded["repository"], OrderRepository)
    assert isinstance(recorded["source"], ZipExportSource)
    assert recorded["progress"] is progress
    assert recorded["cancellation"] is token


@pytest.mark.parametrize(
    ("path", "kind"),
    [
        ("data/amazon-export.zip", ZipExportSource),
        ("data/AMAZON-EXPORT.ZIP", ZipExportSource),
        ("data/amazon-export", DirectoryExportSource),
    ],
)
def test_amazon_export_source_selects_zip_or_folder(path: str, kind: type) -> None:
    """A ``.zip`` path is read as an archive; any other path as a folder."""
    # Act
    source = amazon_export_source(path)

    # Assert
    assert isinstance(source, kind)


def test_services_default_to_the_amazon_import_functions() -> None:
    """The service default is the production import over the orchestrating function."""
    # Act
    services = SidecarServices()

    # Assert
    assert services.import_amazon_export is default_import_amazon_export
    assert default_import_amazon_export.__kwdefaults__ is not None
    assert default_import_amazon_export.__kwdefaults__["run_import"] is (
        import_amazon_export
    )


class FakeProgress:
    """A progress reporter that ignores every call."""

    def start(self, total: int | None, *, label: str = "") -> None:
        """Ignore the start."""

    def advance(self, count: int = 1) -> None:
        """Ignore the advance."""

    def finish(self) -> None:
        """Ignore the finish."""
