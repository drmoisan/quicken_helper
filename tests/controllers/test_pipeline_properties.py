"""Property-based tests for ``quicken_helper.controllers.pipeline``.

Each ``@given`` test runs with ``derandomize=True`` (the same examples on every
run), ``database=None`` (no example database), and ``deadline=None`` (no
wall-clock timing). The tests use no pytest fixture and no patch; every example
builds its own registry, call log, and reporter. Each docstring states the
property that the test asserts over the generated inputs.
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Sequence
from typing import Literal

import pytest
from hypothesis import given, settings, strategies as st

from quicken_helper.controllers.pipeline import (
    DuplicateStepError,
    MissingRequiredStepError,
    Pipeline,
    PipelineConfigurationError,
    PipelineStep,
    StepOrderError,
    StepRole,
    UnknownStepError,
    build_pipeline,
    step_registry,
)
from quicken_helper.utilities.progress import CancellationToken

type Event = tuple[object, ...]
type HookPoint = Literal["start", "finish"] | int
type Violation = tuple[type[PipelineConfigurationError], str | None]

# Pure integer transforms of the test registry, keyed by step name.
TRANSFORMS: dict[str, Callable[[int], int]] = {
    "add_one": lambda value: value + 1,
    "double": lambda value: value * 2,
    "negate": lambda value: -value,
    "minus_three": lambda value: value - 3,
    "triple": lambda value: value * 3,
    "halve": lambda value: value // 2,
}
# The source and the sink are pure as well, so the fold covers every step.
FUNCTIONS: dict[str, Callable[[int], int]] = {
    "source": lambda value: value + 10,
    **TRANSFORMS,
    "sink": lambda value: value,
}
ROLES: tuple[StepRole, ...] = ("source", "transform", "sink")
FIVE_NAMES = ("a", "b", "c", "d", "e")
UNREGISTERED = ("x", "y")


class RecordingReporter:
    """Reporter appending ``("start", total, label)``, ``("advance", count)``, ``("finish",)`` to ``events``.

    Test steps append ``("step", name)`` to the same list, so the call log is
    the ``step`` events in order. Optional hooks: after recording, ``cancel=
    (point, token)`` cancels the token and ``fail=(point, error)`` raises; a
    point is ``"start"``, ``"finish"``, or the 1-based ``advance`` number.
    """

    def __init__(
        self,
        *,
        cancel: tuple[HookPoint, CancellationToken] | None = None,
        fail: tuple[HookPoint, BaseException] | None = None,
    ) -> None:
        """Store the optional hooks and start with no events."""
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


def recording_step(name: str, role: StepRole, log: list[Event]) -> PipelineStep[int]:
    """Return a step that records ``("step", name)`` in ``log`` and applies ``FUNCTIONS[name]``.

    Names outside ``FUNCTIONS`` apply the identity function.
    """
    function = FUNCTIONS.get(name, lambda value: value)

    def run(context: int, cancellation: CancellationToken | None) -> int:
        """Record the call and return the step function's result."""
        log.append(("step", name))
        return function(context)

    return PipelineStep(name, run, role)


def composition_registry(log: list[Event]) -> dict[str, PipelineStep[int]]:
    """Return the source, the six transforms, and the sink, each recording into ``log``."""
    roles: dict[str, StepRole] = {"source": "source", "sink": "sink"}
    # Every registered name gets one recording step with its role.
    return {
        name: recording_step(name, roles.get(name, "transform"), log)
        for name in FUNCTIONS
    }


def first_repeated(names: Sequence[str]) -> str | None:
    """Return the first name that repeats an earlier name, scanning in order, or None."""
    seen: set[str] = set()
    # The first name already seen is the repeated name the rule table names.
    for name in names:
        if name in seen:
            return name
        seen.add(name)
    return None


def rule_oracle(pairs: Sequence[tuple[str, StepRole]]) -> Violation | None:
    """Return the first violated rule (2 to 4) as (error type, step_name), or None.

    Written from the rule table: rule 2 names the first repeated name; rule 3
    requires a source and a sink (``step_name`` None); rule 4 names the first
    step that is a source not at index 0 or a sink not at the last index.
    """
    # Rule 2 looks at the names alone, in list order.
    repeated = first_repeated([name for name, _ in pairs])
    if repeated is not None:
        return DuplicateStepError, repeated
    # Rule 3 needs only the set of roles present.
    roles = {role for _, role in pairs}
    if "source" not in roles or "sink" not in roles:
        return MissingRequiredStepError, None
    last = len(pairs) - 1
    # Rule 4 reports the earliest misplaced source or sink in list order.
    for index, (name, role) in enumerate(pairs):
        if (role == "source" and index != 0) or (role == "sink" and index != last):
            return StepOrderError, name
    return None


def outcome(make: Callable[[], Pipeline[int]]) -> Violation | tuple[str, ...]:
    """Return the step names of the built pipeline, or (error type, step_name) when it raises."""
    try:
        return make().step_names
    except PipelineConfigurationError as error:
        return type(error), error.step_name


@settings(derandomize=True, database=None, deadline=None)
@given(
    selected=st.lists(st.sampled_from(sorted(TRANSFORMS)), unique=True),
    initial=st.integers(min_value=-1000, max_value=1000),
)
def test_property_composition_runs_each_step_once_in_order(
    selected: list[str], initial: int
) -> None:
    """Property: for any distinct registered transforms between the source and the sink,
    run returns the left fold of the step functions, the call log equals step_names, and
    the events are start, one advance(1) per step, and one finish."""
    # Arrange
    reporter = RecordingReporter()
    names = ("source", *selected, "sink")
    registry = composition_registry(reporter.events)
    pipeline = build_pipeline("composition", names, registry)
    expected = functools.reduce(lambda acc, name: FUNCTIONS[name](acc), names, initial)
    # Act
    result = pipeline.run(initial, progress=reporter)
    # Assert
    # The call log is the step events in the order the steps ran.
    call_log = tuple(event[1] for event in reporter.events if event[0] == "step")
    assert result == expected
    assert call_log == pipeline.step_names == names
    # Each step records itself, then the pipeline reports one unit.
    body = [event for name in names for event in (("step", name), ("advance", 1))]
    assert reporter.events == [("start", len(names), "composition"), *body, ("finish",)]


@settings(derandomize=True, database=None, deadline=None)
@given(
    pairs=st.lists(
        st.tuples(st.sampled_from(FIVE_NAMES), st.sampled_from(ROLES)), max_size=7
    )
)
def test_property_construction_matches_rule_oracle(
    pairs: list[tuple[str, StepRole]],
) -> None:
    """Property: for any list of (name, role) pairs, Pipeline succeeds exactly when the
    rule-table oracle reports no violation, otherwise raises the oracle's first violated
    rule type with the oracle's step_name, and no step function is called."""
    # Arrange
    calls: list[Event] = []
    # One recording step per drawn pair, in the drawn order.
    steps = [recording_step(name, role, calls) for name, role in pairs]
    expected = rule_oracle(pairs)
    # Act
    result = outcome(lambda: Pipeline("validation", steps))
    # Assert
    assert result == (expected if expected is not None else tuple(n for n, _ in pairs))
    assert calls == []


@settings(derandomize=True, database=None, deadline=None)
@given(
    roles=st.lists(st.sampled_from(ROLES), min_size=5, max_size=5),
    names=st.lists(st.sampled_from(FIVE_NAMES + UNREGISTERED), max_size=7),
)
def test_property_build_pipeline_reports_first_unknown_name(
    roles: list[StepRole], names: list[str]
) -> None:
    """Property: build_pipeline over names drawn from the registered names plus two
    unregistered names raises UnknownStepError naming the first unregistered name when
    one is present, and otherwise behaves as Pipeline over the resolved steps."""
    # Arrange
    calls: list[Event] = []
    # Register the five names with the drawn roles; x and y stay unregistered.
    registry = step_registry(
        recording_step(name, role, calls)
        for name, role in zip(FIVE_NAMES, roles, strict=True)
    )
    # Unregistered names in input order; the first one is the expected offender.
    unknown = [name for name in names if name not in registry]
    # Act
    result = outcome(lambda: build_pipeline("selection", names, registry))
    # Assert
    # An unregistered name decides the outcome before any other rule.
    if unknown:
        assert result == (UnknownStepError, unknown[0])
    else:
        # Resolve every name, all registered here, to its step in input order.
        resolved = [registry[name] for name in names]
        assert result == outcome(lambda: Pipeline("selection", resolved))
    assert calls == []


@settings(derandomize=True, database=None, deadline=None)
@given(names=st.lists(st.sampled_from(FIVE_NAMES), unique=True))
def test_property_step_registry_maps_unique_names_in_order(names: list[str]) -> None:
    """Property: for any list of steps with unique names, step_registry's keys equal
    the names in input order and each value is the given step by identity."""
    # Arrange
    steps = [recording_step(name, "transform", []) for name in names]
    # Act
    registry = step_registry(steps)
    # Assert
    assert list(registry) == names
    assert all(registry[step.name] is step for step in steps)


@settings(derandomize=True, database=None, deadline=None)
@given(names=st.lists(st.sampled_from(FIVE_NAMES), min_size=6, max_size=9))
def test_property_step_registry_rejects_repeated_names(names: list[str]) -> None:
    """Property: for any list of steps with a repeated name (six or more names drawn
    from five), step_registry raises DuplicateStepError naming the first repeated name.
    """
    # Arrange
    steps = [recording_step(name, "transform", []) for name in names]
    # Act
    with pytest.raises(DuplicateStepError) as caught:
        step_registry(steps)
    # Assert
    assert caught.value.step_name == first_repeated(names)
    assert caught.value.step_name is not None
