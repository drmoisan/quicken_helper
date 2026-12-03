"""Typed pipelines of named steps with construction-time validation.

A ``Pipeline`` runs an ordered sequence of ``PipelineStep`` objects over one
context value. Each step receives the context returned by the previous step and
the caller's cancellation token, and returns the next context. The first step
has the role ``source`` (it produces the data), the last step has the role
``sink`` (it consumes the data), and every step between them has the role
``transform``.

Contents:
    - ``StepRole`` and ``StepFunction``: the role names and the step callable type.
    - ``PipelineStep``: a named step with its role.
    - ``PipelineConfigurationError`` and its subclasses ``UnknownStepError``,
      ``DuplicateStepError``, ``MissingRequiredStepError``, and
      ``StepOrderError``: raised when a pipeline is constructed from an invalid
      step list.
    - ``PipelineStepError``: raised at run time when a step fails.
    - ``step_registry``: a name-to-step mapping for selection by name.
    - ``Pipeline``: the validated, runnable pipeline.
    - ``build_pipeline``: builds a pipeline from step names and a registry.

Purity and I/O:
    Steps other than the source and the sink perform no I/O. In the conversion
    pipeline built on this module (``quicken_helper.controllers.conversion_pipeline``),
    I/O occurs only in the injected loader called by the ``load`` source step
    and the injected writer called by the ``write`` sink step.

Callers:
    The pipeline has no production caller until the Python sidecar of the
    replacement GUI exists; it is used by tests only. ``ConvertTab.run_conversion``
    keeps a duplicate of the conversion sequence until the Tk interface is
    retired, and a differential test keeps both copies output-identical.

Progress and cancellation follow the contract of
``quicken_helper.utilities.progress``. The module depends only on the standard
library and that module. Loading the module builds no pipeline, token,
executor, or thread.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    OperationCancelledError,
    ProgressReporter,
    check_cancelled,
)

type StepRole = Literal["source", "transform", "sink"]
type StepFunction[C] = Callable[[C, CancellationToken | None], C]

# The role names a PipelineStep accepts; StepRole is not enforced at run time.
_STEP_ROLES: frozenset[str] = frozenset({"source", "transform", "sink"})


@dataclass(frozen=True)
class PipelineStep[C]:
    """One named step of a pipeline.

    Purpose:
        Pair a step function with the name used for selection, error reports,
        and progress, and with the role that fixes its allowed position.

    Usage:
        ``PipelineStep("load", load_fn, role="source")``. The step function is
        called as ``run(context, cancellation)`` and returns the next context.

    Invariants:
        ``name`` is non-empty and ``role`` is one of ``source``, ``transform``,
        or ``sink``. The dataclass is frozen, so a step never changes after
        construction.

    Attributes:
        name: Non-empty step name; unique within a pipeline.
        run: The step function.
        role: ``"source"`` for the first step, ``"sink"`` for the last step,
            ``"transform"`` (the default) for every other step.
    """

    name: str
    run: StepFunction[C]
    role: StepRole = "transform"

    def __post_init__(self) -> None:
        """Reject an empty step name and an unknown role.

        The name is checked first, so a step with both defects reports the
        name error.

        Returns:
            None.

        Raises:
            ValueError: When ``name`` is empty, or when ``role`` is not
                ``source``, ``transform``, or ``sink``; the role message names
                the allowed roles and the ``repr`` of the rejected value.
        """
        if not self.name:
            raise ValueError("pipeline step name must not be empty")
        # A str copy of the role is compared, because the Literal type does not
        # stop a caller (for example through cast) from passing another value.
        role: str = self.role
        if role not in _STEP_ROLES:
            # Quote each allowed role in sorted order so the message is stable.
            allowed = ", ".join(repr(name) for name in sorted(_STEP_ROLES))
            raise ValueError(
                f"pipeline step role must be one of {allowed}; got {role!r}"
            )


class PipelineConfigurationError(ValueError):
    """Base class of the errors raised when a pipeline is constructed.

    The error derives from ``ValueError`` because an invalid step list is an
    invalid argument. Construction raises at most one configuration error: the
    error of the first rule that fails.

    Attributes:
        step_name: The offending step name, or ``None`` when no single step is
            at fault (a missing required role).
    """

    def __init__(self, message: str, *, step_name: str | None) -> None:
        """Store the message and the offending step name.

        Args:
            message: Human-readable description; it contains the ``repr`` of
                the offending name or role.
            step_name: The offending step name, or ``None``.

        Returns:
            None.
        """
        super().__init__(message)
        self.step_name = step_name


class UnknownStepError(PipelineConfigurationError):
    """Raised by ``build_pipeline`` when a step name is not in the registry."""


class DuplicateStepError(PipelineConfigurationError):
    """Raised when a step name occurs more than once in a step list."""


class MissingRequiredStepError(PipelineConfigurationError):
    """Raised when a step list has no ``source`` step or no ``sink`` step."""


class StepOrderError(PipelineConfigurationError):
    """Raised when a ``source`` step is not first or a ``sink`` step is not last."""


class PipelineStepError(Exception):
    """Raised by ``Pipeline.run`` when a step raises an ordinary exception.

    The original exception is chained as ``__cause__`` with its identity
    preserved. Cancellation (``OperationCancelledError``) is never wrapped.

    Attributes:
        step_name: Name of the step that failed.
    """

    def __init__(self, message: str, *, step_name: str) -> None:
        """Store the message and the failing step name.

        Args:
            message: Human-readable description; it contains the ``repr`` of
                the step name.
            step_name: Name of the step that failed.

        Returns:
            None.
        """
        super().__init__(message)
        self.step_name = step_name


def _first_repeated_name(names: Iterable[str]) -> str | None:
    """Return the first name that occurs a second time, scanning in order.

    Args:
        names: Step names in list order.

    Returns:
        str | None: The name at the earliest position that repeats an earlier
        name, or ``None`` when every name is unique.
    """
    seen: set[str] = set()
    # Walk the names in order; the first one already seen is the offender.
    for name in names:
        if name in seen:
            return name
        seen.add(name)
    return None


def step_registry[C](steps: Iterable[PipelineStep[C]]) -> dict[str, PipelineStep[C]]:
    """Return a mapping of each step's name to the step, in input order.

    Args:
        steps: The steps to register.

    Returns:
        dict[str, PipelineStep[C]]: Name-to-step mapping; iteration order is the
        input order.

    Raises:
        DuplicateStepError: When a name occurs more than once; ``step_name`` is
            the first repeated name.
    """
    step_list = list(steps)
    # Scan the step names in input order for the first repeated name.
    repeated = _first_repeated_name(step.name for step in step_list)
    if repeated is not None:
        raise DuplicateStepError(
            f"step name {repeated!r} is registered more than once",
            step_name=repeated,
        )
    # Each name is now known to be unique, so the mapping loses no step.
    return {step.name: step for step in step_list}


def _check_unique_names[C](
    pipeline_name: str, steps: Sequence[PipelineStep[C]]
) -> None:
    """Apply rule 2: no step name repeats.

    Args:
        pipeline_name: Pipeline name, used in the message.
        steps: The candidate steps in order.

    Returns:
        None.

    Raises:
        DuplicateStepError: Naming the first repeated name.
    """
    # Scan the step names in list order for the first repeated name.
    repeated = _first_repeated_name(step.name for step in steps)
    if repeated is not None:
        raise DuplicateStepError(
            f"pipeline {pipeline_name!r} contains step {repeated!r} more than once",
            step_name=repeated,
        )


def _check_required_roles[C](
    pipeline_name: str, steps: Sequence[PipelineStep[C]]
) -> None:
    """Apply rule 3: at least one ``source`` step and at least one ``sink`` step.

    Args:
        pipeline_name: Pipeline name, used in the message.
        steps: The candidate steps in order; an empty list fails this rule.

    Returns:
        None.

    Raises:
        MissingRequiredStepError: Naming the missing role, ``"source"`` when
            both roles are missing; ``step_name`` is ``None``.
    """
    # Collect the roles present in the list; order is irrelevant for presence.
    roles = {step.role for step in steps}
    # The source role is checked first, so it is named when both are missing.
    for required in ("source", "sink"):
        if required not in roles:
            raise MissingRequiredStepError(
                f"pipeline {pipeline_name!r} has no {required!r} step",
                step_name=None,
            )


def _check_role_positions[C](
    pipeline_name: str, steps: Sequence[PipelineStep[C]]
) -> None:
    """Apply rule 4: exactly one ``source`` at index 0 and one ``sink`` last.

    A second source can never be at index 0 and a second sink can never be at
    the last index, so checking positions also enforces "exactly one".

    Args:
        pipeline_name: Pipeline name, used in the message.
        steps: The candidate steps in order; rule 3 has already passed.

    Returns:
        None.

    Raises:
        StepOrderError: Naming the first step in list order that is a source
            at an index other than 0 or a sink at an index other than the last.
    """
    last_index = len(steps) - 1
    # Scan in list order so the earliest misplaced source or sink is reported.
    for index, step in enumerate(steps):
        misplaced_source = step.role == "source" and index != 0
        misplaced_sink = step.role == "sink" and index != last_index
        if misplaced_source or misplaced_sink:
            expected = "first" if step.role == "source" else "last"
            raise StepOrderError(
                f"pipeline {pipeline_name!r}: {step.role} step {step.name!r} "
                f"is at index {index}; the only {step.role} step must be {expected}",
                step_name=step.name,
            )


class Pipeline[C]:
    """A validated, ordered sequence of named steps over one context type.

    Purpose:
        Run a fixed selection of steps (source, transforms, sink) over a
        context with step-level progress, cooperative cancellation, and errors
        that name the failing step.

    Responsibilities:
        Validates the step list at construction (rules 2 to 4 of the rule
        table: unique names, a source and a sink present, source first and sink
        last) and runs the steps in order. It performs no I/O itself; I/O
        happens only inside the source and sink step functions.

    Usage:
        Construct directly from steps, or from names through ``build_pipeline``;
        then call ``run(context, progress=..., cancellation=...)``. A pipeline
        holds no state between runs and may be run any number of times.

    Invariants:
        The steps are copied into a tuple at construction, so later mutation of
        the caller's sequence does not affect the pipeline. The name is
        non-empty because it is the progress label.

    Attributes:
        _name: The pipeline name and progress label.
        _steps: The validated steps in run order.
    """

    def __init__(self, name: str, steps: Sequence[PipelineStep[C]]) -> None:
        """Validate and store the pipeline name and steps.

        Args:
            name: Non-empty pipeline name, used as the progress label.
            steps: The steps in run order; copied into a tuple.

        Returns:
            None.

        Raises:
            ValueError: When ``name`` is empty.
            DuplicateStepError: When a step name repeats (rule 2).
            MissingRequiredStepError: When no source or no sink step exists
                (rule 3).
            StepOrderError: When a source is not first or a sink is not last
                (rule 4).
        """
        if not name:
            raise ValueError("pipeline name must not be empty")
        step_tuple = tuple(steps)
        # The rules run in table order; the first failing rule raises.
        _check_unique_names(name, step_tuple)
        _check_required_roles(name, step_tuple)
        _check_role_positions(name, step_tuple)
        self._name = name
        self._steps = step_tuple

    @property
    def name(self) -> str:
        """Return the pipeline name, which is also the progress label.

        Returns:
            str: The non-empty pipeline name.
        """
        return self._name

    @property
    def step_names(self) -> tuple[str, ...]:
        """Return the step names in run order.

        Returns:
            tuple[str, ...]: One name per step.
        """
        # Project each step to its name, keeping the run order.
        return tuple(step.name for step in self._steps)

    def run(
        self,
        context: C,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> C:
        """Run every step in order and return the context of the last step.

        Sequence: ``progress.start(<step count>, label=<pipeline name>)``; then,
        for each step, ``check_cancelled(cancellation)``, ``context =
        step.run(context, cancellation)``, and ``progress.advance(1)``. No
        cancellation check follows the last step, so a cancellation never
        follows a completed sink.

        Progress: ``finish`` is called exactly once on every exit path after
        ``start`` returns (success, a step error, a reporter error from
        ``advance``, and cancellation). When ``start`` raises, no step runs,
        ``finish`` is not called, and the exception propagates unchanged. The
        reporter is not passed to steps.

        Cancellation: the token is checked before each step, including the
        first, and is passed to each step as its second argument. A completed
        step is not undone.

        Errors: ``OperationCancelledError`` from the check or from a step
        propagates unwrapped. Any other ``Exception`` raised by a step is
        re-raised as ``PipelineStepError`` naming the step, with the original
        exception as ``__cause__``. Exceptions raised by the reporter, and
        exceptions not derived from ``Exception``, are not wrapped.

        Args:
            context: The initial context passed to the first step.
            progress: Reporter receiving one unit per step.
            cancellation: Token checked before each step and passed to each
                step; ``None`` disables cancellation.

        Returns:
            C: The context returned by the last step.

        Raises:
            OperationCancelledError: When the token is cancelled at a check or
                a step raises it.
            PipelineStepError: When a step raises another ``Exception``.
        """
        progress.start(len(self._steps), label=self._name)
        try:
            # Thread the context through the steps in order, checking the token
            # before each step and reporting one unit after each.
            for step in self._steps:
                check_cancelled(cancellation)
                context = self._run_step(step, context, cancellation)
                progress.advance(1)
        finally:
            progress.finish()
        return context

    def _run_step(
        self,
        step: PipelineStep[C],
        context: C,
        cancellation: CancellationToken | None,
    ) -> C:
        """Call one step and wrap its ordinary failures in ``PipelineStepError``.

        Only the step call is inside the ``try``, so cancellation checks and
        reporter calls are never wrapped.

        Args:
            step: The step to run.
            context: The context passed to the step.
            cancellation: The token passed to the step.

        Returns:
            C: The context returned by the step.

        Raises:
            OperationCancelledError: Re-raised unwrapped when the step raises it.
            PipelineStepError: When the step raises any other ``Exception``.
        """
        try:
            return step.run(context, cancellation)
        # Cancellation is a caller request, not a step failure, so it must be
        # matched before the handler that wraps every other step exception.
        except OperationCancelledError:
            raise
        except Exception as error:
            raise PipelineStepError(
                f"step {step.name!r} of pipeline {self._name!r} failed: {error}",
                step_name=step.name,
            ) from error


def build_pipeline[C](
    name: str, step_names: Sequence[str], registry: Mapping[str, PipelineStep[C]]
) -> Pipeline[C]:
    """Build a pipeline from step names resolved through a registry.

    Applies rule 1 (every name is a registry key, checked in input order), then
    resolves the names in ``step_names`` order and constructs
    ``Pipeline(name, resolved_steps)``, which applies rules 2 to 4 over each
    step's own name and role.

    Args:
        name: Non-empty pipeline name, used as the progress label.
        step_names: Step names in run order.
        registry: Name-to-step mapping, for example from ``step_registry``.

    Returns:
        Pipeline[C]: The validated pipeline.

    Raises:
        UnknownStepError: Naming the first name not in ``registry``.
        ValueError: Or a ``PipelineConfigurationError`` subclass, raised by
            ``Pipeline`` for the remaining rules.
    """
    # Rule 1 runs before any other rule, in input order.
    for step_name in step_names:
        if step_name not in registry:
            raise UnknownStepError(
                f"pipeline {name!r} names unknown step {step_name!r}",
                step_name=step_name,
            )
    # Resolve in the caller's order, which is the run order.
    resolved = [registry[step_name] for step_name in step_names]
    return Pipeline(name, resolved)
