"""Tests of the ``transfers_skipped`` key of the ``session.save`` finished result.

The schema is read from ``contracts/sidecar-protocol/v1/`` into the registry of
``sidecar_harness`` and validated with ``jsonschema``. Handler tests use the
in-memory ``SaveRecorder`` services and run tasks inline.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Protocol, cast

import pytest
from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry
from sidecar_harness import (
    CONTRACT_ROOT,
    RecordingWriter,
    SaveRecorder,
    bank_rows,
    finished_of,
    load_schema_registry,
    make_handler_context,
    read_json,
)

from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.sidecar import PROTOCOL_VERSION
from quicken_helper.sidecar.context import HandlerContext
from quicken_helper.sidecar.framing import JsonObject
from quicken_helper.sidecar.handlers_session import handle_save

FINISHED_RESULT_URI = (
    "https://quicken-helper.invalid/contracts/sidecar-protocol/v1/"
    "methods/session.save.schema.json#/$defs/finished_result"
)


class SchemaValidator(Protocol):
    """Typed view of the ``jsonschema`` validator method used here."""

    def iter_errors(self, instance: object) -> Iterator[ValidationError]:
        """Yield every validation error of ``instance``."""
        ...


@pytest.fixture(scope="module")
def registry() -> Registry[Any]:
    """Return the registry of every v1 schema, read once per module."""
    return load_schema_registry()


def finished_result_errors(registry: Registry[Any], instance: object) -> list[str]:
    """Return the error messages of ``instance`` against ``finished_result``.

    Args:
        registry: The v1 schema registry.
        instance: The candidate finished result.

    Returns:
        list[str]: One message per validation error; empty when valid.
    """
    validator = cast(
        "SchemaValidator",
        Draft202012Validator({"$ref": FINISHED_RESULT_URI}, registry=registry),
    )
    # Collect each error with the path of the failing value for a clear report.
    return [
        f"{list(error.absolute_path)}: {error.message}"
        for error in validator.iter_errors(instance)
    ]


def run(
    context: HandlerContext, sink: RecordingWriter, params: JsonObject
) -> JsonObject:
    """Run ``session.save`` inline and return its only ``task.finished`` params.

    Args:
        context: The handler context holding the services and sessions.
        sink: The writer that records the notifications.
        params: The ``session.save`` parameters.

    Returns:
        JsonObject: The params of the single ``task.finished`` notification.
    """
    deferred = handle_save(context, params)
    deferred.start()
    finished = finished_of(sink)
    assert len(finished) == 1, finished
    return finished[0]


def with_match_session(context: HandlerContext) -> MatchSession:
    """Give ``context`` a match session over the harness bank rows.

    Args:
        context: The handler context to update.

    Returns:
        MatchSession: The session stored on the context.
    """
    session = MatchSession(bank_rows(), [])
    context.state.match_session = session
    return session


def test_save_schema_declares_transfers_skipped() -> None:
    """``finished_result`` declares ``transfers_skipped`` as integer or null, minimum 0."""
    # Arrange
    schema = read_json(CONTRACT_ROOT / "methods" / "session.save.schema.json")

    # Act
    declared = schema["$defs"]["finished_result"]["properties"]["transfers_skipped"]

    # Assert
    assert declared == {"type": ["integer", "null"], "minimum": 0}


@pytest.mark.parametrize(
    ("value", "valid"),
    [(0, True), (3, True), (None, True), (-1, False), ("1", False), (1.5, False)],
)
def test_save_finished_result_accepts_and_rejects(
    registry: Registry[Any], value: object, valid: bool
) -> None:
    """Non-negative integers and null are valid; negatives, text, and fractions are not."""
    # Arrange
    instance = {
        "target": "merged_qif",
        "output_path": "m.qif",
        "transactions_written": 1,
        "transfers_skipped": value,
    }

    # Act
    errors = finished_result_errors(registry, instance)

    # Assert
    assert (errors == []) is valid, errors


def test_save_merged_reports_nonzero_transfer_count() -> None:
    """``merged_qif`` reports the count returned by the split application."""
    # Arrange
    rows = bank_rows()
    recorder = SaveRecorder(matched=rows[:1], skipped=2)
    context, sink = make_handler_context(recorder.services(exists=True))
    match = with_match_session(context)
    params: JsonObject = {
        "target": "merged_qif",
        "output_path": "m.qif",
        "only_matched": False,
        "overwrite": True,
    }

    # Act
    finished = run(context, sink, params)

    # Assert
    assert finished["result"]["transfers_skipped"] == 2
    assert finished["result"]["transactions_written"] == len(match.bank_txns)


def test_save_schema_requires_transfers_skipped(registry: Registry[Any]) -> None:
    """A finished result without ``transfers_skipped`` is invalid."""
    # Arrange
    instance = {
        "target": "merged_qif",
        "output_path": "m.qif",
        "transactions_written": 1,
    }

    # Act
    errors = finished_result_errors(registry, instance)

    # Assert
    assert errors != []
    assert any("transfers_skipped" in message for message in errors), errors


def test_protocol_version_stays_1_0() -> None:
    """The additive result key leaves the protocol version at ``1.0`` (decision D4)."""
    # Act
    version = PROTOCOL_VERSION

    # Assert
    assert version == "1.0"
