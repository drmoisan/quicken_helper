"""Shared fakes and synthetic values of the grocery handler tests.

This is a plain helper module, not a ``conftest.py``; it defines no fixture.
It provides the synthetic service results, ``FakeGroceryService`` (a recording
stand-in for ``GroceryAnalysisService``), and the helpers that build a handler
context over it and call a grocery handler. No helper reads a file, a
database, or the network.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date
from decimal import Decimal
from typing import Any, cast

from sidecar_harness import (
    QueuedExecutor,
    RecordingWriter,
    finished_of,
    make_handler_context,
)

from quicken_helper.grocery.analysis import (
    AnalysisResult,
    CorrectionOutcome,
    GroceryAnalysisService,
    ListsView,
)
from quicken_helper.grocery.model import (
    BaselineSource,
    ClassSource,
    GroceryClass,
    GroceryLists,
    ListEntry,
    OverrideStatus,
)
from quicken_helper.grocery.report import (
    GroceryReport,
    ReportItem,
    ReportTotals,
    ReportTransaction,
)
from quicken_helper.sidecar.context import (
    HandlerContext,
    SidecarServices,
    SidecarState,
)
from quicken_helper.sidecar.framing import JsonObject
from quicken_helper.sidecar.handlers_grocery import (
    GROCERY_HANDLERS,
    handle_analysis_run,
)
from quicken_helper.sidecar.tasks import DeferredStart

RESULT = AnalysisResult(
    status="completed",
    items_analyzed=7,
    transactions_analyzed=3,
    flagged_count=2,
    mismatch_count=1,
)
REPORT = GroceryReport(
    totals=ReportTotals(
        subtotal=Decimal("21.82"),
        necessary=Decimal("15.28"),
        premium=Decimal("2.45"),
        discretionary=Decimal("4.09"),
    ),
    transactions=(
        ReportTransaction(
            transaction_key="synthetic-key-1",
            purchase_date=date(2026, 1, 5),
            merchant="Synthetic Grocer",
            subtotal=Decimal("1E+2"),
            necessary=Decimal("60.10"),
            premium=Decimal("30.20"),
            discretionary=Decimal("9.70"),
            status="ok",
            items=(
                ReportItem(
                    description="synthetic eggs 12 ct",
                    classification=GroceryClass.NECESSARY,
                    class_source=ClassSource.LIST,
                    baseline_source=BaselineSource.OVERRIDE,
                    flags=("review",),
                ),
            ),
        ),
    ),
)
LISTS = ListsView(
    lists=GroceryLists(
        necessary=(ListEntry(canonical="eggs", aliases=("large eggs",)),),
        discretionary=(ListEntry(canonical="candy"),),
    ),
    version="synthetic-version-1",
    error=None,
)
OUTCOME = CorrectionOutcome(version="synthetic-version-2", applied=True)
STATUS = OverrideStatus(
    path="data/grocery/baseline-overrides.json",
    present=True,
    valid=True,
    entry_count=4,
    errors=(),
)
# Valid params of each grocery method, used where only the method varies.
METHOD_PARAMS: dict[str, JsonObject] = {
    "grocery.analysis.run": {},
    "grocery.report.get": {},
    "grocery.lists.get": {},
    "grocery.lists.correct": {
        "description": "synthetic item",
        "classification": "necessary",
    },
    "grocery.overrides.status": {},
}
SYNC_METHODS = [name for name in METHOD_PARAMS if name != "grocery.analysis.run"]


class FakeGroceryService:
    """Recording stand-in for ``GroceryAnalysisService``.

    Attributes:
        calls: ``(operation, keyword arguments)`` of every call, in order.
        error: The exception every operation raises instead of returning, or
            ``None``.
        before_run: Called by ``run`` with its ``check_cancelled`` callback,
            after the call is recorded.
    """

    def __init__(
        self,
        *,
        error: BaseException | None = None,
        before_run: Callable[[Callable[[], None]], None] = lambda check: None,
    ) -> None:
        """Create a fake that returns the module's synthetic values."""
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.error = error
        self.before_run = before_run

    def _record(self, operation: str, **arguments: object) -> None:
        """Record one call and raise the configured error, if any."""
        self.calls.append((operation, arguments))
        if self.error is not None:
            raise self.error

    def run(
        self,
        *,
        date_from: date | None,
        date_to: date | None,
        reanalyze: bool,
        transactions: Mapping[str, object],
        progress: Callable[[int, int], None],
        check_cancelled: Callable[[], None],
    ) -> AnalysisResult:
        """Record the run, report progress with one repeated count, and return ``RESULT``."""
        self._record(
            "run",
            date_from=date_from,
            date_to=date_to,
            reanalyze=reanalyze,
            transactions=transactions,
        )
        self.before_run(check_cancelled)
        progress(1, 2)
        progress(1, 2)
        progress(2, 2)
        return RESULT

    def report(self, *, date_from: date | None, date_to: date | None) -> GroceryReport:
        """Record the report request and return ``REPORT``."""
        self._record("report", date_from=date_from, date_to=date_to)
        return REPORT

    def lists(self) -> ListsView:
        """Record the lists request and return ``LISTS``."""
        self._record("lists")
        return LISTS

    def correct(
        self,
        *,
        description: str,
        classification: GroceryClass,
        canonical: str | None,
    ) -> CorrectionOutcome:
        """Record the correction and return ``OUTCOME``."""
        self._record(
            "correct",
            description=description,
            classification=classification,
            canonical=canonical,
        )
        return OUTCOME

    def overrides_status(self) -> OverrideStatus:
        """Record the status request and return ``STATUS``."""
        self._record("overrides_status")
        return STATUS


def grocery_context(
    service: FakeGroceryService,
    *,
    executor: QueuedExecutor | None = None,
    state: SidecarState | None = None,
) -> tuple[HandlerContext, RecordingWriter]:
    """Return a handler context whose grocery factory returns ``service``."""

    def factory() -> GroceryAnalysisService:
        """Return the fake in place of the production service."""
        return cast("GroceryAnalysisService", service)

    return make_handler_context(
        SidecarServices(grocery_service=factory), executor, state
    )


def call(context: HandlerContext, method: str, params: JsonObject) -> JsonObject:
    """Call the synchronous handler of ``method`` and return its result."""
    result = GROCERY_HANDLERS[method](context, params)
    assert not isinstance(result, DeferredStart)
    return result


def run_to_finish(
    context: HandlerContext, sink: RecordingWriter, params: JsonObject
) -> JsonObject:
    """Start ``grocery.analysis.run`` and return its only ``task.finished`` params."""
    deferred = handle_analysis_run(context, params)
    deferred.start()
    finished = finished_of(sink)
    assert len(finished) == 1, finished
    return finished[0]
