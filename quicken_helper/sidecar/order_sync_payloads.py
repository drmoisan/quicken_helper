"""Param readers of the ``orders.sync.*`` and ``orders.receipts.import`` methods.

The readers are pure and perform no I/O; ``payloads.py`` stays unchanged. Each
violation raises ``RpcError`` -32602 with ``data = {"param", "reason"}`` through
``invalid_param``. The fixed limits of spec ``### Fixed limits`` are enforced
here, before any task starts:

- captures per submission: 1 to 200; capture body: 4 MiB of characters;
- pasted receipt text: 1,048,576 characters (reason ``too_large``);
- PDF data: 11,184,812 base64 characters, checked before decoding, then strict
  base64, then 8 MiB decoded (reason ``too_large``);
- ``merchant``: 1 to 200 characters; ``purchase_date``: ``YYYY-MM-DD``;
- user name: 1 to 256 characters; password: 1 to 1024 characters.

No reader echoes a param value in an error, so neither receipt text, PDF data,
nor a password can reach a response or a log line through this module.
"""

from __future__ import annotations

import base64
import binascii
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import TYPE_CHECKING, cast

from quicken_helper.orders.adapters.capture_orders import KIND_HTML, KIND_JSON, Capture
from quicken_helper.orders.adapters.sync_history import SYNC_RETAILERS
from quicken_helper.sidecar.framing import JsonObject, RpcError
from quicken_helper.sidecar.payloads import ParamReader, invalid_param

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = [
    "MAX_CAPTURES",
    "MAX_CAPTURE_BODY_CHARS",
    "MAX_MERCHANT_CHARS",
    "MAX_PASSWORD_CHARS",
    "MAX_PDF_BYTES",
    "MAX_PDF_ENCODED_CHARS",
    "MAX_RECEIPT_TEXT_CHARS",
    "MAX_USERNAME_CHARS",
    "SOURCE_PDF",
    "SOURCE_TEXT",
    "TOO_LARGE",
    "ReceiptImportParams",
    "SetLoginParams",
    "SyncSubmitParams",
    "decode_base64",
    "read_receipt_import_params",
    "read_retailer_param",
    "read_set_login_params",
    "read_sync_submit_params",
]

MAX_CAPTURES = 200
MAX_CAPTURE_BODY_CHARS = 4 * 1024 * 1024
MAX_RECEIPT_TEXT_CHARS = 1_048_576
MAX_PDF_BYTES = 8 * 1024 * 1024
MAX_PDF_ENCODED_CHARS = 11_184_812
MAX_MERCHANT_CHARS = 200
MAX_USERNAME_CHARS = 256
MAX_PASSWORD_CHARS = 1024

TOO_LARGE = "too_large"
SOURCE_TEXT = "text"
SOURCE_PDF = "pdf_base64"

_CAPTURE_KINDS = frozenset({KIND_JSON, KIND_HTML})
_CAPTURE_KEYS = ("kind", "rule", "body")
_DATE_FORMAT = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True, kw_only=True)
class SyncSubmitParams:
    """``orders.sync.submit`` params.

    Attributes:
        retailer: ``target`` or ``walmart``.
        captured_at: The capture time as sent (an ISO 8601 date-time with offset).
        captures: The captures in submission order (1 to 200).
    """

    retailer: str
    captured_at: str
    captures: tuple[Capture, ...]


@dataclass(frozen=True, kw_only=True)
class SetLoginParams:
    """``orders.sync.set_login`` params.

    Attributes:
        retailer: ``target`` or ``walmart``.
        username: The user name (1 to 256 characters).
        password: The password (1 to 1024 characters); never logged.
    """

    retailer: str
    username: str
    password: str


@dataclass(frozen=True, kw_only=True)
class ReceiptImportParams:
    """``orders.receipts.import`` params.

    Attributes:
        kind: ``text`` or ``pdf_base64``.
        text: The pasted text for a ``text`` source, else ``None``.
        pdf: The decoded PDF bytes for a ``pdf_base64`` source, else ``None``.
        merchant: The merchant override, or ``None``.
        purchase_date: The purchase-date override, or ``None``.
    """

    kind: str
    text: str | None
    pdf: bytes | None
    merchant: str | None
    purchase_date: date | None


def decode_base64(data: str) -> bytes:
    """Decode strict base64 text (no whitespace, correct padding).

    Args:
        data: The base64 text.

    Returns:
        bytes: The decoded bytes.

    Raises:
        binascii.Error: When ``data`` is not strict base64.
    """
    return base64.b64decode(data, validate=True)


def _retailer(reader: ParamReader) -> str:
    """Return the ``retailer`` param, which must name a sync retailer.

    Args:
        reader: The reader of the request params.

    Returns:
        str: ``target`` or ``walmart``.

    Raises:
        RpcError: -32602 (``param`` ``retailer``) when it is missing, not a
            string, or not a sync retailer.
    """
    retailer = reader.text("retailer")
    if retailer not in SYNC_RETAILERS:
        raise invalid_param("retailer", "unknown retailer")
    return retailer


def _bounded_text(reader: ParamReader, key: str, minimum: int, maximum: int) -> str:
    """Return the required string ``key`` whose length is in ``minimum..maximum``.

    Args:
        reader: The reader of the params object.
        key: The param name.
        minimum: The shortest accepted length.
        maximum: The longest accepted length.

    Returns:
        str: The value.

    Raises:
        RpcError: -32602 when absent, not a string, or of a length outside the range.
    """
    value = reader.text(key)
    if not minimum <= len(value) <= maximum:
        raise invalid_param(key, "length out of range")
    return value


def read_retailer_param(params: JsonObject) -> str:
    """Read the only param ``retailer`` of the per-retailer methods.

    Args:
        params: The request params.

    Returns:
        str: ``target`` or ``walmart``.

    Raises:
        RpcError: -32602 for an unknown key or a missing, non-string, or
            unknown ``retailer``.
    """
    return _retailer(ParamReader(params, ("retailer",)))


def _captured_at(reader: ParamReader) -> str:
    """Return ``captured_at``, which must be an ISO 8601 date-time with an offset.

    Args:
        reader: The reader of the request params.

    Returns:
        str: The value as sent.

    Raises:
        RpcError: -32602 when it is missing, not a string, or malformed.
    """
    text = reader.text("captured_at")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        raise invalid_param("captured_at", "must be a date-time") from None
    # A date without a time or a time without an offset is not a protocol date-time.
    if "T" not in text or parsed.tzinfo is None:
        raise invalid_param("captured_at", "must be a date-time with an offset")
    return text


def _capture(value: object, index: int) -> Capture:
    """Read one capture envelope ``{kind, rule, body}``.

    Args:
        value: The list element.
        index: Its position, used in the ``param`` name.

    Returns:
        Capture: The capture.

    Raises:
        RpcError: -32602 naming ``captures[<index>]`` or one of its keys for a
            non-object, an unknown or missing key, a kind other than ``json``
            or ``html``, an empty rule, or a body above 4 MiB of characters.
    """
    prefix = f"captures[{index}]"
    if not isinstance(value, dict):
        raise invalid_param(prefix, "must be an object")
    reader = _nested_reader(cast("JsonObject", value), _CAPTURE_KEYS, prefix)
    kind = _nested(prefix, lambda: reader.text("kind"))
    if kind not in _CAPTURE_KINDS:
        raise invalid_param(f"{prefix}.kind", "must be json or html")
    rule = _nested(prefix, lambda: reader.text("rule"))
    if not rule:
        raise invalid_param(f"{prefix}.rule", "length out of range")
    body = _nested(prefix, lambda: reader.text("body"))
    if len(body) > MAX_CAPTURE_BODY_CHARS:
        raise invalid_param(f"{prefix}.body", TOO_LARGE)
    return Capture(kind=kind, rule=rule, body=body)


def _nested_reader(
    value: JsonObject, allowed: tuple[str, ...], prefix: str
) -> ParamReader:
    """Return a reader over a nested object whose errors name ``<prefix>.<key>``.

    Args:
        value: The nested params object.
        allowed: The keys it accepts.
        prefix: The param path of the object.

    Returns:
        ParamReader: The reader.

    Raises:
        RpcError: -32602 naming ``<prefix>.<key>`` for an unknown key.
    """
    return _nested(prefix, lambda: ParamReader(value, allowed))


def _nested[T](prefix: str, read: Callable[[], T]) -> T:
    """Run ``read`` and prefix the ``param`` of a -32602 error with ``prefix``.

    Args:
        prefix: The param path of the enclosing object.
        read: The read of one value of that object.

    Returns:
        T: The value read.

    Raises:
        RpcError: The reader's -32602 error with ``param`` ``<prefix>.<key>``.
    """
    try:
        return read()
    except RpcError as error:
        data = cast("dict[str, str]", error.data)
        raise invalid_param(f"{prefix}.{data['param']}", data["reason"]) from None


def read_sync_submit_params(params: JsonObject) -> SyncSubmitParams:
    """Read ``orders.sync.submit`` params (spec D12).

    Args:
        params: The request params.

    Returns:
        SyncSubmitParams: The retailer, the capture time, and the captures.

    Raises:
        RpcError: -32602 for an unknown key, an unknown retailer, a malformed
            ``captured_at``, a ``captures`` value that is not a list of 1 to
            200 envelopes, or an invalid envelope.
    """
    reader = ParamReader(params, ("retailer", "captured_at", "captures"))
    retailer = _retailer(reader)
    captured_at = _captured_at(reader)
    raw = cast("object", params.get("captures"))
    if "captures" not in params:
        raise invalid_param("captures", "missing required param")
    if not isinstance(raw, list):
        raise invalid_param("captures", "must be a list")
    elements = cast("list[object]", raw)
    if not 1 <= len(elements) <= MAX_CAPTURES:
        raise invalid_param("captures", "count out of range")
    # Read every envelope in order; the first invalid one names its position.
    captures = tuple(_capture(value, index) for index, value in enumerate(elements))
    return SyncSubmitParams(
        retailer=retailer, captured_at=captured_at, captures=captures
    )


def read_set_login_params(params: JsonObject) -> SetLoginParams:
    """Read ``orders.sync.set_login`` params.

    Args:
        params: The request params.

    Returns:
        SetLoginParams: The retailer, user name, and password.

    Raises:
        RpcError: -32602 for an unknown key, an unknown retailer, or a user name
            or password that is missing, not a string, or of a length outside
            1 to 256 or 1 to 1024 characters.
    """
    reader = ParamReader(params, ("retailer", "username", "password"))
    return SetLoginParams(
        retailer=_retailer(reader),
        username=_bounded_text(reader, "username", 1, MAX_USERNAME_CHARS),
        password=_bounded_text(reader, "password", 1, MAX_PASSWORD_CHARS),
    )


def _purchase_date(reader: ParamReader) -> date | None:
    """Return the optional ``purchase_date`` (``YYYY-MM-DD``), or ``None``.

    Args:
        reader: The reader of the request params.

    Returns:
        date | None: The date, or ``None`` when absent.

    Raises:
        RpcError: -32602 for a non-string, a text outside the format, or an
            invalid calendar date.
    """
    if not reader.has("purchase_date"):
        return None
    text = reader.text("purchase_date")
    if _DATE_FORMAT.match(text) is None:
        raise invalid_param("purchase_date", "must match YYYY-MM-DD")
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise invalid_param("purchase_date", "invalid calendar date") from None


def _pdf_bytes(data: str) -> bytes:
    """Return the decoded PDF bytes after the encoded and decoded caps.

    The encoded cap is checked before decoding, so an oversize request is
    refused without allocating its decoded bytes.

    Args:
        data: The base64 text of ``source.data``.

    Returns:
        bytes: The decoded bytes.

    Raises:
        RpcError: -32602 (``source.data``) with reason ``too_large`` above
            either cap, or for text that is not strict base64.
    """
    if len(data) > MAX_PDF_ENCODED_CHARS:
        raise invalid_param("source.data", TOO_LARGE)
    try:
        decoded = decode_base64(data)
    except binascii.Error:
        raise invalid_param("source.data", "must be strict base64") from None
    if len(decoded) > MAX_PDF_BYTES:
        raise invalid_param("source.data", TOO_LARGE)
    return decoded


def _source(params: JsonObject) -> tuple[str, str | None, bytes | None]:
    """Read ``source``: ``{kind: "text", text}`` or ``{kind: "pdf_base64", data}``.

    Args:
        params: The request params.

    Returns:
        tuple[str, str | None, bytes | None]: The kind, the text of a text
        source, and the decoded bytes of a PDF source.

    Raises:
        RpcError: -32602 with a ``param`` starting with ``source`` for any
            violation, including reason ``too_large`` above a cap.
    """
    if "source" not in params:
        raise invalid_param("source", "missing required param")
    raw = cast("object", params["source"])
    if not isinstance(raw, dict):
        raise invalid_param("source", "must be an object")
    source = cast("JsonObject", raw)
    kind_value = cast("object", source.get("kind"))
    if "kind" not in source:
        raise invalid_param("source.kind", "missing required param")
    if not isinstance(kind_value, str):
        raise invalid_param("source.kind", "must be a string")
    # Routing table: a text source carries ``text``; a PDF source carries
    # base64 ``data``; any other kind (for example ``image``) is refused.
    if kind_value == SOURCE_TEXT:
        reader = _nested_reader(source, ("kind", "text"), "source")
        text = _nested("source", lambda: reader.text("text"))
        if len(text) > MAX_RECEIPT_TEXT_CHARS:
            raise invalid_param("source.text", TOO_LARGE)
        return SOURCE_TEXT, text, None
    if kind_value == SOURCE_PDF:
        reader = _nested_reader(source, ("kind", "data"), "source")
        data = _nested("source", lambda: reader.text("data"))
        return SOURCE_PDF, None, _pdf_bytes(data)
    raise invalid_param("source.kind", "must be text or pdf_base64")


def read_receipt_import_params(params: JsonObject) -> ReceiptImportParams:
    """Read ``orders.receipts.import`` params.

    Args:
        params: The request params.

    Returns:
        ReceiptImportParams: The source and the optional overrides.

    Raises:
        RpcError: -32602 for an unknown key, an invalid source (reason
            ``too_large`` above a cap), a ``merchant`` outside 1 to 200
            characters, or a malformed ``purchase_date``.
    """
    reader = ParamReader(params, ("source", "merchant", "purchase_date"))
    kind, text, pdf = _source(params)
    merchant = (
        _bounded_text(reader, "merchant", 1, MAX_MERCHANT_CHARS)
        if reader.has("merchant")
        else None
    )
    return ReceiptImportParams(
        kind=kind,
        text=text,
        pdf=pdf,
        merchant=merchant,
        purchase_date=_purchase_date(reader),
    )
