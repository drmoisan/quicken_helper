"""The model client protocol of the categorizer and its result types (D16).

``CategorizerLlm`` is the only way the categorizer reaches a model. The
production implementation is ``AnthropicCategorizerLlm`` in
``quicken_helper.categorization.anthropic_adapter``; tests use a scripted fake.
A client returns an ``LlmResponse`` for an answered request and an
``LlmFailure`` for a request that failed after the SDK's own retries; it does
not raise for a transport or provider error.

The module performs no I/O and imports no SDK type.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from quicken_helper.categorization.costing import TokenUsage
    from quicken_helper.categorization.request_builder import ClassificationRequest

__all__ = [
    "STOP_MAX_TOKENS",
    "STOP_REFUSAL",
    "CategorizerLlm",
    "LlmFailure",
    "LlmFailureStatus",
    "LlmResponse",
]

STOP_MAX_TOKENS = "max_tokens"
STOP_REFUSAL = "refusal"


class LlmFailureStatus(StrEnum):
    """The stopping statuses of a failed request (D4)."""

    API_KEY_REJECTED = "api_key_rejected"
    SPEND_LIMIT_REACHED = "spend_limit_reached"
    SERVICE_UNAVAILABLE = "service_unavailable"
    REQUEST_REJECTED = "request_rejected"


@dataclass(frozen=True)
class LlmResponse:
    """An answered model request.

    Attributes:
        text: The text of the response (the JSON document of the results).
        stop_reason: The stop reason reported by the provider, or ``None``.
        usage: The token counts of the request.
        request_id: The provider request ID, or ``None`` when not reported.
    """

    text: str
    stop_reason: str | None
    usage: TokenUsage
    request_id: str | None = None


@dataclass(frozen=True)
class LlmFailure:
    """A model request that failed after the SDK's retries.

    Attributes:
        status: The run status the failure maps to (D4).
        request_id: The provider request ID, or ``None`` when not reported.
    """

    status: LlmFailureStatus
    request_id: str | None = None


class CategorizerLlm(Protocol):
    """A client that sends one classification request to a model."""

    def send(self, request: ClassificationRequest) -> LlmResponse | LlmFailure:
        """Send ``request`` and return the response or the mapped failure.

        Args:
            request: A request built by ``ClassificationRequestBuilder``.

        Returns:
            LlmResponse | LlmFailure: The answer, or the failure status.
        """
        ...
