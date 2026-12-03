"""Tests for ``quicken_helper.controllers.conversion_pipeline``.

Every file read or write goes through a monkeypatched seam: the ``open_for_read``
functions of ``qif_loader`` and ``qfx_to_txns``, or the writer functions of
``io_service`` and ``qif_writer``. Input text is inline and paths are relative,
so no file is read or written.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from quicken_helper.controllers import conversion_pipeline as cp, io_service, qif_loader
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.legacy import qfx_to_txns, qif_writer
from quicken_helper.utilities.progress import CancellationToken

type Call = tuple[str, tuple[object, ...], dict[str, object]]

IN_PATH = Path("in") / "bank.qif"
OUT_PATH = Path("out") / "bank.csv"

# An account header block followed by two bank entries; the parser matches
# transactions only inside account-headed registers.
TWO_ENTRY_QIF = (
    "!Account\nNChecking\nTBank\n^\n!Type:Bank\n"
    "D01/01/2024\nT-1.00\nPShop 1\n^\n"
    "D01/02/2024\nT-2.00\nPShop 2\n^\n"
)
# Two STMTTRN blocks for the SGML fallback of parse_qfx.
TWO_BLOCK_QFX = (
    "<OFX>\n<STMTTRN>\n<TRNAMT>-20.00\n<NAME>ACME INC\n<DTPOSTED>20250115\n"
    "</STMTTRN>\n<STMTTRN>\n<TRNAMT>5.00\n<NAME>Refund\n<DTPOSTED>20250116\n"
    "</STMTTRN>\n</OFX>\n"
)

ALLOWED_VALUES: dict[str, tuple[str, ...]] = {
    "output_format": ("csv", "qif"),
    "csv_profile": ("default", "quicken-windows", "quicken-mac"),
    "payee_match_mode": (
        "contains",
        "exact",
        "startswith",
        "endswith",
        "glob",
        "regex",
    ),
    "payee_combine": ("any", "all"),
}
INVALID_VALUES = {
    "output_format": "xml",
    "csv_profile": "excel",
    "payee_match_mode": "fuzzy",
    "payee_combine": "none",
}


def make_request(**options: Any) -> cp.ConversionRequest:
    """Return a request over ``IN_PATH`` and ``OUT_PATH`` with the given options.

    ``options`` is a ``dict[str, Any]`` keyword mapping: it models untyped JSON
    input, so a value outside a ``Literal`` field type can reach the request.
    """
    return cp.ConversionRequest(input_path=IN_PATH, output_path=OUT_PATH, **options)


def install_qif_text(
    monkeypatch: pytest.MonkeyPatch, text: str, paths: list[object]
) -> None:
    """Patch ``qif_loader.open_for_read`` to serve ``text`` and record each ``path=``."""

    def fake_open_for_read(
        path: Path, binary: bool = False, **kwargs: object
    ) -> io.StringIO:
        """Record the path and return a new stream of ``text`` (the loader reads twice)."""
        paths.append(path)
        return io.StringIO(text)

    monkeypatch.setattr(qif_loader, "open_for_read", fake_open_for_read)


# Each allowed value of each validated field, as (field, value) pairs.
ALLOWED_CASES = [
    (field, value) for field, values in ALLOWED_VALUES.items() for value in values
]


@pytest.mark.parametrize(("field", "value"), ALLOWED_CASES)
def test_request_accepts_allowed_value(field: str, value: str) -> None:
    """A request accepts each allowed value of the four validated fields."""
    # Arrange
    options: dict[str, Any] = {field: value}
    # Act
    request = make_request(**options)
    # Assert
    assert getattr(request, field) == value


@pytest.mark.parametrize(("field", "value"), list(INVALID_VALUES.items()))
def test_request_rejects_value_outside_set(field: str, value: str) -> None:
    """A value outside a field's set raises ValueError naming the field and the repr."""
    # Arrange: the mapping models untyped JSON input reaching a Literal field.
    options: dict[str, Any] = {field: value}
    # Act
    with pytest.raises(ValueError) as caught:
        make_request(**options)
    # Assert
    assert field in str(caught.value)
    assert repr(value) in str(caught.value)


def test_request_defaults() -> None:
    """The defaults equal those of the API surface."""
    # Arrange / Act
    request = make_request()
    # Assert
    assert (request.output_format, request.csv_profile, request.explode_splits) == (
        "csv",
        "default",
        False,
    )
    assert (request.date_from, request.date_to, request.payee_queries) == ("", "", ())
    assert (request.payee_match_mode, request.payee_case_sensitive) == (
        "contains",
        False,
    )
    assert (request.payee_combine, request.encoding) == ("any", "utf-8")


@pytest.mark.parametrize("name", ["bank.qfx", "BANK.OFX"])
def test_loader_parses_qfx_and_ofx_suffixes(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """A .qfx or .OFX path is parsed by parse_qfx with OFX statistics."""
    # Arrange: an ofxparse stub without OfxParser forces the SGML fallback.
    monkeypatch.setitem(sys.modules, "ofxparse", ModuleType("ofxparse"))
    paths: list[object] = []

    def fake_open_for_read(
        path: Path, binary: bool = False, **kwargs: object
    ) -> io.StringIO:
        """Record the path and return a new stream of the QFX text."""
        paths.append(path)
        return io.StringIO(TWO_BLOCK_QFX)

    monkeypatch.setattr(qfx_to_txns, "open_for_read", fake_open_for_read)
    path = Path("in") / name
    expected = qfx_to_txns.parse_qfx(path)
    # Act
    records, stats = cp.load_conversion_transactions(path, "utf-8", None)
    # Assert
    assert records == expected
    assert len(records) == 2
    assert stats == ParseStats(
        lines_read=0, transactions_parsed=2, transactions_skipped=0
    )
    assert paths
    assert all(recorded == path for recorded in paths)


@pytest.mark.parametrize("name", ["bank.qif", "bank.txt"])
def test_loader_reads_qif_records(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """Any other suffix loads through the QIF loader as string-keyed to_dict copies."""
    # Arrange
    paths: list[object] = []
    install_qif_text(monkeypatch, TWO_ENTRY_QIF, paths)
    path = Path("in") / name
    transactions, _ = qif_loader.load_transactions_with_stats(path)
    # The expected records are the string-keyed to_dict copies, in order.
    expected = [{str(k): v for k, v in t.to_dict().items()} for t in transactions]
    # Act
    records, stats = cp.load_conversion_transactions(path, "utf-8", None)
    # Assert
    assert records == expected
    assert stats.transactions_parsed == 2
    assert paths
    assert all(recorded == path for recorded in paths)


def test_loader_forwards_encoding_and_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """The QIF branch passes the path, the encoding, and the same token, and no reporter."""
    # Arrange
    calls: list[tuple[Path, str, dict[str, object]]] = []
    token = CancellationToken()

    def recorder(
        path: Path, encoding: str = "utf-8", **kwargs: object
    ) -> tuple[list[Any], ParseStats]:
        """Record the call and return no transactions."""
        calls.append((path, encoding, kwargs))
        return [], ParseStats()

    monkeypatch.setattr(qif_loader, "load_transactions_with_stats", recorder)
    # Act
    cp.load_conversion_transactions(IN_PATH, "latin-1", token)
    # Assert
    assert calls == [(IN_PATH, "latin-1", {"cancellation": token})]
    assert calls[0][2]["cancellation"] is token


def test_loader_parse_error_returns_empty_list_and_stats_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A read error in the QIF loader yields no records and one stats error."""

    # Arrange
    def failing_open_for_read(
        path: Path, binary: bool = False, **kwargs: object
    ) -> io.StringIO:
        """Raise the read error the loader converts into a stats error."""
        raise ValueError("broken")

    monkeypatch.setattr(qif_loader, "open_for_read", failing_open_for_read)
    # Act
    records, stats = cp.load_conversion_transactions(IN_PATH, "utf-8", None)
    # Assert
    assert records == []
    assert stats.errors == ["Parse error: broken"]


# Writer dispatch cases: id, request options, and the expected (name, kwargs).
WRITER_CASES: list[tuple[str, dict[str, Any], tuple[str, dict[str, object]]]] = [
    ("qif-flat", {"output_format": "qif"}, ("write_qif", {})),
    (
        "qif-exploded",
        {"output_format": "qif", "explode_splits": True},
        ("write_qif", {}),
    ),
    (
        "qif-windows",
        {"output_format": "qif", "csv_profile": "quicken-windows"},
        ("write_qif", {}),
    ),
    (
        "qif-mac",
        {"output_format": "qif", "csv_profile": "quicken-mac"},
        ("write_qif", {}),
    ),
    (
        "windows",
        {"csv_profile": "quicken-windows"},
        ("write_csv", {"profile": "quicken-windows"}),
    ),
    (
        "windows-exploded",
        {"csv_profile": "quicken-windows", "explode_splits": True},
        ("write_csv", {"profile": "quicken-windows"}),
    ),
    ("mac", {"csv_profile": "quicken-mac"}, ("write_csv", {"profile": "quicken-mac"})),
    (
        "mac-exploded",
        {"csv_profile": "quicken-mac", "explode_splits": True},
        ("write_csv", {"profile": "quicken-mac"}),
    ),
    ("default-exploded", {"explode_splits": True}, ("write_csv_exploded", {})),
    ("default-flat", {}, ("write_csv_flat", {})),
]


# Split each writer case into its parameters and its id.
@pytest.mark.parametrize(
    ("options", "expected"),
    [(options, expected) for _, options, expected in WRITER_CASES],
    ids=[case_id for case_id, _, _ in WRITER_CASES],
)
def test_writer_dispatch(
    monkeypatch: pytest.MonkeyPatch,
    options: dict[str, Any],
    expected: tuple[str, dict[str, object]],
) -> None:
    """Each request selects exactly one writer call with the ConvertTab arguments."""
    # Arrange
    calls: list[Call] = []

    def make_recorder(name: str) -> Any:
        """Return a writer stand-in that records ``(name, args, kwargs)``."""

        def record(*args: object, **kwargs: object) -> None:
            """Record the call."""
            calls.append((name, args, kwargs))

        return record

    # Replace all four writers so any extra or wrong call is recorded.
    for module, name in (
        (io_service, "write_qif"),
        (io_service, "write_csv"),
        (qif_writer, "write_csv_exploded"),
        (qif_writer, "write_csv_flat"),
    ):
        monkeypatch.setattr(module, name, make_recorder(name))
    records: list[dict[str, Any]] = [{"payee": "Shop"}]
    request = make_request(**options)
    # Act
    cp.write_conversion_output(records, request)
    # Assert
    name, kwargs = expected
    assert calls == [(name, (records, request.output_path), kwargs)]
    assert calls[0][1][0] is records
