"""Step, run, and task-runner tests of ``conversion_pipeline`` ([P2-T3], split for size).
Records are inline; the default loader and writer use only the monkeypatched seams
``qif_loader.open_for_read`` and ``qif_writer._open_for_write``, so no file is used."""

from __future__ import annotations

import copy
import io
import operator
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Literal

import pytest

from quicken_helper.controllers import (
    conversion_pipeline as cp,
    pipeline as pl,
    qif_loader,
    task_runner,
    transaction_filters,
)
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.legacy import qif_writer
from quicken_helper.utilities.progress import CancellationToken, OperationCancelledError

type Ctx = cp.ConversionContext
type Event = tuple[object, ...]
type Record = dict[str, Any]
type Call = tuple[tuple[Any, ...], dict[str, Any]]
type HookPoint = Literal["start", "finish"] | int
type Hooks = dict[HookPoint, Callable[[], object]]

# Short alias of the function under test, so each call fits on one line.
run_conversion = cp.run_conversion_pipeline

IN_PATH = Path("in") / "bank.qif"
OUT_PATH = Path("out") / "bank.csv"
STEP_NAMES = ("load", "filter_date_range", "filter_payees", "write")
STEP_ROLES = ["source", "transform", "transform", "sink"]
REVERSED_NAMES = ("load", "filter_payees", "filter_date_range", "write")

# An account header block followed by two bank entries; the parser matches
# transactions and checks the token only inside account-headed registers.
TWO_ENTRY_QIF = (
    "!Account\nNChecking\nTBank\n^\n!Type:Bank\nD01/01/2024\nT-1.00\nPShop 1\n^\n"
    "D01/02/2024\nT-2.00\nPShop 2\n^\n"
)
# The date bounds below remove the first and last record; "Coffee" matches three
# payees under the default options and one under startswith, case-sensitive, all.
RECORDS: tuple[Record, ...] = (
    {"date": "01/02/2025", "payee": "Coffee Grocer", "amount": "-4.00"},
    {"date": "01/10/2025", "payee": "coffee shop", "amount": "-3.00"},
    {"date": "01/20/2025", "payee": "Grocer Mart", "amount": "-50.00"},
    {"date": "02/15/2025", "payee": "Coffee Bar", "amount": "-2.00"},
)
DATE_OPTIONS: dict[str, Any] = {"date_from": "2025-01-05", "date_to": "2025-02-01"}
PAYEE_OPTIONS: dict[str, Any] = {
    "payee_queries": ("Coffee", "Coffee G"),
    "payee_match_mode": "startswith",
    "payee_case_sensitive": True,
    "payee_combine": "all",
}


class RecordingReporter:
    """Reporter appending ``("start", total, label)``, ``("advance", count)``, and
    ``("finish",)`` to ``events``; test steps append ``("step", name)``. ``hooks`` maps
    a point (``"start"``, ``"finish"``, or the 1-based advance number) to a callable
    run after recording, such as ``token.cancel`` or a function that raises."""

    def __init__(self, hooks: Hooks | None = None) -> None:
        """Store the optional hooks and start with no events."""
        self.events: list[Event] = []
        self._hooks = hooks or {}

    def _record(self, event: Event, point: HookPoint) -> None:
        """Append ``event``, then run the hook registered for ``point``, if any."""
        self.events.append(event)
        # A registered hook may cancel a token or raise once the event is recorded.
        if point in self._hooks:
            self._hooks[point]()

    def start(self, total: int | None, *, label: str = "") -> None:
        """Record ``start``."""
        self._record(("start", total, label), "start")

    def advance(self, count: int = 1) -> None:
        """Record ``advance`` with the hook point of this call number."""
        number = 1 + sum(event[0] == "advance" for event in self.events)
        self._record(("advance", count), number)

    def finish(self) -> None:
        """Record ``finish``."""
        self._record(("finish",), "finish")


def conversion_events(count: int) -> list[Event]:
    """Return start(4, "conversion"), ``count`` advances, and finish."""
    return [("start", 4, "conversion"), *[("advance", 1)] * count, ("finish",)]


def same(left: Sequence[object], right: Sequence[object]) -> bool:
    """Return whether the two sequences hold the same objects by identity, in order."""
    return len(left) == len(right) and all(map(operator.is_, left, right))


class MemoryText(io.StringIO):
    """In-memory text stream; ``close`` keeps it readable, ``read`` may cancel a token."""

    def __init__(self, text: str = "", token: CancellationToken | None = None) -> None:
        """Hold ``text`` and the optional token that ``read`` cancels."""
        super().__init__(text)
        self._token = token

    def read(self, size: int | None = -1) -> str:
        """Cancel the token when one is held, then return the text."""
        if self._token is not None:
            self._token.cancel()
        return super().read(size)

    def close(self) -> None:
        """Ignore the close of the writer's ``with`` block so the text stays readable."""


def install_io(
    monkeypatch: pytest.MonkeyPatch, text: str, token: CancellationToken | None = None
) -> tuple[list[object], dict[str, MemoryText]]:
    """Serve ``text`` on reads (cancelling ``token`` if given); return reads and writes."""
    reads: list[object] = []
    store: dict[str, MemoryText] = {}

    def fake_read(path: Path, binary: bool = False, **kw: object) -> MemoryText:
        """Record the path and return a new stream (the loader reads twice)."""
        reads.append(path)
        return MemoryText(text, token)

    def fake_write(path: Path, binary: bool = False, **kw: object) -> MemoryText:
        """Return a new stream stored under ``str(path)``; nothing touches disk."""
        store[str(path)] = MemoryText()
        return store[str(path)]

    monkeypatch.setattr(qif_loader, "open_for_read", fake_read)
    monkeypatch.setattr(qif_writer, "_open_for_write", fake_write)
    return reads, store


class FakeIO:
    """Loader and writer recording ``(args, kwargs)``; the loader returns records, stats."""

    def __init__(self, stats: ParseStats | None = None) -> None:
        """Hold the records and the statistics the loader returns."""
        self.loads: list[Call] = []
        self.writes: list[Call] = []
        self.records: list[Record] = list(RECORDS)
        self.stats = stats if stats is not None else ParseStats(transactions_parsed=4)

    def load(self, *args: Any, **kwargs: Any) -> tuple[list[Record], ParseStats]:
        """Record the call and return the records and statistics."""
        self.loads.append((args, kwargs))
        return self.records, self.stats

    def write(self, *args: Any, **kwargs: Any) -> None:
        """Record the call."""
        self.writes.append((args, kwargs))

    def registry(self) -> dict[str, pl.PipelineStep[Ctx]]:
        """Return the conversion step registry over this loader and writer."""
        return cp.conversion_step_registry(loader=self.load, writer=self.write)

    def pipeline(self) -> pl.Pipeline[Ctx]:
        """Return the default pipeline over this loader and writer."""
        return cp.default_conversion_pipeline(loader=self.load, writer=self.write)


def make_context(**options: Any) -> Ctx:
    """Return a context over ``RECORDS`` with a request built from ``options``."""
    request = cp.ConversionRequest(input_path=IN_PATH, output_path=OUT_PATH, **options)
    return cp.ConversionContext(request, RECORDS, ParseStats(transactions_parsed=4))


def assert_filter_result(result: Ctx, context: Ctx, expected: list[Record]) -> None:
    """Assert a filter step's new context: the expected tuple, same request and stats."""
    assert result is not context
    assert isinstance(result.transactions, tuple)
    assert list(result.transactions) == expected
    assert result.request is context.request and result.stats is context.stats
    # Each kept record is an input record by identity.
    assert all(any(r is s for s in context.transactions) for r in result.transactions)


@pytest.mark.parametrize("options", [DATE_OPTIONS, {}], ids=["bounds", "empty"])
def test_filter_date_range_step_matches_helper(options: dict[str, Any]) -> None:
    """The date step returns the helper's result as a new context and keeps the input."""
    # Arrange
    context = make_context(**options)
    before = copy.deepcopy(context)
    bounds = (options.get("date_from", ""), options.get("date_to", ""))
    expected = transaction_filters.filter_date_range(list(RECORDS), *bounds)
    # Act
    result = cp.filter_date_range_step(context, None)
    # Assert
    assert expected == ([RECORDS[1], RECORDS[2]] if options else list(RECORDS))
    assert_filter_result(result, context, expected)
    assert context == before


@pytest.mark.parametrize("options", [PAYEE_OPTIONS, {}], ids=["queries", "empty"])
def test_filter_payees_step_matches_helper(options: dict[str, Any]) -> None:
    """The payee step returns the helper's result as a new context and keeps the input."""
    # Arrange
    context = make_context(**options)
    before = copy.deepcopy(context)
    request = context.request
    queries = list(request.payee_queries)
    expected = transaction_filters.apply_multi_payee_filters(
        list(RECORDS),
        queries,
        mode=request.payee_match_mode,
        case_sensitive=request.payee_case_sensitive,
        combine=request.payee_combine,
    )
    default = transaction_filters.apply_multi_payee_filters(list(RECORDS), queries)
    # Act
    result = cp.filter_payees_step(context, None)
    # Assert
    # With queries, the non-default options must change the result; without, none apply.
    if options:
        assert expected == [RECORDS[0]] != default
    else:
        assert expected == list(RECORDS)
    assert_filter_result(result, context, expected)
    assert context == before


def test_filter_steps_pass_request_options_unchanged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Both filter steps pass the request options as stored, positional records first."""
    # Arrange
    calls: dict[str, Call] = {}

    def recorder(key: str) -> Any:
        """Return a filter stand-in that records its call under ``key`` and keeps all."""

        def record(*args: Any, **kwargs: Any) -> list[Record]:
            """Record the call and return every record."""
            calls[key] = (args, kwargs)
            return list(args[0])

        return record

    monkeypatch.setattr(transaction_filters, "filter_date_range", recorder("date"))
    monkeypatch.setattr(
        transaction_filters, "apply_multi_payee_filters", recorder("payee")
    )
    dates = (" 2025-01-05 ", " 2025-02-01 ")
    options: dict[str, Any] = {"payee_queries": ("Grocer", "Coffee")}
    options |= {"payee_combine": "all"}
    options |= {"payee_match_mode": "glob", "payee_case_sensitive": True}
    context = make_context(date_from=dates[0], date_to=dates[1], **options)
    # Act
    cp.filter_date_range_step(context, None)
    cp.filter_payees_step(context, None)
    # Assert
    (date_args, date_kwargs), (payee_args, payee_kwargs) = calls["date"], calls["payee"]
    assert date_args == (list(RECORDS), *dates) and date_kwargs == {}
    assert payee_args == (list(RECORDS), ["Grocer", "Coffee"])
    assert payee_kwargs == {"mode": "glob", "case_sensitive": True, "combine": "all"}
    assert [type(date_args[0]), type(payee_args[0]), type(payee_args[1])] == [list] * 3
    assert same(date_args[0], RECORDS) and same(payee_args[0], RECORDS)


def test_default_pipeline_shape() -> None:
    """The default pipeline has the default name, the four step names, and their roles."""
    # Arrange
    registry = cp.conversion_step_registry()
    # Act
    pipeline = cp.default_conversion_pipeline()
    # Assert
    assert cp.DEFAULT_CONVERSION_STEP_NAMES == STEP_NAMES == pipeline.step_names
    assert pipeline.name == cp.DEFAULT_CONVERSION_PIPELINE_NAME == "conversion"
    # Read the role of each default step, in the default order.
    roles: list[pl.StepRole] = [registry[name].role for name in STEP_NAMES]
    assert roles == STEP_ROLES


def test_reordered_filters_produce_same_records() -> None:
    """Running the filters in reverse order yields the same records in the same order."""
    # Arrange
    default_io, reversed_io = FakeIO(), FakeIO()
    request = make_context(**DATE_OPTIONS, payee_queries=("Coffee", "Grocer")).request
    reordered = pl.build_pipeline("reordered", REVERSED_NAMES, reversed_io.registry())
    # Act
    first = run_conversion(request, pipeline=default_io.pipeline())
    second = run_conversion(request, pipeline=reordered)
    # Assert
    assert reordered.step_names == REVERSED_NAMES
    assert same(first.transactions, second.transactions)
    assert 0 < len(first.transactions) < len(RECORDS)


def test_load_step_forwards_request_fields_and_stores_result() -> None:
    """The load step calls the loader positionally and stores records and stats."""
    # Arrange
    fake = FakeIO()
    token = CancellationToken()
    context = make_context(encoding="latin-1")
    # Act
    result = fake.registry()["load"].run(context, token)
    # Assert
    assert context.request.input_path != context.request.output_path
    assert fake.loads == [((IN_PATH, "latin-1", token), {})]
    assert fake.loads[0][0][2] is token
    assert result.transactions == tuple(fake.records)
    assert same(result.transactions, fake.records)
    assert result.stats is fake.stats and result.request is context.request
    assert fake.writes == []


def test_write_step_forwards_records_and_request() -> None:
    """The write step passes a list of the records and the request, and returns the context."""
    # Arrange
    fake = FakeIO()
    context = make_context()
    # Act
    result = fake.registry()["write"].run(context, None)
    # Assert
    assert result is context
    assert len(fake.writes) == 1
    args, kwargs = fake.writes[0]
    assert kwargs == {} and len(args) == 2
    assert same(args[0], RECORDS) and type(args[0]) is list
    assert args[1] is context.request and fake.loads == []


def test_run_returns_filtered_records_and_stats() -> None:
    """A run forwards the token, encoding, and reporter, and returns the filtered context."""
    # Arrange
    fake = FakeIO()
    token = CancellationToken()
    reporter = RecordingReporter()
    request = make_context(**DATE_OPTIONS, encoding="latin-1").request
    pipe = fake.pipeline()
    # Act
    out = run_conversion(request, pipeline=pipe, progress=reporter, cancellation=token)
    # Assert
    assert fake.loads == [((IN_PATH, "latin-1", token), {})]
    assert fake.loads[0][0][2] is token
    assert same(out.transactions, (RECORDS[1], RECORDS[2]))
    assert len(fake.writes) == 1 and fake.writes[0][0][1] is request
    assert fake.writes[0][0][0] == list(out.transactions)
    assert out.stats is fake.stats and out.request is request
    assert reporter.events == conversion_events(4)


def test_run_continues_after_parse_errors() -> None:
    """Parse warnings are kept in the context and the write still runs."""
    # Arrange
    stats = ParseStats(transactions_parsed=4)
    stats.add_error("line 3: bad date")
    fake = FakeIO(stats=stats)
    # Act
    result = run_conversion(make_context().request, pipeline=fake.pipeline())
    # Assert
    assert len(fake.writes) == 1 and result.stats is stats
    assert stats.errors == ["line 3: bad date"]


def test_run_uses_supplied_pipeline(monkeypatch: pytest.MonkeyPatch) -> None:
    """A supplied pipeline runs in place of the default; the default loader is not reached."""
    # Arrange
    reads, _ = install_io(monkeypatch, TWO_ENTRY_QIF)
    reporter = RecordingReporter()
    names = ("custom_source", "custom_sink")

    def make(name: str, role: pl.StepRole) -> pl.PipelineStep[Ctx]:
        """Return a step that records its name and returns the context."""

        def run(context: Ctx, _: CancellationToken | None) -> Ctx:
            """Record the step name."""
            reporter.events.append(("step", name))
            return context

        return pl.PipelineStep(name, run, role)

    custom = pl.Pipeline("custom", [make(names[0], "source"), make(names[1], "sink")])
    # Act
    run_conversion(make_context().request, pipeline=custom, progress=reporter)
    # Assert
    # Each custom step records itself, then the pipeline reports one unit.
    body = [event for name in names for event in (("step", name), ("advance", 1))]
    assert reporter.events == [("start", 2, "custom"), *body, ("finish",)]
    assert reads == []


def test_run_without_pipeline_uses_default_loader_and_writer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without a pipeline, the default loader reads the QIF and the flat CSV writer writes."""
    # Arrange
    reads, store = install_io(monkeypatch, TWO_ENTRY_QIF)
    request = cp.ConversionRequest(input_path=IN_PATH, output_path=OUT_PATH)
    # Act
    result = run_conversion(request)
    # Assert
    lines = store[str(OUT_PATH)].getvalue().splitlines()
    assert lines[0].startswith("account,type,date")
    assert len(lines) == 1 + len(result.transactions) == 3
    assert reads and all(path == IN_PATH for path in reads)


def test_load_cancellation_propagates_from_parser(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A token cancelled while the QIF is read stops the run unwrapped before the write."""
    # Arrange
    token = CancellationToken()
    install_io(monkeypatch, TWO_ENTRY_QIF, token)
    fake = FakeIO()
    reporter = RecordingReporter()
    pipe = cp.default_conversion_pipeline(writer=fake.write)
    request = make_context().request
    # Act
    with pytest.raises(OperationCancelledError) as caught:
        run_conversion(request, pipeline=pipe, progress=reporter, cancellation=token)
    # Assert
    assert type(caught.value) is OperationCancelledError
    assert fake.writes == []
    assert reporter.events == conversion_events(0)


def submit_conversion(
    request: cp.ConversionRequest,
    reporter: RecordingReporter,
    cancel: CancellationToken,
) -> task_runner.TaskOutcome[Ctx]:
    """Submit a conversion run to a ``TaskRunner`` over ``InlineExecutor``; return the outcome."""
    runner = task_runner.TaskRunner(task_runner.InlineExecutor())
    handle = runner.submit(
        lambda progress, token: cp.run_conversion_pipeline(
            request, progress=progress, cancellation=token
        ),
        progress=reporter,
        cancellation=cancel,
    )
    return handle.outcome()


def test_task_runner_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    """A conversion through the inline runner succeeds with the final context as value."""
    # Arrange
    _, store = install_io(monkeypatch, TWO_ENTRY_QIF)
    reporter = RecordingReporter()
    request = make_context().request
    # Act
    outcome = submit_conversion(request, reporter, CancellationToken())
    # Assert
    assert outcome.status == "succeeded"
    assert isinstance(outcome.value, cp.ConversionContext)
    assert outcome.value.request is request and len(outcome.value.transactions) == 2
    assert list(store) == [str(OUT_PATH)]
    assert reporter.events == conversion_events(4)


def test_task_runner_cancelled_before_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """A token cancelled before the run yields a cancelled outcome and no read."""
    # Arrange
    reads, store = install_io(monkeypatch, TWO_ENTRY_QIF)
    reporter = RecordingReporter()
    token = CancellationToken()
    token.cancel()
    # Act
    outcome = submit_conversion(make_context().request, reporter, token)
    # Assert
    assert outcome.status == "cancelled"
    assert (reads, store) == ([], {})
    assert reporter.events == conversion_events(0)


def test_task_runner_failed_writer_reports_step_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A writer that raises yields a failed outcome holding a PipelineStepError for write."""
    # Arrange
    install_io(monkeypatch, TWO_ENTRY_QIF)
    error = RuntimeError("disk full")

    def failing_writer(*args: object, **kwargs: object) -> None:
        """Raise the write error."""
        raise error

    monkeypatch.setattr(qif_writer, "write_csv_flat", failing_writer)
    reporter = RecordingReporter()
    # Act
    outcome = submit_conversion(make_context().request, reporter, CancellationToken())
    # Assert
    assert outcome.status == "failed"
    assert isinstance(outcome.error, pl.PipelineStepError)
    assert outcome.error.step_name == "write" and outcome.error.__cause__ is error
    assert reporter.events == conversion_events(3)
