"""Tests for ``write_qif`` and ``legacy_write`` in ``quicken_helper.legacy.qif_writer``.

``open`` is replaced on the ``qif_writer`` module through ``monkeypatch`` with a
function that returns a non-closing ``io.StringIO``, so no file is created. Every
``write_qif`` call passes ``ensure_parent=False``, because the default creates the
parent directory on the real file system.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from quicken_helper.legacy import qif_writer


class KeptOpenStringIO(io.StringIO):
    """``StringIO`` whose ``close`` is a no-op, so the text stays readable after ``with``."""

    def close(self) -> None:
        """Keep the buffer open."""


class OpenRecorder:
    """Stand-in for the built-in ``open`` used by ``qif_writer``.

    Each call records ``(path, mode, kwargs)`` and returns one shared buffer.

    Attributes:
        buffer: The in-memory stream returned by every call.
        calls: Recorded call arguments, in call order.
    """

    def __init__(self) -> None:
        """Start with an empty buffer and no calls."""
        self.buffer = KeptOpenStringIO()
        self.calls: list[tuple[object, str, dict[str, object]]] = []

    def __call__(self, path: object, mode: str, **kwargs: object) -> io.StringIO:
        """Record the call and return the shared buffer.

        Args:
            path: Requested path.
            mode: Requested mode.
            **kwargs: Remaining ``open`` options.

        Returns:
            io.StringIO: The shared buffer.
        """
        self.calls.append((path, mode, kwargs))
        return self.buffer


@pytest.fixture
def opener(monkeypatch: pytest.MonkeyPatch) -> OpenRecorder:
    """Install an ``OpenRecorder`` as ``open`` on the ``qif_writer`` module.

    Args:
        monkeypatch: Pytest fixture that removes the module attribute afterwards.

    Returns:
        OpenRecorder: The installed recorder.
    """
    recorder = OpenRecorder()
    monkeypatch.setattr(qif_writer, "open", recorder, raising=False)
    return recorder


@dataclass
class DataclassRecord:
    """Dataclass record normalized with ``dataclasses.asdict``."""

    date: str
    amount: str


class ToDictRecord:
    """Record exposing ``to_dict``."""

    def to_dict(self) -> dict[str, Any]:
        """Return the record fields.

        Returns:
            dict[str, Any]: A record with a payee and an amount.
        """
        return {"payee": "Cafe", "amount": "-3.00"}


class FailingIterable:
    """Truthy address value whose iteration raises."""

    def __iter__(self) -> FailingIterable:
        """Raise to simulate an unreadable address sequence.

        Raises:
            RuntimeError: Always.
        """
        raise RuntimeError("address unavailable")


def test_write_qif_serializes_to_dict_and_dataclass_records(
    opener: OpenRecorder,
) -> None:
    """Dict, ``to_dict``, and dataclass records are each written as one QIF record."""
    # Arrange
    records: list[object] = [
        {"date": "01/02/2025", "amount": "-1.00"},
        ToDictRecord(),
        DataclassRecord(date="01/03/2025", amount="2.50"),
    ]

    # Act
    written = qif_writer.write_qif(Path("out.qif"), records, ensure_parent=False)

    # Assert
    assert written == 3
    assert opener.buffer.getvalue() == (
        "!Type:Bank\nD01/02/2025\nT-1.00\n^\n"
        "T-3.00\nPCafe\n^\n"
        "D01/03/2025\nT2.50\n^\n"
    )


def test_write_qif_rejects_unsupported_record(opener: OpenRecorder) -> None:
    """A record that is not a dict, dataclass, or ``to_dict`` object raises ``TypeError``."""
    # Arrange
    records: list[object] = [42]

    # Act / Assert
    with pytest.raises(TypeError, match="Unsupported transaction record type: int"):
        qif_writer.write_qif(Path("out.qif"), records, ensure_parent=False)
    assert opener.buffer.getvalue() == ""


def test_write_qif_without_ensure_parent(opener: OpenRecorder) -> None:
    """With ``ensure_parent=False`` the file is opened once in text mode with the given options."""
    # Arrange
    records: list[object] = []

    # Act
    written = qif_writer.write_qif(
        "out.qif", records, newline="\r\n", encoding="cp1252", ensure_parent=False
    )

    # Assert
    assert written == 0
    assert opener.calls == [
        (Path("out.qif"), "w", {"newline": "\r\n", "encoding": "cp1252"})
    ]


FULL_RECORD: dict[str, Any] = {
    "date": "01/02/2025",
    "amount": "-10.00",
    "payee": "Broker",
    "memo": "line one\nline two",
    "category": "Invest",
    "checknum": "101",
    "cleared": "X",
    "action": "Buy",
    "security": "ACME",
    "quantity": 0,
    "price": "5.00",
    "commission": "1.00",
    "splits": [
        {"category": "Fees", "memo": "fee", "amount": "-1.00"},
        {"category": "", "memo": "", "amount": ""},
    ],
}
FULL_TEXT = (
    "!Type:Invst\nD01/02/2025\nT-10.00\nPBroker\nMline one\nMline two\nLInvest\n"
    "N101\nCX\nNBuy\nYACME\nQ0\nI5.00\nO1.00\nSFees\nEfee\n$-1.00\n^\n"
)


@pytest.mark.parametrize(
    ("state", "record", "expected_text", "expected_state"),
    [
        ((None, None), {}, "!Type:Bank\n^\n", (None, "Bank")),
        (
            (None, None),
            {"account": " Checking ", "type": "Bank"},
            "!Account\nNChecking\nTBank\n^\n!Type:Bank\n^\n",
            ("Checking", "Bank"),
        ),
        (
            ("Checking", "Bank"),
            {"account": "Checking", "date": "01/02/2025", "amount": ""},
            "D01/02/2025\n^\n",
            ("Checking", "Bank"),
        ),
        (
            ("Brokerage", "Bank"),
            {**FULL_RECORD, "account": "Brokerage", "type": "Invst"},
            FULL_TEXT,
            ("Brokerage", "Invst"),
        ),
    ],
    ids=["defaults", "account-switch", "same-account", "all-fields"],
)
def test_legacy_write_emits_field_branches(
    state: tuple[str | None, str | None],
    record: dict[str, Any],
    expected_text: str,
    expected_state: tuple[str | None, str | None],
) -> None:
    """Each present field emits its tag line; headers appear only when account or type changes."""
    # Arrange
    out = io.StringIO()

    # Act
    new_state = qif_writer.legacy_write(state[0], state[1], out, record)

    # Assert
    assert out.getvalue() == expected_text
    assert new_state == expected_state


@pytest.mark.parametrize(
    ("address", "expected_lines"),
    [
        ("1 Main St\n\nSpringfield", "A1 Main St\nASpringfield\n"),
        (["1 Main St", 42], "A1 Main St\nA42\n"),
        (FailingIterable(), ""),
        ([], ""),
    ],
    ids=["text", "sequence", "failing-iterable", "empty-sequence"],
)
def test_legacy_write_address_sequence(address: object, expected_lines: str) -> None:
    """Address text is split on lines, a sequence is written per item, and a failing iterable writes nothing."""
    # Arrange
    out = io.StringIO()

    # Act
    qif_writer.legacy_write(None, "Bank", out, {"address": address})

    # Assert
    assert out.getvalue() == f"{expected_lines}^\n"
