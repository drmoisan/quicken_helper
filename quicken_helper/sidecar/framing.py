"""Message framing, error codes, and message builders of the sidecar protocol.

Framing (epic decision D1, spec SD15): one UTF-8 JSON message per line,
terminated by ``\\n``, read from and written to binary streams so that the
Windows text-mode newline and code-page translation never apply.

Contents:
    - The D4 error code constants and ``ERROR_NAMES`` (code to name).
    - ``RpcError``: an exception carrying one D4 error object.
    - ``MessageReader``: turns input lines into ``ParsedMessage`` or
      ``ParseFailure`` values and returns ``None`` at end of input.
    - ``MessageWriter``: the single, locked writer of every outgoing message.
    - ``response``, ``error_response``, and ``notification`` builders.

The module performs I/O only on the streams passed to its classes and creates
no lock, thread, or stream at import time.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from typing import Any, Protocol

# JSON objects exchanged on the wire. Their member values are heterogeneous
# JSON values with no common static type, hence ``Any``.
type JsonObject = dict[str, Any]
# A JSON-RPC request identifier accepted by the sidecar (SD17).
type RequestId = int | str

JSONRPC_VERSION = "2.0"

# JSON-RPC standard error codes (D4).
PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
# Application error codes (D4).
PROTOCOL_VERSION_MISMATCH = -32001
INVALID_STATE = -32002
IO_ERROR = -32003
INPUT_PARSE_ERROR = -32004
TASK_NOT_FOUND = -32005
TASK_CANCELLED = -32006
BUSY = -32007

# The D4 name of each code; every error object carries the name as ``message``.
ERROR_NAMES: dict[int, str] = {
    PARSE_ERROR: "parse error",
    INVALID_REQUEST: "invalid request",
    METHOD_NOT_FOUND: "method not found",
    INVALID_PARAMS: "invalid params",
    INTERNAL_ERROR: "internal error",
    PROTOCOL_VERSION_MISMATCH: "protocol_version_mismatch",
    INVALID_STATE: "invalid_state",
    IO_ERROR: "io_error",
    INPUT_PARSE_ERROR: "input_parse_error",
    TASK_NOT_FOUND: "task_not_found",
    TASK_CANCELLED: "task_cancelled",
    BUSY: "busy",
}


class RpcError(Exception):
    """An error that is reported to the client as one D4 error object.

    Purpose:
        Carry a D4 code, its name, and optional context from the point where a
        protocol error is detected to the code that writes the error object.

    Usage:
        Raise ``RpcError(INVALID_PARAMS, data={"reason": ...})``; the
        dispatcher (synchronous errors) and the task manager (task errors)
        convert it with ``to_error_object``.

    Invariants:
        ``message`` is always the D4 name of ``code``.

    Attributes:
        code: One of the twelve D4 codes.
        message: The D4 name of ``code``.
        data: Optional JSON context, or ``None``.
    """

    def __init__(self, code: int, *, data: Any = None) -> None:
        """Create the error for ``code`` with optional ``data``.

        Args:
            code: A D4 error code; it must be a key of ``ERROR_NAMES``.
            data: Optional JSON-serializable context.

        Returns:
            None.

        Raises:
            KeyError: When ``code`` is not a D4 code.
        """
        self.code = code
        self.message = ERROR_NAMES[code]
        self.data = data
        super().__init__(f"{code} {self.message}")

    def to_error_object(self) -> JsonObject:
        """Return the JSON-RPC error object of this error.

        Returns:
            JsonObject: ``{"code", "message"}`` plus ``"data"`` when ``data``
            is not ``None``.
        """
        error: JsonObject = {"code": self.code, "message": self.message}
        # Context is optional; an absent value is omitted rather than null.
        if self.data is not None:
            error["data"] = self.data
        return error


class BinarySource(Protocol):
    """Binary input stream read one line at a time (standard input in production)."""

    def readline(self) -> bytes:
        """Return the next line including its terminator, or ``b""`` at end of input."""
        ...


class BinarySink(Protocol):
    """Binary output stream (standard output in production)."""

    def write(self, data: bytes, /) -> object:
        """Write ``data``; the return value is ignored."""
        ...

    def flush(self) -> object:
        """Flush buffered output; the return value is ignored."""
        ...


@dataclass(frozen=True)
class ParsedMessage:
    """One input line parsed as JSON.

    Attributes:
        value: The parsed JSON value, not yet checked against the envelope.
    """

    value: object


@dataclass(frozen=True)
class ParseFailure:
    """One input line that is not valid UTF-8 or not valid JSON.

    Attributes:
        error: The -32700 error to report with a ``null`` id.
    """

    error: RpcError


class MessageReader:
    """Reads newline-delimited JSON messages from a binary stream.

    Purpose:
        Turn raw input lines into parsed values without knowing the JSON-RPC
        envelope rules, which the dispatcher applies.

    Usage:
        Call ``read()`` until it returns ``None`` (end of input).

    Flow:
        Read a line, remove a trailing ``\\r\\n`` or ``\\n``, skip blank lines,
        decode UTF-8, and parse JSON.

    Attributes:
        _stream: The binary source.
    """

    def __init__(self, stream: BinarySource) -> None:
        """Hold ``stream`` for later reads.

        Args:
            stream: The binary input stream.

        Returns:
            None.
        """
        self._stream = stream

    def read(self) -> ParsedMessage | ParseFailure | None:
        """Return the next message, a parse failure, or ``None`` at end of input.

        Returns:
            ParsedMessage | ParseFailure | None: The parsed value of the next
            non-blank line, a -32700 failure for a line that is not valid
            UTF-8 or JSON, or ``None`` when the stream is exhausted.

        Side effects:
            Consumes lines from the stream, including skipped blank lines.
        """
        # Skip blank lines until a line with content or the end of input.
        while True:
            raw = self._stream.readline()
            # An empty read (not an empty line, which still holds "\n") is the
            # end of input.
            if raw == b"":
                return None
            line = _strip_terminator(raw)
            if line.strip() != b"":
                return _parse_line(line)


def _strip_terminator(raw: bytes) -> bytes:
    """Return ``raw`` without one trailing ``\\n`` or ``\\r\\n``.

    Args:
        raw: One line as read, possibly without a terminator at end of input.

    Returns:
        bytes: The line content.
    """
    # Remove the newline first, then a carriage return that preceded it, so
    # both LF and CRLF framing are accepted.
    if raw.endswith(b"\n"):
        raw = raw[:-1]
    if raw.endswith(b"\r"):
        raw = raw[:-1]
    return raw


def _parse_line(line: bytes) -> ParsedMessage | ParseFailure:
    """Decode and parse one non-blank line.

    Args:
        line: The line content without its terminator.

    Returns:
        ParsedMessage | ParseFailure: The parsed value, or a -32700 failure
        whose ``data.detail`` describes the decoding or parsing error.
    """
    # Decoding and parsing failures are both parse errors (D4 -32700); the
    # detail text tells the client which step failed.
    try:
        text = line.decode("utf-8")
    except UnicodeDecodeError as exc:
        return ParseFailure(
            RpcError(PARSE_ERROR, data={"detail": f"invalid UTF-8: {exc}"})
        )
    try:
        value: object = json.loads(text)
    except json.JSONDecodeError as exc:
        return ParseFailure(
            RpcError(PARSE_ERROR, data={"detail": f"invalid JSON: {exc}"})
        )
    return ParsedMessage(value)


class MessageWriter:
    """The single writer of every outgoing protocol message.

    Purpose:
        Serialize one message per line and write it whole, so that responses
        from the read loop and notifications from a worker thread never
        interleave on standard output (SD15).

    Usage:
        Create one writer over the binary output stream and pass it to every
        component that emits messages.

    Invariants:
        Each message is serialized before the lock is taken, so a message that
        cannot be serialized (for example a NaN value) writes nothing.

    Side effects:
        Writes and flushes the stream under a ``threading.Lock``.

    Attributes:
        _stream: The binary output stream.
        _lock: Serializes writes from different threads.
    """

    def __init__(self, stream: BinarySink) -> None:
        """Hold ``stream`` and create the write lock.

        Args:
            stream: The binary output stream.

        Returns:
            None.
        """
        self._stream = stream
        self._lock = threading.Lock()

    def write(self, message: JsonObject) -> None:
        """Write ``message`` as one UTF-8 JSON line and flush.

        Args:
            message: The JSON-RPC message.

        Returns:
            None.

        Raises:
            ValueError: When the message holds NaN or an infinity
                (``allow_nan=False``).
            TypeError: When the message holds a value that JSON cannot
                represent.
        """
        text = json.dumps(
            message, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        )
        data = (text + "\n").encode("utf-8")
        with self._lock:
            self._stream.write(data)
            self._stream.flush()


def response(request_id: RequestId, result: JsonObject) -> JsonObject:
    """Return a JSON-RPC success response.

    Args:
        request_id: The id of the request being answered.
        result: The method result object.

    Returns:
        JsonObject: ``{"jsonrpc": "2.0", "id": ..., "result": ...}``.
    """
    return {"jsonrpc": JSONRPC_VERSION, "id": request_id, "result": result}


def error_response(request_id: RequestId | None, error: RpcError) -> JsonObject:
    """Return a JSON-RPC error response.

    Args:
        request_id: The id of the request, or ``None`` when it is unknown
            (parse errors and invalid envelopes).
        error: The error to report.

    Returns:
        JsonObject: ``{"jsonrpc": "2.0", "id": ..., "error": {...}}``.
    """
    return {
        "jsonrpc": JSONRPC_VERSION,
        "id": request_id,
        "error": error.to_error_object(),
    }


def notification(method: str, params: JsonObject) -> JsonObject:
    """Return a JSON-RPC notification (a message without ``id``).

    Args:
        method: The notification name, for example ``task.progress``.
        params: The notification params object.

    Returns:
        JsonObject: ``{"jsonrpc": "2.0", "method": ..., "params": ...}``.
    """
    return {"jsonrpc": JSONRPC_VERSION, "method": method, "params": params}
