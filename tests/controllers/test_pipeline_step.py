"""Construction tests for ``quicken_helper.controllers.pipeline.PipelineStep``.

The step function is a pure identity over an integer context; no pipeline is
run.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest

from quicken_helper.controllers.pipeline import PipelineStep

if TYPE_CHECKING:
    from quicken_helper.controllers.pipeline import StepRole
    from quicken_helper.utilities.progress import CancellationToken

ALLOWED_ROLES = ("sink", "source", "transform")


def identity(context: int, cancellation: CancellationToken | None) -> int:
    """Return ``context`` unchanged.

    Args:
        context: The pipeline context.
        cancellation: Unused cancellation token.

    Returns:
        int: The same context.
    """
    return context


@pytest.mark.parametrize("role", ["source", "transform", "sink"])
def test_pipeline_step_accepts_each_role(role: StepRole) -> None:
    """Each of the three roles constructs a step that keeps the role."""
    # Act
    step = PipelineStep("load", identity, role=role)

    # Assert
    assert step.role == role


@pytest.mark.parametrize("value", ["loader", "Source", ""])
def test_pipeline_step_rejects_unknown_role(value: str) -> None:
    """An unknown role raises ``ValueError`` naming the value and the allowed roles."""
    # Arrange
    role = cast("StepRole", value)

    # Act
    with pytest.raises(ValueError, match="role") as raised:
        PipelineStep("load", identity, role=role)

    # Assert
    message = str(raised.value)
    assert repr(value) in message, message
    # Check that the message names every allowed role in quoted form.
    for allowed in ALLOWED_ROLES:
        assert repr(allowed) in message, message


def test_pipeline_step_checks_name_before_role() -> None:
    """An empty name with an unknown role reports the name error."""
    # Arrange
    role = cast("StepRole", "loader")

    # Act
    with pytest.raises(ValueError) as raised:
        PipelineStep("", identity, role=role)

    # Assert
    assert str(raised.value) == "pipeline step name must not be empty"
