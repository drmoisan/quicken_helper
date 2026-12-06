"""Tests for ``quicken_helper.sidecar.order_sync_payloads``.

Every reader is called with an in-memory params object; each violation is
asserted as -32602 with ``data.param`` and ``data.reason``. All values are
synthetic, and no value is read from a file.
"""

from __future__ import annotations

import base64
from datetime import date
from typing import Any

import pytest

from quicken_helper.sidecar import order_sync_payloads as payloads
from quicken_helper.sidecar.framing import RpcError
from quicken_helper.sidecar.order_sync_payloads import (
    MAX_CAPTURE_BODY_CHARS,
    MAX_CAPTURES,
    MAX_PDF_BYTES,
    MAX_PDF_ENCODED_CHARS,
    MAX_RECEIPT_TEXT_CHARS,
    read_receipt_import_params,
    read_retailer_param,
    read_set_login_params,
    read_sync_submit_params,
)

CAPTURED_AT = "2026-01-15T10:00:00+00:00"
SYNTHETIC_BODY = '{"orders": []}'


def capture(**overrides: object) -> dict[str, object]:
    """Return a valid synthetic capture envelope with ``overrides`` applied."""
    envelope: dict[str, object] = {
        "kind": "json",
        "rule": "order_history",
        "body": SYNTHETIC_BODY,
    }
    envelope.update(overrides)
    return envelope


def submit(**overrides: object) -> dict[str, Any]:
    """Return valid ``orders.sync.submit`` params with ``overrides`` applied."""
    params: dict[str, Any] = {
        "retailer": "target",
        "captured_at": CAPTURED_AT,
        "captures": [capture()],
    }
    params.update(overrides)
    return params


def error_data(read: Any, params: dict[str, Any]) -> dict[str, str]:
    """Call ``read(params)`` and return the data of the -32602 error it raises."""
    with pytest.raises(RpcError) as caught:
        read(params)
    assert caught.value.code == -32602, "the reader must raise invalid params"
    data: dict[str, str] = caught.value.data
    return data


def test_submit_params_accept_valid_and_reject_each_violation() -> None:
    """A valid submission is read; each invalid field is -32602 naming its param."""
    # Arrange
    cases: list[tuple[dict[str, Any], str]] = [
        ({"retailer": "example-retailer"}, "retailer"),
        ({"retailer": 7}, "retailer"),
        ({"captured_at": "2026-01-15"}, "captured_at"),
        ({"captured_at": "2026-01-15T10:00:00"}, "captured_at"),
        ({"captured_at": "not a time"}, "captured_at"),
        ({"captures": "none"}, "captures"),
        ({"captures": ["text"]}, "captures[0]"),
        ({"captures": [capture(kind="image")]}, "captures[0].kind"),
        ({"captures": [capture(kind=3)]}, "captures[0].kind"),
        ({"captures": [capture(rule="")]}, "captures[0].rule"),
        ({"captures": [capture(body=None)]}, "captures[0].body"),
        ({"captures": [capture(url="https://shop.example/")]}, "captures[0].url"),
        ({"extra": 1}, "extra"),
    ]
    missing_captures = submit()
    del missing_captures["captures"]
    missing_rule = capture()
    del missing_rule["rule"]

    # Act
    accepted = read_sync_submit_params(submit(retailer="walmart"))
    params_of_errors = [
        error_data(read_sync_submit_params, submit(**fields))["param"]
        for fields, _ in cases
    ]
    missing = error_data(read_sync_submit_params, missing_captures)
    missing_key = error_data(read_sync_submit_params, submit(captures=[missing_rule]))

    # Assert
    assert accepted.retailer == "walmart"
    assert accepted.captured_at == CAPTURED_AT
    assert [(c.kind, c.rule, c.body) for c in accepted.captures] == [
        ("json", "order_history", SYNTHETIC_BODY)
    ]
    assert params_of_errors == [param for _, param in cases]
    assert missing == {"param": "captures", "reason": "missing required param"}
    assert missing_key["param"] == "captures[0].rule"


def test_capture_count_and_body_caps() -> None:
    """1 to 200 captures and bodies up to 4 MiB characters are accepted; beyond is -32602."""
    # Arrange
    at_cap = [capture() for _ in range(MAX_CAPTURES)]
    over_cap = [capture() for _ in range(MAX_CAPTURES + 1)]
    largest = capture(kind="html", body="x" * MAX_CAPTURE_BODY_CHARS)
    oversize = capture(body="x" * (MAX_CAPTURE_BODY_CHARS + 1))

    # Act
    accepted = read_sync_submit_params(submit(captures=at_cap))
    largest_read = read_sync_submit_params(submit(captures=[largest]))
    empty = error_data(read_sync_submit_params, submit(captures=[]))
    too_many = error_data(read_sync_submit_params, submit(captures=over_cap))
    too_large = error_data(read_sync_submit_params, submit(captures=[oversize]))

    # Assert
    assert len(accepted.captures) == MAX_CAPTURES
    assert len(largest_read.captures[0].body) == MAX_CAPTURE_BODY_CHARS
    assert empty == {"param": "captures", "reason": "count out of range"}
    assert too_many == {"param": "captures", "reason": "count out of range"}
    assert too_large == {"param": "captures[0].body", "reason": "too_large"}


def test_text_cap_reason_too_large() -> None:
    """Text at the cap is accepted; one character more is -32602 ``too_large``."""
    # Arrange
    at_cap = {"source": {"kind": "text", "text": "x" * MAX_RECEIPT_TEXT_CHARS}}
    over = {"source": {"kind": "text", "text": "x" * (MAX_RECEIPT_TEXT_CHARS + 1)}}

    # Act
    accepted = read_receipt_import_params(at_cap)
    refused = error_data(read_receipt_import_params, over)

    # Assert
    assert accepted.kind == "text"
    assert accepted.text is not None and len(accepted.text) == MAX_RECEIPT_TEXT_CHARS
    assert accepted.pdf is None
    assert refused == {"param": "source.text", "reason": "too_large"}


def test_pdf_encoded_cap_checked_before_decoding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Base64 text above the encoded cap is ``too_large`` without a decode call."""
    # Arrange
    decoded: list[str] = []

    def spy(data: str) -> bytes:
        """Record a decode call."""
        decoded.append(data)
        return b""

    monkeypatch.setattr(payloads, "decode_base64", spy)
    params = {
        "source": {"kind": "pdf_base64", "data": "A" * (MAX_PDF_ENCODED_CHARS + 1)}
    }

    # Act
    refused = error_data(read_receipt_import_params, params)

    # Assert
    assert refused == {"param": "source.data", "reason": "too_large"}
    assert decoded == []


def test_pdf_decoded_cap_and_non_strict_base64() -> None:
    """Valid base64 is decoded; non-strict text and an oversize decode are -32602."""
    # Arrange
    valid = base64.b64encode(b"%PDF-1.4 synthetic").decode("ascii")
    oversize = base64.b64encode(b"\0" * (MAX_PDF_BYTES + 1)).decode("ascii")
    cases = {
        "whitespace": "JVBE Rg==",
        "bad padding": "JVBERg",
        "bad alphabet": "JVBE*g==",
    }

    # Act
    accepted = read_receipt_import_params(
        {"source": {"kind": "pdf_base64", "data": valid}}
    )
    refused = {
        name: error_data(
            read_receipt_import_params,
            {"source": {"kind": "pdf_base64", "data": data}},
        )
        for name, data in cases.items()
    }
    too_large = error_data(
        read_receipt_import_params, {"source": {"kind": "pdf_base64", "data": oversize}}
    )

    # Assert
    assert accepted.kind == "pdf_base64"
    assert accepted.pdf == b"%PDF-1.4 synthetic"
    assert accepted.text is None
    assert all(
        data == {"param": "source.data", "reason": "must be strict base64"}
        for data in refused.values()
    )
    assert too_large == {"param": "source.data", "reason": "too_large"}


@pytest.mark.parametrize(
    ("username", "password", "param"),
    [
        ("", "synthetic-password", "username"),
        ("u" * 257, "synthetic-password", "username"),
        ("synthetic-user", "", "password"),
        ("synthetic-user", "p" * 1025, "password"),
    ],
)
def test_set_login_length_bounds(username: str, password: str, param: str) -> None:
    """A user name outside 1..256 or a password outside 1..1024 characters is -32602."""
    # Arrange
    params = {"retailer": "target", "username": username, "password": password}
    longest = {"retailer": "walmart", "username": "u" * 256, "password": "p" * 1024}

    # Act
    refused = error_data(read_set_login_params, params)
    accepted = read_set_login_params(longest)

    # Assert
    assert refused == {"param": param, "reason": "length out of range"}
    assert (accepted.retailer, len(accepted.username), len(accepted.password)) == (
        "walmart",
        256,
        1024,
    )


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("2026/01/15", "must match YYYY-MM-DD"),
        ("26-01-15", "must match YYYY-MM-DD"),
        ("2026-02-30", "invalid calendar date"),
    ],
)
def test_purchase_date_format(value: str, reason: str) -> None:
    """``purchase_date`` must be a valid ``YYYY-MM-DD`` date; a valid one is parsed."""
    # Arrange
    text = {"kind": "text", "text": "EXAMPLE MARKET"}

    # Act
    refused = error_data(
        read_receipt_import_params, {"source": text, "purchase_date": value}
    )
    accepted = read_receipt_import_params(
        {"source": text, "purchase_date": "2026-01-15"}
    )
    absent = read_receipt_import_params({"source": text})

    # Assert
    assert refused == {"param": "purchase_date", "reason": reason}
    assert accepted.purchase_date == date(2026, 1, 15)
    assert absent.purchase_date is None


@pytest.mark.parametrize(
    ("source", "param"),
    [
        (None, "source"),
        ("text", "source"),
        ({"text": "EXAMPLE MARKET"}, "source.kind"),
        ({"kind": 1, "text": "EXAMPLE MARKET"}, "source.kind"),
        ({"kind": "image", "data": "AAAA"}, "source.kind"),
        ({"kind": "text"}, "source.text"),
        ({"kind": "text", "text": 5}, "source.text"),
        ({"kind": "pdf_base64"}, "source.data"),
        ({"kind": "pdf_base64", "data": []}, "source.data"),
        ({"kind": "text", "text": "x", "data": "AAAA"}, "source.data"),
    ],
)
def test_receipt_import_params_reject_bad_source_and_kind(
    source: object, param: str
) -> None:
    """Each malformed ``source`` is -32602 whose ``data.param`` starts with ``source``."""
    # Arrange
    params: dict[str, Any] = {} if source is None else {"source": source}

    # Act
    data = error_data(read_receipt_import_params, params)

    # Assert
    assert data["param"] == param
    assert data["param"].startswith("source")


@pytest.mark.parametrize(
    ("merchant", "accepted"),
    [("", False), ("m" * 201, False), ("m", True), ("m" * 200, True), (None, True)],
)
def test_receipt_import_merchant_length_bounds(
    merchant: str | None, accepted: bool
) -> None:
    """``merchant`` of 1 to 200 characters, or absent, is accepted; 0 or 201 is not."""
    # Arrange
    params: dict[str, Any] = {"source": {"kind": "text", "text": "EXAMPLE MARKET"}}
    if merchant is not None:
        params["merchant"] = merchant

    # Act / Assert
    if accepted:
        assert read_receipt_import_params(params).merchant == merchant
    else:
        assert error_data(read_receipt_import_params, params) == {
            "param": "merchant",
            "reason": "length out of range",
        }


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"retailer": "target"}, None),
        ({"retailer": "walmart"}, None),
        ({"retailer": "example-retailer"}, "unknown retailer"),
        ({}, "missing required param"),
        ({"retailer": 1}, "must be a string"),
    ],
)
def test_retailer_param_accepts_known_and_rejects_unknown(
    params: dict[str, Any], expected: str | None
) -> None:
    """``target`` and ``walmart`` are read; anything else is -32602 on ``retailer``."""
    # Arrange / Act / Assert
    if expected is None:
        assert read_retailer_param(params) == params["retailer"]
    else:
        assert error_data(read_retailer_param, params) == {
            "param": "retailer",
            "reason": expected,
        }
