"""The Claude SDK adapter of the categorizer (D4, D7, D16).

``AnthropicCategorizerLlm`` is the production ``CategorizerLlm``. It is the
only module that imports the ``anthropic`` SDK: it narrows SDK objects into
``LlmResponse`` and maps SDK exceptions to ``LlmFailure`` statuses, so no SDK
type leaves this module.

Every request passes through ``guarded_send``, which runs the data-boundary
guard before the SDK call; a request outside the boundary raises
``DataBoundaryViolation`` and nothing is sent.

The adapter has no retry loop of its own. The SDK performs all transport
retries (``max_retries`` of the settings); the mapping below applies to the
error that remains after them:

- ``AuthenticationError``, ``PermissionDeniedError`` -> ``api_key_rejected``;
- ``RateLimitError`` with ``enforced_spend_limit_reached``, or HTTP 402 ->
  ``spend_limit_reached``;
- any other ``RateLimitError``, a 5xx status (including ``OverloadedError``),
  a timeout, or a connection failure -> ``service_unavailable``;
- ``BadRequestError`` and any other 4xx status -> ``request_rejected``, with
  the provider request ID logged at error level.

Log records hold the provider request ID and the status only, never request
content or the API key.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from typing import TYPE_CHECKING, cast

from anthropic import (
    Anthropic,
    APIError,
    APIStatusError,
    AuthenticationError,
    DefaultHttpxClient,
    PermissionDeniedError,
    RateLimitError,
)

from quicken_helper.categorization.boundary import guarded_send
from quicken_helper.categorization.costing import TokenUsage
from quicken_helper.categorization.llm_client import (
    LlmFailure,
    LlmFailureStatus,
    LlmResponse,
)

if TYPE_CHECKING:
    import httpx2
    from anthropic.types import (
        Message,
        MessageParam,
        OutputConfigParam,
        TextBlockParam,
    )

    from quicken_helper.categorization.request_builder import ClassificationRequest
    from quicken_helper.categorization.settings import CategorizationSettings

__all__ = ["AnthropicCategorizerLlm"]

logger = logging.getLogger(__name__)

_SPEND_LIMIT_CODE = "enforced_spend_limit_reached"
_PAYMENT_REQUIRED = 402
_SERVER_ERROR_FLOOR = 500


def _failure_status(error: APIError) -> LlmFailureStatus:
    """Return the run status of an SDK error (D4).

    Args:
        error: The error the SDK raised after its own retries.

    Returns:
        LlmFailureStatus: The stopping status.
    """
    # The order matters: the specific classes are tested before their bases.
    if isinstance(error, AuthenticationError | PermissionDeniedError):
        return LlmFailureStatus.API_KEY_REJECTED
    if isinstance(error, RateLimitError):
        # A reached spend limit keeps failing; an ordinary rate limit does not.
        if error.error_code == _SPEND_LIMIT_CODE:
            return LlmFailureStatus.SPEND_LIMIT_REACHED
        return LlmFailureStatus.SERVICE_UNAVAILABLE
    if isinstance(error, APIStatusError):
        if error.status_code == _PAYMENT_REQUIRED:
            return LlmFailureStatus.SPEND_LIMIT_REACHED
        if error.status_code >= _SERVER_ERROR_FLOOR:
            return LlmFailureStatus.SERVICE_UNAVAILABLE
        # Every remaining 4xx status means the provider rejected the request.
        return LlmFailureStatus.REQUEST_REJECTED
    # Timeouts, connection failures, and responses the SDK could not decode.
    return LlmFailureStatus.SERVICE_UNAVAILABLE


def _usage_of(message: Message) -> TokenUsage:
    """Return the token counts of an SDK message.

    Args:
        message: The parsed SDK message.

    Returns:
        TokenUsage: The counts; the cache-write split is ``None`` when the
        provider reported none.
    """
    usage = message.usage
    split = usage.cache_creation
    return TokenUsage(
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        cache_creation_input_tokens=usage.cache_creation_input_tokens or 0,
        cache_read_input_tokens=usage.cache_read_input_tokens or 0,
        ephemeral_5m_input_tokens=(
            None if split is None else split.ephemeral_5m_input_tokens
        ),
        ephemeral_1h_input_tokens=(
            None if split is None else split.ephemeral_1h_input_tokens
        ),
    )


def _text_of(message: Message) -> str:
    """Return the text of the first text block of an SDK message.

    Args:
        message: The parsed SDK message.

    Returns:
        str: The text, or an empty string when the message has no text block
        (the response parser then flags every item).
    """
    # Thinking blocks may precede the answer; only a text block holds it.
    for block in message.content:
        if block.type == "text":
            return block.text
    return ""


class AnthropicCategorizerLlm:
    """Send classification requests to the Claude Messages API.

    The constructor builds one SDK client with the retry count and timeout of
    the settings; it sends nothing. ``send`` sends one request through the
    data-boundary guard and returns an ``LlmResponse`` or an ``LlmFailure``.
    The model ID of every request is ``categorization.model_id``.

    Side effects: ``send`` performs one HTTPS request (plus the SDK's
    retries) and may log one error record with the provider request ID.
    """

    def __init__(
        self,
        api_key: str,
        settings: CategorizationSettings,
        *,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        """Create the adapter and its SDK client.

        Args:
            api_key: The Claude API key; it is passed to the SDK client only.
            settings: The categorization settings (model, retries, timeout).
            transport: An HTTP transport that replaces the network, for
                in-memory tests; ``None`` uses the SDK default.
        """
        self._settings = settings
        http_client = (
            None if transport is None else DefaultHttpxClient(transport=transport)
        )
        self._client = Anthropic(
            api_key=api_key,
            max_retries=settings.max_retries,
            timeout=float(settings.request_timeout_seconds),
            http_client=http_client,
        )

    def send(self, request: ClassificationRequest) -> LlmResponse | LlmFailure:
        """Send ``request`` and return the response or the mapped failure.

        Args:
            request: A request built by ``ClassificationRequestBuilder``.

        Returns:
            LlmResponse | LlmFailure: The narrowed response, or the failure
            status of the SDK error that remained after the SDK's retries.

        Raises:
            DataBoundaryViolation: When the request leaves the data boundary;
                nothing is sent in that case.
        """
        kwargs = {**request.kwargs, "model": self._settings.model_id}
        try:
            return guarded_send(kwargs, request.system_texts, self._create)
        except APIError as error:
            status = _failure_status(error)
            request_id = error.request_id if isinstance(error, APIStatusError) else None
            # A rejected request is a defect to investigate; its ID is the
            # only detail logged, so no request content reaches the log.
            if status is LlmFailureStatus.REQUEST_REJECTED:
                logger.error(
                    "The provider rejected a categorization request (request ID %s).",
                    request_id,
                )
            return LlmFailure(status, request_id)

    def _create(
        self,
        *,
        model: str,
        max_tokens: int,
        system: object,
        messages: object,
        output_config: object,
    ) -> LlmResponse:
        """Call the Messages API and narrow the SDK response.

        The guard has validated the argument forms, so the casts below only
        state the SDK parameter types of values that already have them.

        Args:
            model: The model ID.
            max_tokens: The output token limit.
            system: The two system text blocks.
            messages: The single user message.
            output_config: The effort and the response format.

        Returns:
            LlmResponse: The text, stop reason, usage, and request ID.
        """
        raw = self._client.messages.with_raw_response.create(
            model=model,
            max_tokens=max_tokens,
            system=cast("Iterable[TextBlockParam]", system),
            messages=cast("Iterable[MessageParam]", messages),
            output_config=cast("OutputConfigParam", output_config),
        )
        message = raw.parse()
        return LlmResponse(
            text=_text_of(message),
            stop_reason=message.stop_reason,
            usage=_usage_of(message),
            request_id=raw.request_id,
        )
