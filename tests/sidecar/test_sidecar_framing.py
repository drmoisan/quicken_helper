"""Tests for ``quicken_helper.sidecar.framing``.

Covers the line reader (terminators, blank lines, parse failures, end of
input), the locked line writer (encoding, flushing, NaN rejection), the D4
error names, and the JSON-RPC message builders. Streams are in-memory.
"""

from __future__ import annotations

import io

import pytest
from sidecar_harness import RecordingWriter

from quicken_helper.sidecar import framing
from quicken_helper.sidecar.framing import (
    ERROR_NAMES,
    MessageReader,
    MessageWriter,
    ParsedMessage,
    ParseFailure,
    RpcError,
)

# The twelve D4 codes and their names as written in epic decision D4 and the spec.
D4_NAMES: dict[int, str] = {
    -32700: "parse error",
    -32600: "invalid request",
    -32601: "method not found",
    -32602: "invalid params",
    -32603: "internal error",
    -32001: "protocol_version_mismatch",
    -32002: "invalid_state",
    -32003: "io_error",
    -32004: "input_parse_error",
    -32005: "task_not_found",
    -32006: "task_cancelled",
    -32007: "busy",
}


def read_all(data: bytes) -> list[ParsedMessage | ParseFailure]:
    """Return every item a reader produces from ``data`` until end of input."""
    reader = MessageReader(io.BytesIO(data))
    items: list[ParsedMessage | ParseFailure] = []
    # Drain the reader; ``None`` marks the end of input.
    while (item := reader.read()) is not None:
        items.append(item)
    return items


def test_reader_strips_crlf_and_lf() -> None:
    """LF, CRLF, and an unterminated last line each yield their parsed value."""
    # Arrange
    data = b'{"a":1}\n{"b":2}\r\n{"c":3}'

    # Act
    items = read_all(data)

    # Assert
    assert items == [
        ParsedMessage({"a": 1}),
        ParsedMessage({"b": 2}),
        ParsedMessage({"c": 3}),
    ]


def test_reader_skips_blank_lines() -> None:
    """Empty and whitespace-only lines are skipped without producing an item."""
    # Arrange
    data = b'\n  \r\n{"a":1}\n\n'

    # Act
    items = read_all(data)

    # Assert
    assert items == [ParsedMessage({"a": 1})]


def test_reader_reports_invalid_utf8_as_parse_error() -> None:
    """A line that is not valid UTF-8 yields a -32700 failure, and reading continues."""
    # Arrange
    data = b'\xff\xfe{"a":1}\n{"b":2}\n'

    # Act
    items = read_all(data)

    # Assert
    assert len(items) == 2
    failure = items[0]
    assert isinstance(failure, ParseFailure)
    assert failure.error.code == -32700
    assert failure.error.data["detail"].startswith("invalid UTF-8")
    assert items[1] == ParsedMessage({"b": 2})


def test_reader_reports_invalid_json_as_parse_error() -> None:
    """A line that is not valid JSON yields a -32700 failure named ``parse error``."""
    # Arrange
    data = b"{not json\n"

    # Act
    items = read_all(data)

    # Assert
    assert len(items) == 1
    failure = items[0]
    assert isinstance(failure, ParseFailure)
    assert failure.error.to_error_object()["code"] == -32700
    assert failure.error.message == "parse error"
    assert failure.error.data["detail"].startswith("invalid JSON")


def test_reader_returns_none_at_end_of_input() -> None:
    """An exhausted stream, including one holding only blank lines, returns ``None``."""
    # Arrange
    empty = MessageReader(io.BytesIO(b""))
    blank_only = MessageReader(io.BytesIO(b"\n\r\n"))

    # Act
    results = (empty.read(), blank_only.read())

    # Assert
    assert results == (None, None)


def test_writer_writes_one_utf8_line_per_message() -> None:
    """Each message is one compact UTF-8 line ending in ``\\n``, flushed once."""
    # Arrange
    sink = RecordingWriter()
    writer = MessageWriter(sink)

    # Act
    writer.write({"text": "café", "n": 1})
    writer.write({"list": [1, 2]})

    # Assert
    assert sink.raw == [
        '{"text":"café","n":1}\n'.encode(),
        b'{"list":[1,2]}\n',
    ]
    assert sink.flush_count == 2
    assert sink.messages == [{"text": "café", "n": 1}, {"list": [1, 2]}]


def test_writer_rejects_nan() -> None:
    """A message holding NaN raises ``ValueError`` and writes nothing."""
    # Arrange
    sink = RecordingWriter()
    writer = MessageWriter(sink)

    # Act / Assert
    with pytest.raises(ValueError):
        writer.write({"fraction": float("nan")})
    assert sink.raw == []
    assert sink.flush_count == 0


@pytest.mark.parametrize("code", sorted(D4_NAMES))
def test_error_names_match_d4(code: int) -> None:
    """Each of the 12 D4 codes maps to its D4 name, and ``RpcError`` uses it as message."""
    # Arrange
    expected = D4_NAMES[code]

    # Act
    error = RpcError(code)

    # Assert
    assert len(ERROR_NAMES) == 12
    assert ERROR_NAMES[code] == expected
    assert error.message == expected
    assert error.to_error_object() == {"code": code, "message": expected}


def test_builders_produce_jsonrpc_shapes() -> None:
    """Response, error response, and notification builders produce JSON-RPC 2.0 shapes."""
    # Arrange
    error = RpcError(framing.BUSY, data={"task_id": "task-1"})

    # Act
    success = framing.response(7, {"status": "ok"})
    failure = framing.error_response("abc", error)
    null_id = framing.error_response(None, RpcError(framing.PARSE_ERROR))
    note = framing.notification("task.progress", {"task_id": "task-1"})

    # Assert
    assert success == {"jsonrpc": "2.0", "id": 7, "result": {"status": "ok"}}
    assert failure == {
        "jsonrpc": "2.0",
        "id": "abc",
        "error": {"code": -32007, "message": "busy", "data": {"task_id": "task-1"}},
    }
    assert null_id == {
        "jsonrpc": "2.0",
        "id": None,
        "error": {"code": -32700, "message": "parse error"},
    }
    assert note == {
        "jsonrpc": "2.0",
        "method": "task.progress",
        "params": {"task_id": "task-1"},
    }
