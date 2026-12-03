"""Unit tests for pipeline construction rules and pipeline runs (progress, cancellation, errors)."""

from __future__ import annotations

import functools
import itertools
from collections.abc import Sequence
from typing import Literal

import pytest

from quicken_helper.controllers.pipeline import (
    DuplicateStepError,
    MissingRequiredStepError,
    Pipeline,
    PipelineConfigurationError,
    PipelineStep,
    PipelineStepError,
    StepOrderError,
    StepRole,
    UnknownStepError,
    build_pipeline,
    step_registry,
)
from quicken_helper.utilities.progress import CancellationToken, OperationCancelledError

type Ctx = tuple[str, ...]
type Event = tuple[object, ...]
type HookPoint = Literal["start", "finish"] | int
type CancelHook = tuple[HookPoint, CancellationToken]
type FailHook = tuple[HookPoint, BaseException]

INITIAL: Ctx = ("init",)


class RecordingReporter:
    """Reporter recording ``events`` (start, advance, finish, and ``("step", name)`` from steps).

    Hook points: ``"start"``, ``"finish"``, or the 1-based ``advance`` number; after recording,
    ``cancel=(point, token)`` cancels the token and ``fail=(point, error)`` raises the error.
    """

    def __init__(
        self, *, cancel: CancelHook | None = None, fail: FailHook | None = None
    ) -> None:
        """Store the hooks and start with no events."""
        self.events: list[Event] = []
        self._cancel = cancel
        self._fail = fail

    def _hooks(self, point: HookPoint) -> None:
        """Run the cancel and raise hooks registered for ``point``."""
        # Cancel first so a hook point may both cancel and raise.
        if self._cancel is not None and self._cancel[0] == point:
            self._cancel[1].cancel()
        if self._fail is not None and self._fail[0] == point:
            raise self._fail[1]

    def start(self, total: int | None, *, label: str = "") -> None:
        """Record ``start`` and run its hooks."""
        self.events.append(("start", total, label))
        self._hooks("start")

    def advance(self, count: int = 1) -> None:
        """Record ``advance`` and run the hooks of this call number."""
        self.events.append(("advance", count))
        self._hooks(sum(event[0] == "advance" for event in self.events))

    def finish(self) -> None:
        """Record ``finish`` and run its hooks."""
        self.events.append(("finish",))
        self._hooks("finish")


def role_of(name: str) -> StepRole:
    """Return ``source`` for names starting ``src``, ``sink`` for ``sink``, else ``transform``."""
    # The test step names encode their role in the prefix before any digits.
    roles: dict[str, StepRole] = {"src": "source", "sink": "sink"}
    return roles.get(name.rstrip("0123456789"), "transform")


def make_step(
    name: str,
    *,
    events: list[Event] | None = None,
    tokens: list[CancellationToken | None] | None = None,
    error: BaseException | None = None,
) -> PipelineStep[Ctx]:
    """Return a step appending its name to the context; records events/tokens, raises ``error``."""

    def run(context: Ctx, cancellation: CancellationToken | None) -> Ctx:
        """Record the call, then raise ``error`` or extend the context."""
        if events is not None:
            events.append(("step", name))
        if tokens is not None:
            tokens.append(cancellation)
        if error is not None:
            raise error
        return (*context, name)

    return PipelineStep(name, run, role_of(name))


def make_registry(events: list[Event] | None = None) -> dict[str, PipelineStep[Ctx]]:
    """Return a registry whose insertion order differs from every run order."""
    names = ("sink", "t3", "t2", "t1", "src", "src2", "sink2")
    # One recording step per name, inserted sink-first.
    return {name: make_step(name, events=events) for name in names}


# Shared registry without recording; steps are frozen, so tests may share it.
PLAIN = make_registry()


@pytest.mark.parametrize(
    "error_type",
    [UnknownStepError, DuplicateStepError, MissingRequiredStepError, StepOrderError],
)
def test_configuration_errors_derive_from_value_error(error_type: type) -> None:
    """Each configuration error is a PipelineConfigurationError and a ValueError."""
    # Arrange / Act / Assert
    assert issubclass(error_type, PipelineConfigurationError)
    assert issubclass(PipelineConfigurationError, ValueError)
    assert issubclass(error_type, ValueError)


def test_pipeline_step_error_is_not_configuration_error() -> None:
    """PipelineStepError is a plain Exception, not a configuration error."""
    # Arrange / Act / Assert
    assert issubclass(PipelineStepError, Exception)
    assert not issubclass(PipelineStepError, PipelineConfigurationError)
    assert not issubclass(PipelineStepError, ValueError)


def test_pipeline_step_rejects_empty_name() -> None:
    """A step with an empty name raises ValueError."""
    # Arrange
    run = make_step("t1").run
    # Act / Assert
    with pytest.raises(ValueError, match="name"):
        PipelineStep("", run)


def test_pipeline_rejects_empty_name() -> None:
    """A pipeline with an empty name raises ValueError."""
    # Arrange
    steps = [make_step("src"), make_step("sink")]
    # Act / Assert
    with pytest.raises(ValueError, match="name"):
        Pipeline("", steps)


def test_pipeline_copies_steps_at_construction() -> None:
    """Mutating the caller's list after construction leaves step_names unchanged."""
    # Arrange
    steps = [make_step("src"), make_step("sink")]
    pipeline = Pipeline("copy", steps)
    # Act
    steps.insert(1, make_step("t1"))
    steps.clear()
    # Assert
    assert pipeline.step_names == ("src", "sink")
    assert pipeline.name == "copy"


# One AC-3 input per row: id, space-separated step names, error type, step_name, and
# the name or role whose repr the message contains; rule 1 is build_pipeline only.
type RuleCase = tuple[str, str, type[PipelineConfigurationError], str | None, str]
RULE_CASES: tuple[RuleCase, ...] = (
    ("unknown", "src nope other sink", UnknownStepError, "nope", "nope"),
    ("repeated", "src t1 t2 t1 t2 sink", DuplicateStepError, "t1", "t1"),
    ("empty", "", MissingRequiredStepError, None, "source"),
    ("no-source", "t1 sink", MissingRequiredStepError, None, "source"),
    ("no-sink", "src t1", MissingRequiredStepError, None, "sink"),
    ("both-missing", "t1 t2", MissingRequiredStepError, None, "source"),
    ("second-source", "src t1 src2 sink", StepOrderError, "src2", "src2"),
    ("second-sink", "src sink2 t1 sink", StepOrderError, "sink2", "sink2"),
    ("source-not-first", "t1 src sink", StepOrderError, "src", "src"),
    ("sink-not-last", "src sink t1", StepOrderError, "sink", "sink"),
    ("both-misplaced", "sink t1 src", StepOrderError, "sink", "sink"),
)

# Pair every case with both entry points, except rule 1 (build_pipeline only).
RULE_PARAMS = [
    pytest.param(case, via, id=f"{case[0]}-{via}")
    for case in RULE_CASES
    for via in ("Pipeline", "build_pipeline")
    if via == "build_pipeline" or case[0] != "unknown"
]


@pytest.mark.parametrize(("case", "via"), RULE_PARAMS)
def test_construction_rule_violation(case: RuleCase, via: str) -> None:
    """Each AC-3 input raises its error type with the stated step_name and repr in the message."""
    # Arrange
    _, names_text, error_type, step_name, token = case
    names = names_text.split()
    # Act
    with pytest.raises(PipelineConfigurationError) as caught:
        # Pipeline receives resolved steps; build_pipeline receives names.
        if via == "Pipeline":
            Pipeline("rules", [PLAIN[name] for name in names])
        else:
            build_pipeline("rules", names, PLAIN)
    # Assert
    assert type(caught.value) is error_type
    assert caught.value.step_name == step_name
    assert repr(token) in str(caught.value)


def test_rule_order_unknown_before_duplicate() -> None:
    """An unknown name wins over an earlier repeated name (rule 1 before rule 2)."""
    # Arrange
    names = ("src", "t1", "t1", "nope", "sink")
    # Act
    with pytest.raises(PipelineConfigurationError) as caught:
        build_pipeline("order", names, PLAIN)
    # Assert
    assert type(caught.value) is UnknownStepError
    assert caught.value.step_name == "nope"


def test_rule_order_duplicate_before_missing_sink() -> None:
    """A repeated name wins over a missing sink (rule 2 before rule 3)."""
    # Arrange
    steps = [PLAIN["src"], PLAIN["t1"], PLAIN["t1"]]
    # Act
    with pytest.raises(PipelineConfigurationError) as caught:
        Pipeline("order", steps)
    # Assert
    assert type(caught.value) is DuplicateStepError
    assert caught.value.step_name == "t1"


def test_rule_order_missing_before_order() -> None:
    """A missing sink wins over a misplaced source (rule 3 before rule 4)."""
    # Arrange
    steps = [PLAIN["t1"], PLAIN["src"]]
    # Act
    with pytest.raises(PipelineConfigurationError) as caught:
        Pipeline("order", steps)
    # Assert
    assert type(caught.value) is MissingRequiredStepError
    assert caught.value.step_name is None
    assert repr("sink") in str(caught.value)


def test_step_registry_preserves_input_order() -> None:
    """step_registry maps each name to its step by identity, in input order."""
    # Arrange
    steps = [make_step("t2"), make_step("src"), make_step("t1")]
    # Act
    registry = step_registry(steps)
    # Assert
    assert list(registry) == ["t2", "src", "t1"]
    assert all(registry[step.name] is step for step in steps)


def test_step_registry_rejects_duplicate_names() -> None:
    """step_registry raises DuplicateStepError naming the first repeated name."""
    # Arrange
    steps = [make_step("t1"), make_step("t2"), make_step("t1"), make_step("t2")]
    # Act
    with pytest.raises(DuplicateStepError) as caught:
        step_registry(steps)
    # Assert
    assert caught.value.step_name == "t1"
    assert repr("t1") in str(caught.value)


def expected_order_offender(steps: Sequence[PipelineStep[Ctx]]) -> str | None:
    """Return the first source not at index 0 or sink not last (rule 4 text), else None."""
    # Required position of each role; transforms may sit anywhere.
    required = {"source": 0, "sink": len(steps) - 1}
    # Scan in list order for the first source or sink away from its position.
    for index, step in enumerate(steps):
        if required.get(step.role, index) != index:
            return step.name
    return None


# Every ordering of the source, the sink, and two transforms (24 cases).
PLACEMENTS = list(itertools.permutations(("src", "sink", "t1", "t2")))


@pytest.mark.parametrize("names", PLACEMENTS, ids="-".join)
def test_every_source_sink_placement(names: tuple[str, ...]) -> None:
    """Construction succeeds exactly when src is first and sink last; else StepOrderError names the offender."""
    # Arrange
    steps = [PLAIN[name] for name in names]
    valid = names[0] == "src" and names[-1] == "sink"
    offender = expected_order_offender(steps)
    # Act / Assert
    # A valid placement constructs; every other placement names the offender.
    if valid:
        assert offender is None
        assert Pipeline("placement", steps).step_names == names
    else:
        with pytest.raises(StepOrderError) as caught:
            Pipeline("placement", steps)
        assert caught.value.step_name == offender


FOUR = ("src", "t1", "t2", "sink")


def four_step_pipeline(
    events: list[Event] | None = None,
    *,
    tokens: list[CancellationToken | None] | None = None,
    t1_error: BaseException | None = None,
) -> Pipeline[Ctx]:
    """Return the pipeline "four" over src, t1, t2, sink; t1 raises ``t1_error`` when given."""
    errors = {"t1": t1_error}
    # Only t1 receives the error; every step records events and tokens.
    steps = [
        make_step(n, events=events, tokens=tokens, error=errors.get(n)) for n in FOUR
    ]
    return Pipeline("four", steps)


def events_of(total: int, names: Sequence[str], label: str = "four") -> list[Event]:
    """Return start(total, label), then step and advance(1) per name, then finish."""
    # Each completed step records itself, then the pipeline reports one unit.
    body = [event for name in names for event in (("step", name), ("advance", 1))]
    return [("start", total, label), *body, ("finish",)]


# Events of a four-step run whose step t1 raises: no advance follows t1.
T1_FAILURE_EVENTS = [*events_of(4, ("src",))[:-1], ("step", "t1"), ("finish",)]

# Every ordered selection of the transforms: sizes 0 to 3, each permutation (16).
SELECTIONS = [
    s for n in range(4) for s in itertools.permutations(("t1", "t2", "t3"), n)
]


@pytest.mark.parametrize("selection", SELECTIONS, ids=lambda s: "-".join(s) or "none")
def test_run_applies_every_ordered_selection(selection: tuple[str, ...]) -> None:
    """run returns the left fold in selection order; events are start, step/advance per step, finish."""
    # Arrange
    reporter = RecordingReporter()
    names = ("src", *selection, "sink")
    pipeline = build_pipeline("selection-run", names, make_registry(reporter.events))
    expected = functools.reduce(lambda ctx, n: PLAIN[n].run(ctx, None), names, INITIAL)
    # Act
    result = pipeline.run(INITIAL, progress=reporter)
    # Assert
    assert result == expected == (*INITIAL, *names)
    assert reporter.events == events_of(len(names), names, "selection-run")


@pytest.mark.parametrize("k", range(4))
def test_run_cancelled_before_step_k(k: int) -> None:
    """A token cancelled before step k raises unwrapped; k advances and one finish are recorded."""
    # Arrange
    token = CancellationToken()
    # k = 0 cancels before the run; otherwise the k-th advance cancels.
    if k == 0:
        token.cancel()
    reporter = RecordingReporter(cancel=(k, token) if k else None)
    pipeline = four_step_pipeline(reporter.events)
    # Act
    with pytest.raises(OperationCancelledError) as caught:
        pipeline.run(INITIAL, progress=reporter, cancellation=token)
    # Assert
    assert type(caught.value) is OperationCancelledError
    assert reporter.events == events_of(4, FOUR[:k])


def test_run_cancel_after_last_step_completes() -> None:
    """A cancellation on the last advance does not raise; the final context is returned."""
    # Arrange
    token = CancellationToken()
    reporter = RecordingReporter(cancel=(4, token))
    pipeline = four_step_pipeline(reporter.events)
    # Act
    result = pipeline.run(INITIAL, progress=reporter, cancellation=token)
    # Assert
    assert result == (*INITIAL, *FOUR)
    assert token.is_cancelled
    assert reporter.events == events_of(4, FOUR)


def test_run_step_raising_cancellation_is_not_wrapped() -> None:
    """OperationCancelledError raised by a step propagates as the same object."""
    # Arrange
    error = OperationCancelledError("stop")
    reporter = RecordingReporter()
    pipeline = four_step_pipeline(reporter.events, t1_error=error)
    # Act
    with pytest.raises(OperationCancelledError) as caught:
        pipeline.run(INITIAL, progress=reporter)
    # Assert
    assert caught.value is error
    assert reporter.events == T1_FAILURE_EVENTS


def test_run_wraps_step_error() -> None:
    """A RuntimeError in t1 becomes PipelineStepError naming t1 with the error as cause."""
    # Arrange
    error = RuntimeError("boom")
    reporter = RecordingReporter()
    pipeline = four_step_pipeline(reporter.events, t1_error=error)
    # Act
    with pytest.raises(PipelineStepError) as caught:
        pipeline.run(INITIAL, progress=reporter)
    # Assert
    assert caught.value.step_name == "t1"
    assert repr("t1") in str(caught.value)
    assert caught.value.__cause__ is error
    assert reporter.events == T1_FAILURE_EVENTS


def reporter_error_run(raise_at: HookPoint) -> tuple[object, object, list[Event]]:
    """Run "four" with a reporter that raises at ``raise_at``; return (error, raised, events)."""
    error = RuntimeError(f"reporter failed at {raise_at}")
    reporter = RecordingReporter(fail=(raise_at, error))
    with pytest.raises(RuntimeError) as caught:
        four_step_pipeline(reporter.events).run(INITIAL, progress=reporter)
    return error, caught.value, reporter.events


def test_run_advance_error_is_not_wrapped() -> None:
    """An advance that raises propagates the same object, with one finish."""
    # Arrange / Act
    error, raised, events = reporter_error_run(1)
    # Assert
    assert raised is error
    assert events == events_of(4, ("src",))


def test_run_finish_error_is_not_wrapped() -> None:
    """A finish that raises propagates the same object; finish is recorded once."""
    # Arrange / Act
    error, raised, events = reporter_error_run("finish")
    # Assert
    assert raised is error
    assert events == events_of(4, FOUR)


def test_run_start_error_runs_nothing() -> None:
    """A start that raises propagates unchanged; no step runs and finish is not called."""
    # Arrange / Act
    error, raised, events = reporter_error_run("start")
    # Assert
    assert raised is error
    assert events == [("start", 4, "four")]


class StopRun(BaseException):
    """Test exception that does not derive from Exception."""


def test_run_does_not_wrap_base_exception() -> None:
    """A BaseException raised by a step propagates unwrapped, with one finish."""
    # Arrange
    error = StopRun()
    reporter = RecordingReporter()
    pipeline = four_step_pipeline(reporter.events, t1_error=error)
    # Act
    with pytest.raises(StopRun) as caught:
        pipeline.run(INITIAL, progress=reporter)
    # Assert
    assert caught.value is error
    assert reporter.events == T1_FAILURE_EVENTS


def test_run_forwards_token_identity() -> None:
    """Each step receives the token passed to run, by identity."""
    # Arrange
    token = CancellationToken()
    received: list[CancellationToken | None] = []
    # Act
    four_step_pipeline(tokens=received).run(INITIAL, cancellation=token)
    # Assert
    assert len(received) == 4
    assert all(item is token for item in received)


def test_run_passes_none_without_token() -> None:
    """Each step receives None when run is given no token."""
    # Arrange
    received: list[CancellationToken | None] = []
    # Act
    four_step_pipeline(tokens=received).run(INITIAL)
    # Assert
    assert received == [None, None, None, None]


def test_run_twice_returns_equal_results() -> None:
    """A pipeline holds no state between runs: two runs return equal contexts."""
    # Arrange
    pipeline = four_step_pipeline()
    # Act
    first = pipeline.run(INITIAL)
    second = pipeline.run(INITIAL)
    # Assert
    assert first == second == (*INITIAL, *FOUR)
