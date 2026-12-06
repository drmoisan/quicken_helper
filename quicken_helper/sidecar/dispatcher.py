"""Request dispatch of the sidecar: envelope, method table, busy gate, control methods.

``Dispatcher.handle`` takes one item read by ``MessageReader`` and writes at
most one response through the ``MessageWriter``:

- A parse failure is answered with -32700 and ``id`` ``null``.
- A value that is not a JSON-RPC 2.0 request object (a batch array included)
  is answered with -32600 (SD17). A request without ``id`` is a client
  notification: it is logged at WARNING and answered with nothing.
- A method outside the 57 served names (the 16 D3 methods, ``settings.get``,
  ``settings.update``, ``storage.status``, the six ``categories.*`` methods,
  the six ``orders.*`` methods, the five ``orders.sync.*`` methods,
  ``orders.receipts.import``, ``orders.amazon.import``, the six
  ``categorize.*`` methods, the seven ``review.*`` methods, ``probe.run``,
  and the five ``grocery.*`` methods: ``grocery.analysis.run``,
  ``grocery.report.get``, ``grocery.lists.get``, ``grocery.lists.correct``,
  and ``grocery.overrides.status``) is -32601. While a task is registered,
  every method except the four control methods is -32007 (SD7).
- ``RpcError`` from a handler becomes its error response. Any other exception
  is caught at this per-message boundary only, logged with the method name and
  request id, and answered with -32603.
- A ``DeferredStart`` result is written first and started afterwards, so the
  response precedes every notification of its task (SD4).

The control methods ``system.handshake`` (SD3), ``system.ping``,
``system.shutdown``, and ``task.cancel`` are served here because they act on
the protocol and the task registry rather than on domain sessions.
"""

from __future__ import annotations

import logging
from typing import cast

from quicken_helper.sidecar import PROTOCOL_VERSION, SIDECAR_VERSION
from quicken_helper.sidecar.context import Handler, HandlerContext
from quicken_helper.sidecar.framing import (
    BUSY,
    INTERNAL_ERROR,
    INVALID_REQUEST,
    JSONRPC_VERSION,
    METHOD_NOT_FOUND,
    PROTOCOL_VERSION_MISMATCH,
    JsonObject,
    MessageWriter,
    ParsedMessage,
    ParseFailure,
    RequestId,
    RpcError,
    error_response,
    response,
)
from quicken_helper.sidecar.handlers_categories import CATEGORY_HANDLERS
from quicken_helper.sidecar.handlers_categorize import CATEGORIZE_HANDLERS
from quicken_helper.sidecar.handlers_grocery import GROCERY_HANDLERS
from quicken_helper.sidecar.handlers_match import MATCH_HANDLERS
from quicken_helper.sidecar.handlers_orders import ORDERS_HANDLERS
from quicken_helper.sidecar.handlers_orders_amazon import AMAZON_ORDER_HANDLERS
from quicken_helper.sidecar.handlers_probe import PROBE_HANDLERS
from quicken_helper.sidecar.handlers_review import REVIEW_HANDLERS
from quicken_helper.sidecar.handlers_session import SESSION_HANDLERS
from quicken_helper.sidecar.handlers_settings import SETTINGS_HANDLERS
from quicken_helper.sidecar.order_sync_handlers import ORDER_SYNC_HANDLERS
from quicken_helper.sidecar.payloads import (
    read_handshake_params,
    read_no_params,
    read_task_id,
)
from quicken_helper.sidecar.receipt_handlers import RECEIPT_HANDLERS
from quicken_helper.sidecar.tasks import DeferredStart

log = logging.getLogger(__name__)

# Methods served while a task is registered (SD7); every other method is busy-gated.
CONTROL_METHODS: frozenset[str] = frozenset(
    {"system.handshake", "system.ping", "system.shutdown", "task.cancel"}
)
_PROTOCOL_MAJOR: int = int(PROTOCOL_VERSION.split(".", 1)[0])


def _valid_id(value: object) -> bool:
    """Return whether ``value`` is a request id: a string or an integer, not ``bool``."""
    return isinstance(value, str) or (
        isinstance(value, int) and not isinstance(value, bool)
    )


def _invalid_request(reason: str) -> RpcError:
    """Return the -32600 error with ``data.reason``."""
    return RpcError(INVALID_REQUEST, data={"reason": reason})


class Dispatcher:
    """Validates request envelopes and routes them to the method handlers.

    Purpose:
        Turn each item read from standard input into at most one response and
        own the protocol-control methods.

    Usage:
        ``main`` creates one dispatcher over the handler context and the
        shared writer, calls ``handle`` per item, and stops reading once
        ``shutdown_requested`` is true.

    Thread safety:
        ``handle`` runs on the read-loop thread only; task notifications are
        written by worker threads through the same locked writer.

    Attributes:
        shutdown_requested: Set by ``system.shutdown``.
        _context: The handler context.
        _writer: The shared message writer.
        _handlers: The 57 served methods by name.
    """

    def __init__(self, context: HandlerContext, writer: MessageWriter) -> None:
        """Build the method table over ``context`` and ``writer``.

        Args:
            context: The handler context.
            writer: The shared message writer.

        Returns:
            None.
        """
        self.shutdown_requested = False
        self._context = context
        self._writer = writer
        self._handlers: dict[str, Handler] = {
            "system.handshake": self._handshake,
            "system.ping": self._ping,
            "system.shutdown": self._shutdown,
            "task.cancel": self._cancel,
            **SESSION_HANDLERS,
            **MATCH_HANDLERS,
            **SETTINGS_HANDLERS,
            **ORDERS_HANDLERS,
            **AMAZON_ORDER_HANDLERS,
            **CATEGORY_HANDLERS,
            **ORDER_SYNC_HANDLERS,
            **RECEIPT_HANDLERS,
            **CATEGORIZE_HANDLERS,
            **REVIEW_HANDLERS,
            **PROBE_HANDLERS,
            **GROCERY_HANDLERS,
        }

    @property
    def method_names(self) -> list[str]:
        """Return the sorted names of the methods this dispatcher serves."""
        return sorted(self._handlers)

    def handle(self, item: ParsedMessage | ParseFailure) -> None:
        """Answer one item read from the input stream.

        Args:
            item: A parsed JSON value, or the -32700 failure of a bad line.

        Returns:
            None.

        Side effects:
            Writes at most one response; may start a task.
        """
        # A line that failed to parse has no id, so its error carries id null.
        if isinstance(item, ParseFailure):
            self._writer.write(error_response(None, item.error))
            return
        self.dispatch_value(item.value)

    def dispatch_value(self, value: object) -> None:
        """Validate ``value`` as a request, call its handler, and write the answer.

        Args:
            value: One parsed JSON value.

        Returns:
            None.

        Side effects:
            Writes at most one response; logs a client notification at WARNING
            and an unexpected handler exception with its traceback.
        """
        # An array is a batch, and any other non-object cannot be a request.
        if not isinstance(value, dict):
            reason = (
                "batch requests are not supported"
                if isinstance(value, list)
                else "request must be an object"
            )
            self._writer.write(error_response(None, _invalid_request(reason)))
            return
        request = cast("JsonObject", value)
        # A request without "id" is a client notification; v1 defines none.
        if "id" not in request:
            log.warning("Ignoring client notification: %r", request.get("method"))
            return
        raw_id: object = request["id"]
        request_id = cast("RequestId", raw_id) if _valid_id(raw_id) else None
        method: object = request.get("method")
        try:
            error = self._envelope_error(request, request_id)
            if error is not None:
                raise error
            outcome = self._call(cast("str", method), request)
        except RpcError as error:
            self._writer.write(error_response(request_id, error))
            return
        except Exception as error:
            # Per-message boundary (spec ### Lifecycle): log, answer -32603, go on.
            log.exception("Unexpected error in method %r (id %r)", method, request_id)
            internal = RpcError(
                INTERNAL_ERROR, data={"exception_type": type(error).__name__}
            )
            self._writer.write(error_response(request_id, internal))
            return
        # A deferred task is started only after its response has been written.
        if isinstance(outcome, DeferredStart):
            self._writer.write(response(cast("RequestId", request_id), outcome.result))
            outcome.start()
            return
        self._writer.write(response(cast("RequestId", request_id), outcome))

    def _envelope_error(
        self, request: JsonObject, request_id: RequestId | None
    ) -> RpcError | None:
        """Return the -32600 error of an invalid request object, or ``None``.

        Args:
            request: The request object, which holds an ``id`` key.
            request_id: The id when it is valid, otherwise ``None``.

        Returns:
            RpcError | None: The first envelope violation found.
        """
        # Check each envelope rule in a fixed order so the reason is stable.
        if request_id is None:
            return _invalid_request("id must be a string or an integer")
        if request.get("jsonrpc") != JSONRPC_VERSION:
            return _invalid_request('jsonrpc must be "2.0"')
        if not isinstance(request.get("method"), str):
            return _invalid_request("method must be a string")
        if "params" in request and not isinstance(request["params"], dict):
            return _invalid_request("params must be an object")
        return None

    def _call(self, method: str, request: JsonObject) -> JsonObject | DeferredStart:
        """Route ``method`` to its handler after the method and busy checks.

        Args:
            method: The method name.
            request: The valid request object.

        Returns:
            JsonObject | DeferredStart: The handler's result.

        Raises:
            RpcError: -32601 for an unknown method, -32007 for a busy-gated
                method while a task is registered, or the handler's error.
        """
        # The method check comes first, so a misspelled name is -32601 even
        # while busy; the busy gate exempts the four control methods (SD7).
        handler = self._handlers.get(method)
        if handler is None:
            raise RpcError(METHOD_NOT_FOUND, data={"method": method})
        if method not in CONTROL_METHODS and self._context.tasks.is_busy:
            raise RpcError(BUSY, data={"method": method})
        params = cast("JsonObject", request.get("params", {}))
        return handler(self._context, params)

    def _handshake(self, context: HandlerContext, params: JsonObject) -> JsonObject:
        """Serve ``system.handshake`` (SD3): refuse only a different major version.

        Raises:
            RpcError: -32602 for invalid params; -32001 with
                ``data.supported_versions`` for a different major version.
        """
        handshake = read_handshake_params(params)
        if handshake.major != _PROTOCOL_MAJOR:
            raise RpcError(
                PROTOCOL_VERSION_MISMATCH,
                data={"supported_versions": [PROTOCOL_VERSION]},
            )
        return {
            "protocol_version": PROTOCOL_VERSION,
            "sidecar_version": SIDECAR_VERSION,
            "methods": self.method_names,
        }

    def _ping(self, context: HandlerContext, params: JsonObject) -> JsonObject:
        """Serve ``system.ping``; -32602 for any param."""
        read_no_params(params)
        return {"status": "ok"}

    def _shutdown(self, context: HandlerContext, params: JsonObject) -> JsonObject:
        """Serve ``system.shutdown``: request the end of the read loop; -32602 for any param."""
        read_no_params(params)
        self.shutdown_requested = True
        return {"status": "shutting_down"}

    def _cancel(self, context: HandlerContext, params: JsonObject) -> DeferredStart:
        """Serve ``task.cancel``: respond, then cancel; -32602 or -32005 otherwise."""
        return context.tasks.cancel(read_task_id(params))
