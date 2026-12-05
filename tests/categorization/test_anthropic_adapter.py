"""Wire-level tests for ``quicken_helper.categorization.anthropic_adapter``.

``httpx2.MockTransport`` is available, so every test drives the real SDK
client over an in-memory transport with ``max_retries=0``: no network
connection is opened, no backoff wait occurs, and the HTTP body the SDK would
send is captured in memory.
"""

from __future__ import annotations

import dataclasses
import json
import logging
from collections.abc import Callable
from typing import cast

import httpx2
import pytest
from boundary_paths import ALLOWLIST, leaf_paths, payload_of
from fakes import definition, eligible, group, profile

from quicken_helper.categorization import anthropic_adapter
from quicken_helper.categorization.anthropic_adapter import AnthropicCategorizerLlm
from quicken_helper.categorization.boundary import (
    TOP_LEVEL_KEYS,
    DataBoundaryViolation,
)
from quicken_helper.categorization.costing import TokenUsage
from quicken_helper.categorization.llm_client import (
    LlmFailure,
    LlmFailureStatus,
    LlmResponse,
)
from quicken_helper.categorization.request_builder import (
    ClassificationRequest,
    ClassificationRequestBuilder,
)
from quicken_helper.categorization.settings import CategorizationSettings

API_KEY = "KEY-SENTINEL-synthetic"
DESCRIPTION = "DESCRIPTION-SENTINEL"
MERCHANT = "MERCHANT-SENTINEL"
REQUEST_ID = "req-synthetic-0400"
NO_RETRY = CategorizationSettings(max_retries=0)

JsonObject = dict[str, object]
Handler = Callable[[httpx2.Request], httpx2.Response]


def message_body(
    content: list[JsonObject] | None = None,
    stop_reason: str = "end_turn",
    usage: JsonObject | None = None,
) -> JsonObject:
    """Return a synthetic Messages API response body."""
    return {
        "id": "msg_synthetic_0001",
        "type": "message",
        "role": "assistant",
        "model": "synthetic-model",
        "content": (
            [{"type": "text", "text": '{"items": []}'}] if content is None else content
        ),
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 11, "output_tokens": 7} if usage is None else usage,
    }


def error_body(error_type: str, details: JsonObject | None = None) -> JsonObject:
    """Return a synthetic API error body."""
    error: JsonObject = {"type": error_type, "message": "synthetic error"}
    if details is not None:
        error["details"] = details
    return {"type": "error", "error": error}


class Wire:
    """An in-memory transport handler that records every request.

    Attributes:
        requests: The HTTP requests received, in order.
    """

    def __init__(self, status: int = 200, body: JsonObject | None = None) -> None:
        """Create a handler that answers with ``status`` and ``body``."""
        self.requests: list[httpx2.Request] = []
        self._status = status
        self._body = message_body() if body is None else body

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        """Record ``request`` and return the canned response."""
        self.requests.append(request)
        return httpx2.Response(
            self._status, json=self._body, headers={"request-id": REQUEST_ID}
        )

    def body(self) -> JsonObject:
        """Return the decoded JSON body of the single recorded request."""
        assert len(self.requests) == 1
        return cast("JsonObject", json.loads(self.requests[0].content))


class Raising(Wire):
    """A handler that records the request and raises a transport error."""

    def __init__(self, error: type[httpx2.TransportError]) -> None:
        """Create a handler that raises ``error`` for every request."""
        super().__init__()
        self._error = error

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        """Record ``request`` and raise the transport error."""
        self.requests.append(request)
        raise self._error("synthetic transport failure", request=request)


def adapter_over(
    handler: Handler, settings: CategorizationSettings = NO_RETRY
) -> AnthropicCategorizerLlm:
    """Return the adapter with the real SDK client over ``handler``."""
    return AnthropicCategorizerLlm(
        API_KEY, settings, transport=httpx2.MockTransport(handler)
    )


def sentinel_request(
    settings: CategorizationSettings = NO_RETRY,
) -> ClassificationRequest:
    """Return a valid request whose description and merchant are sentinels."""
    builder = ClassificationRequestBuilder(settings)
    return builder.build(
        definition(),
        profile(),
        [group(eligible(description=DESCRIPTION), merchant=MERCHANT)],
    )


def test_http_body_holds_only_the_allowlisted_key_paths() -> None:
    """The body the real SDK client sends stays within the D7 allowlist."""
    # Arrange
    wire = Wire()

    # Act
    result = adapter_over(wire).send(sentinel_request())

    # Assert
    body = wire.body()
    assert isinstance(result, LlmResponse)
    assert set(body) == TOP_LEVEL_KEYS
    assert leaf_paths(payload_of(body)) == ALLOWLIST
    assert set(cast("JsonObject", body["output_config"])) == {"effort", "format"}
    assert len(cast("list[object]", body["system"])) == 2
    assert API_KEY not in wire.requests[0].content.decode("utf-8")
    assert wire.requests[0].url.path == "/v1/messages"


def test_response_is_narrowed_with_usage_split_and_request_id() -> None:
    """Text, stop reason, usage with its cache-write split, and request ID are kept."""
    # Arrange: a thinking block precedes the text block, as adaptive thinking sends.
    content: list[JsonObject] = [
        {"type": "thinking", "thinking": "synthetic", "signature": "synthetic"},
        {"type": "text", "text": '{"items": [1]}'},
    ]
    usage: JsonObject = {
        "input_tokens": 11,
        "output_tokens": 7,
        "cache_creation_input_tokens": 5,
        "cache_read_input_tokens": 2,
        "cache_creation": {
            "ephemeral_5m_input_tokens": 3,
            "ephemeral_1h_input_tokens": 2,
        },
    }
    wire = Wire(body=message_body(content, "max_tokens", usage))

    # Act
    result = adapter_over(wire).send(sentinel_request())

    # Assert
    assert result == LlmResponse(
        text='{"items": [1]}',
        stop_reason="max_tokens",
        usage=TokenUsage(11, 7, 5, 2, 3, 2),
        request_id=REQUEST_ID,
    )


def test_response_without_cache_fields_or_text_block_is_narrowed() -> None:
    """Missing cache counts are zero, the split is ``None``, and the text is empty."""
    # Arrange
    wire = Wire(body=message_body(content=[], stop_reason="refusal"))

    # Act
    result = adapter_over(wire).send(sentinel_request())

    # Assert
    assert result == LlmResponse(
        text="",
        stop_reason="refusal",
        usage=TokenUsage(11, 7, 0, 0, None, None),
        request_id=REQUEST_ID,
    )


SPEND_LIMIT: JsonObject = {"error_code": "enforced_spend_limit_reached"}


@pytest.mark.parametrize(
    ("handler", "expected"),
    [
        pytest.param(
            Wire(401, error_body("authentication_error")),
            LlmFailureStatus.API_KEY_REJECTED,
            id="authentication-error-401",
        ),
        pytest.param(
            Wire(403, error_body("permission_error")),
            LlmFailureStatus.API_KEY_REJECTED,
            id="permission-denied-403",
        ),
        pytest.param(
            Wire(429, error_body("rate_limit_error", SPEND_LIMIT)),
            LlmFailureStatus.SPEND_LIMIT_REACHED,
            id="rate-limit-429-spend-limit",
        ),
        pytest.param(
            Wire(402, error_body("billing_error")),
            LlmFailureStatus.SPEND_LIMIT_REACHED,
            id="payment-required-402",
        ),
        pytest.param(
            Wire(429, error_body("rate_limit_error")),
            LlmFailureStatus.SERVICE_UNAVAILABLE,
            id="rate-limit-429",
        ),
        pytest.param(
            Wire(529, error_body("overloaded_error")),
            LlmFailureStatus.SERVICE_UNAVAILABLE,
            id="overloaded-529",
        ),
        pytest.param(
            Wire(500, error_body("api_error")),
            LlmFailureStatus.SERVICE_UNAVAILABLE,
            id="internal-server-error-500",
        ),
        pytest.param(
            Raising(httpx2.ReadTimeout),
            LlmFailureStatus.SERVICE_UNAVAILABLE,
            id="timeout",
        ),
        pytest.param(
            Raising(httpx2.ConnectError),
            LlmFailureStatus.SERVICE_UNAVAILABLE,
            id="connection-error",
        ),
        pytest.param(
            Wire(400, error_body("invalid_request_error")),
            LlmFailureStatus.REQUEST_REJECTED,
            id="bad-request-400",
        ),
        pytest.param(
            Wire(404, error_body("not_found_error")),
            LlmFailureStatus.REQUEST_REJECTED,
            id="other-client-error-404",
        ),
    ],
)
def test_sdk_error_maps_to_the_run_status(
    handler: Wire, expected: LlmFailureStatus
) -> None:
    """Each D4 error maps to its status after exactly one HTTP request."""
    # Arrange
    handler.requests.clear()
    adapter = adapter_over(handler)

    # Act
    result = adapter.send(sentinel_request())

    # Assert
    assert isinstance(result, LlmFailure)
    assert result.status is expected
    assert len(handler.requests) == 1
    # A status error carries the provider request ID; a transport error has none.
    expected_id = None if isinstance(handler, Raising) else REQUEST_ID
    assert result.request_id == expected_id


def test_non_default_model_id_reaches_the_call_unchanged() -> None:
    """The model of the HTTP body is ``categorization.model_id`` of the adapter."""
    # Arrange
    settings = CategorizationSettings(model="synthetic-model-9", max_retries=0)
    wire = Wire()

    # Act
    adapter_over(wire, settings).send(sentinel_request(settings))

    # Assert
    assert wire.body()["model"] == "synthetic-model-9"


def test_default_model_id_is_sent_when_no_model_is_configured() -> None:
    """Without a configured model the default model ID of the settings is sent."""
    # Arrange
    wire = Wire()

    # Act
    adapter_over(wire).send(sentinel_request())

    # Assert
    assert wire.body()["model"] == NO_RETRY.model_id


def test_guard_violation_raises_and_makes_no_call() -> None:
    """A request outside the data boundary raises and no HTTP request is made."""
    # Arrange: add a forbidden top-level key to a valid request.
    request = sentinel_request()
    tampered = dataclasses.replace(
        request, kwargs={**request.kwargs, "metadata": {"user_id": "SYNTHETIC"}}
    )
    wire = Wire()

    # Act / Assert
    with pytest.raises(DataBoundaryViolation) as raised:
        adapter_over(wire).send(tampered)
    assert raised.value.key == "metadata"
    assert wire.requests == []


def test_bad_request_logs_request_id_at_error_without_content(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A rejected request logs its request ID once and no request content."""
    # Arrange
    caplog.set_level(logging.DEBUG, logger=anthropic_adapter.__name__)
    wire = Wire(400, error_body("invalid_request_error"))

    # Act
    result = adapter_over(wire).send(sentinel_request())

    # Assert
    assert result == LlmFailure(LlmFailureStatus.REQUEST_REJECTED, REQUEST_ID)
    errors = [
        record
        for record in caplog.records
        if record.name == anthropic_adapter.__name__ and record.levelno == logging.ERROR
    ]
    assert len(errors) == 1
    assert REQUEST_ID in errors[0].getMessage()
    # No record of any logger holds the description, the merchant, or the key.
    for record in caplog.records:
        message = record.getMessage()
        for sentinel in (DESCRIPTION, MERCHANT, API_KEY):
            assert sentinel not in message


def test_non_rejection_failure_logs_nothing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A status other than ``request_rejected`` writes no adapter log record."""
    # Arrange
    caplog.set_level(logging.DEBUG, logger=anthropic_adapter.__name__)
    wire = Wire(401, error_body("authentication_error"))

    # Act
    adapter_over(wire).send(sentinel_request())

    # Assert
    names = [record.name for record in caplog.records]
    assert anthropic_adapter.__name__ not in names


def test_client_is_built_with_retries_and_timeout_from_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The SDK client receives the key, ``max_retries``, and the timeout."""
    # Arrange: record the SDK client construction instead of building a client.
    recorded: list[dict[str, object]] = []

    def record_client(**kwargs: object) -> object:
        """Record the keyword arguments of the client construction."""
        recorded.append(kwargs)
        return object()

    monkeypatch.setattr(anthropic_adapter, "Anthropic", record_client)
    settings = CategorizationSettings(max_retries=7, request_timeout_seconds=45)

    # Act
    AnthropicCategorizerLlm(API_KEY, settings)

    # Assert
    assert recorded == [
        {"api_key": API_KEY, "max_retries": 7, "timeout": 45.0, "http_client": None}
    ]
