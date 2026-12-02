from __future__ import annotations

import io
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from types import ModuleType

import pytest

import quicken_helper.legacy.qfx_to_txns as qfx
from quicken_helper.legacy.qfx_to_txns import (
    _to_date,  # type: ignore[reportPrivateUsage]
    _tx,  # type: ignore[reportPrivateUsage]
)

OpenRecord = tuple[bool, object, object]


def _make_fake_open_for_read(
    text: str, calls: list[OpenRecord]
) -> Callable[..., io.StringIO | io.BytesIO]:
    """Build a recording stand-in for ``qfx.open_for_read``.

    Args:
        text: The file content the fake serves; text mode returns it as
            ``io.StringIO`` and binary mode returns its UTF-8 bytes as ``io.BytesIO``.
        calls: List that receives one ``(binary, encoding, errors)`` record per call.

    Returns:
        A callable with the ``open_for_read`` call shape that opens no real file.
    """

    def fake_open_for_read(
        path: Path, binary: bool = False, **kwargs: object
    ) -> io.StringIO | io.BytesIO:
        """Record the open arguments and return an in-memory stream."""
        calls.append((binary, kwargs.get("encoding"), kwargs.get("errors")))
        # Binary callers (the ofxparse branch) get bytes; text callers get str.
        if binary:
            return io.BytesIO(text.encode("utf-8"))
        return io.StringIO(text)

    return fake_open_for_read


class _FailingParser:
    """Stand-in for ``ofxparse.OfxParser`` whose parse always raises.

    Installing it forces ``parse_qfx`` into its SGML fallback scan, so the
    fallback branch runs deterministically whether or not ofxparse is installed.
    """

    @staticmethod
    def parse(f: object) -> None:
        """Raise to simulate an ofxparse failure.

        Args:
            f: The binary file object passed by ``parse_qfx`` (unused).

        Raises:
            RuntimeError: Always.
        """
        raise RuntimeError("boom")


# ------------------------------- _to_date -------------------------------------


def test__to_date_parses_plain_time_and_tz() -> None:
    """_to_date: parses OFX/QFX date formats like YYYYMMDD, YYYYMMDDThhmmss,
    and strips timezone brackets, returning 'mm/dd/YYYY' or '' if invalid."""
    assert _to_date("20250115") == "01/15/2025"
    assert _to_date("20250115T120000") == "01/15/2025"
    assert _to_date("20250115[0:GMT]") == "01/15/2025"


def test__to_date_returns_empty_on_invalid() -> None:
    """_to_date: invalid/partial inputs return empty string (defensive)."""
    assert _to_date("") == ""
    assert _to_date("2025") == ""  # too short
    assert _to_date("20251340") == ""  # impossible month/day


# --------------------------------- _tx ----------------------------------------


def test__tx_formats_amount_and_schema_defaults() -> None:
    """_tx: returns a dict in the expected schema with 2-decimal amount,
    empty strings for optional text fields, and an empty splits list."""
    t = _tx(-12.3, payee=" ACME ", memo=" Memo ", date="01/02/2025", checknum=" 99 ")
    assert t == {
        "date": "01/02/2025",
        "payee": " ACME ",  # _tx does not strip; caller is responsible
        "amount": "-12.30",
        "category": "",
        "memo": " Memo ",
        "account": "",
        "checknum": " 99 ",
        "splits": [],
    }


# ------------------------------- parse_qfx ------------------------------------


def test_parse_qfx_uses_ofxparse_when_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """parse_qfx: when 'ofxparse' is importable, it uses OfxParser.parse(...)
    and maps transactions -> dicts via _tx. We install a fake ofxparse module
    that returns a minimal object graph with accounts/statement/transactions."""

    # Prepare a fake 'ofxparse' module
    class FakeTxn:
        def __init__(
            self,
            amount: float,
            payee: str,
            memo: str,
            date: datetime,
            checknum: str = "",
        ) -> None:
            self.amount = amount
            self.payee = payee
            self.memo = memo
            self.date = date
            self.checknum = checknum

    class FakeStatement:
        def __init__(self, transactions: list[FakeTxn]) -> None:
            self.transactions = transactions

    class FakeAccount:
        def __init__(self, txns: list[FakeTxn]) -> None:
            self.statement = FakeStatement(txns)

    class FakeOfx:
        def __init__(self, accounts: list[FakeAccount]) -> None:
            self.accounts = accounts

    class FakeParser:
        @staticmethod
        def parse(f: object) -> FakeOfx:  # file-like; content not needed
            txns = [
                FakeTxn(
                    amount=12.34,
                    payee="Alpha",
                    memo="A",
                    date=datetime(2025, 1, 15),
                    checknum="101",
                ),
                FakeTxn(
                    amount=-56.78,
                    payee="",
                    memo="Beta Memo",
                    date=datetime(2025, 1, 16),
                ),
            ]
            return FakeOfx([FakeAccount(txns)])

    fake_mod = ModuleType("ofxparse")
    fake_mod.OfxParser = FakeParser  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ofxparse", fake_mod)

    # Serve any file contents in memory (parser ignores them)
    calls: list[OpenRecord] = []
    monkeypatch.setattr(qfx, "open_for_read", _make_fake_open_for_read("dummy", calls))

    out = qfx.parse_qfx(Path("sample.qfx"))
    assert calls == [(False, "utf-8", "ignore"), (True, None, None)]
    assert len(out) == 2
    # Txn 0
    assert out[0]["amount"] == "12.34"
    assert out[0]["payee"] == "Alpha"  # payee preferred over memo
    assert out[0]["memo"] == "A"
    assert out[0]["date"] == "01/15/2025"  # from datetime -> YYYYMMDD -> _to_date
    assert out[0]["checknum"] == "101"
    assert out[0]["splits"] == []
    # Txn 1
    assert out[1]["amount"] == "-56.78"
    assert out[1]["payee"] == "Beta Memo"  # payee fallback to memo when payee is empty
    assert out[1]["memo"] == "Beta Memo"
    assert out[1]["date"] == "01/16/2025"
    assert out[1]["checknum"] == ""


def test_parse_qfx_fallback_scans_stmttrn_blocks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """parse_qfx (fallback): when ofxparse fails, scans <STMTTRN>...</STMTTRN>
    blocks and extracts TRNAMT/NAME/MEMO/DTPOSTED/CHECKNUM into _tx schema.
    Values like '1,234.56' are normalized, and dates are converted via _to_date."""

    # Force the function into the fallback path by providing an ofxparse with a failing parse
    class FailingParser:
        @staticmethod
        def parse(f: object) -> None:
            raise RuntimeError("boom")

    failing_mod = ModuleType("ofxparse")
    failing_mod.OfxParser = FailingParser  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ofxparse", failing_mod)

    # Craft minimal QFX/OFX text with two STMTTRN blocks (uppercase tags)
    qfx_text = """\
<OFX>
  <BANKMSGSRSV1>
    <STMTTRN>
      <TRNAMT>-20.00
      <NAME>ACME INC
      <MEMO>Payment
      <DTPOSTED>20250115[0:GMT]
      <CHECKNUM>123
    </STMTTRN>
    <STMTTRN>
      <TRNAMT>1,234.56
      <MEMO>Memo only
      <DTPOSTED>20250116T120000
    </STMTTRN>
  </BANKMSGSRSV1>
</OFX>
"""
    calls: list[OpenRecord] = []
    monkeypatch.setattr(qfx, "open_for_read", _make_fake_open_for_read(qfx_text, calls))

    out = qfx.parse_qfx(Path("fallback.qfx"))
    assert calls == [(False, "utf-8", "ignore"), (True, None, None)]
    assert len(out) == 2

    # First block
    t0 = out[0]
    assert t0["amount"] == "-20.00"
    assert t0["payee"] == "ACME INC"  # name used when present
    assert t0["memo"] == "Payment"
    assert t0["date"] == "01/15/2025"  # _to_date applied
    assert t0["checknum"] == "123"

    # Second block (no NAME)
    t1 = out[1]
    assert t1["amount"] == "1234.56"  # comma removed before float->format
    assert t1["payee"] == "Memo only"  # payee falls back to memo
    assert t1["memo"] == "Memo only"
    assert t1["date"] == "01/16/2025"
    assert t1["checknum"] == ""  # missing → empty


def test_parse_qfx_returns_empty_list_for_empty_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """parse_qfx (fallback): empty file text yields no transactions."""
    failing_mod = ModuleType("ofxparse")
    monkeypatch.setitem(sys.modules, "ofxparse", failing_mod)
    monkeypatch.setattr(failing_mod, "OfxParser", _FailingParser, raising=False)
    calls: list[OpenRecord] = []
    monkeypatch.setattr(qfx, "open_for_read", _make_fake_open_for_read("", calls))

    out = qfx.parse_qfx(Path("empty.qfx"))

    assert out == []
    assert calls[0] == (False, "utf-8", "ignore")


def test_parse_qfx_returns_empty_list_for_unterminated_stmttrn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """parse_qfx (fallback): a <STMTTRN> block with no closing tag is malformed
    input and yields no transactions."""
    failing_mod = ModuleType("ofxparse")
    monkeypatch.setitem(sys.modules, "ofxparse", failing_mod)
    monkeypatch.setattr(failing_mod, "OfxParser", _FailingParser, raising=False)
    text = "<OFX>\n<STMTTRN>\n<TRNAMT>-5.00\n<NAME>Open block\n</OFX>\n"
    calls: list[OpenRecord] = []
    monkeypatch.setattr(qfx, "open_for_read", _make_fake_open_for_read(text, calls))

    out = qfx.parse_qfx(Path("unterminated.qfx"))

    assert out == []


def test_parse_qfx_non_numeric_trnamt_yields_zero_amount(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """parse_qfx (fallback): a non-numeric TRNAMT is malformed input; the
    transaction is kept with amount "0.00" and its other fields intact."""
    failing_mod = ModuleType("ofxparse")
    monkeypatch.setitem(sys.modules, "ofxparse", failing_mod)
    monkeypatch.setattr(failing_mod, "OfxParser", _FailingParser, raising=False)
    text = "<STMTTRN>\n<TRNAMT>not-a-number\n<NAME>Shop\n</STMTTRN>\n"
    calls: list[OpenRecord] = []
    monkeypatch.setattr(qfx, "open_for_read", _make_fake_open_for_read(text, calls))

    out = qfx.parse_qfx(Path("bad_amount.qfx"))

    assert len(out) == 1
    assert out[0]["amount"] == "0.00"
    assert out[0]["payee"] == "Shop"


def test_parse_qfx_propagates_file_not_found_from_open_for_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """parse_qfx: a FileNotFoundError from the text read propagates, because the
    text read happens before (outside) the ofxparse try block."""
    failing_mod = ModuleType("ofxparse")
    monkeypatch.setitem(sys.modules, "ofxparse", failing_mod)
    monkeypatch.setattr(failing_mod, "OfxParser", _FailingParser, raising=False)
    calls: list[OpenRecord] = []

    def missing_open_for_read(
        path: Path, binary: bool = False, **kwargs: object
    ) -> io.StringIO:
        """Record the call and raise as a missing file would."""
        calls.append((binary, kwargs.get("encoding"), kwargs.get("errors")))
        raise FileNotFoundError(str(path))

    monkeypatch.setattr(qfx, "open_for_read", missing_open_for_read)

    with pytest.raises(FileNotFoundError):
        qfx.parse_qfx(Path("missing.qfx"))

    assert calls == [(False, "utf-8", "ignore")], "only the text read is attempted"


# ------------------------- parse_qfx missed branches --------------------------


class _AccountsParser:
    """Stand-in for ``ofxparse.OfxParser`` returning a configured account list.

    Attributes:
        accounts: Account objects exposed on the parsed root.
    """

    accounts: list[object] = []

    @classmethod
    def parse(cls, f: object) -> ModuleType:
        """Return a root object whose ``accounts`` attribute is ``cls.accounts``.

        Args:
            f: The binary file object passed by ``parse_qfx`` (unused).

        Returns:
            ModuleType: A namespace object carrying ``accounts``.
        """
        root = ModuleType("ofx_root")
        root.__dict__["accounts"] = cls.accounts
        return root


class _Holder:
    """Plain attribute holder used to build fake account and statement objects."""

    def __init__(self, **attributes: object) -> None:
        """Store the given attributes.

        Args:
            **attributes: Attribute names and values to expose.
        """
        self.__dict__.update(attributes)


def _install_ofxparse(
    monkeypatch: pytest.MonkeyPatch, parser: type | None
) -> list[OpenRecord]:
    """Install a fake ``ofxparse`` module and an in-memory ``open_for_read``.

    Args:
        monkeypatch: Pytest fixture that restores ``sys.modules`` and the module seam.
        parser: Class exposed as ``ofxparse.OfxParser``, or ``None`` to omit it.

    Returns:
        list[OpenRecord]: The open-call records, filled as ``parse_qfx`` runs.
    """
    fake_mod = ModuleType("ofxparse")
    # Expose the parser only when one is given, so the missing-attribute path can run.
    if parser is not None:
        monkeypatch.setattr(fake_mod, "OfxParser", parser, raising=False)
    monkeypatch.setitem(sys.modules, "ofxparse", fake_mod)
    calls: list[OpenRecord] = []
    text = "<STMTTRN><TRNAMT>-5.00<NAME>Shop<DTPOSTED>20250201</STMTTRN>"
    monkeypatch.setattr(qfx, "open_for_read", _make_fake_open_for_read(text, calls))
    return calls


def test_parse_qfx_missing_ofxparser_uses_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An ``ofxparse`` module without ``OfxParser`` sends parsing to the SGML fallback."""
    # Arrange
    calls = _install_ofxparse(monkeypatch, None)

    # Act
    out = qfx.parse_qfx(Path("sample.qfx"))

    # Assert
    assert calls == [(False, "utf-8", "ignore")]
    assert [(t["amount"], t["payee"], t["date"]) for t in out] == [
        ("-5.00", "Shop", "02/01/2025")
    ]


def test_parse_qfx_without_accounts_returns_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A parsed root with no accounts yields an empty list without using the fallback."""
    # Arrange
    monkeypatch.setattr(_AccountsParser, "accounts", [])
    calls = _install_ofxparse(monkeypatch, _AccountsParser)

    # Act
    out = qfx.parse_qfx(Path("sample.qfx"))

    # Assert
    assert calls == [(False, "utf-8", "ignore"), (True, None, None)]
    assert out == []


def test_parse_qfx_skips_accounts_without_transactions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Accounts without a statement or with no transactions are skipped."""
    # Arrange
    txn = _Holder(amount=7.5, payee="Pay", memo="", date=None, checknum=None)
    accounts: list[object] = [
        _Holder(statement=None),
        _Holder(statement=_Holder(transactions=[])),
        _Holder(statement=_Holder(transactions=[txn])),
    ]
    monkeypatch.setattr(_AccountsParser, "accounts", accounts)
    _install_ofxparse(monkeypatch, _AccountsParser)

    # Act
    out = qfx.parse_qfx(Path("sample.qfx"))

    # Assert
    assert [(t["amount"], t["payee"], t["date"], t["checknum"]) for t in out] == [
        ("7.50", "Pay", "", "")
    ]
