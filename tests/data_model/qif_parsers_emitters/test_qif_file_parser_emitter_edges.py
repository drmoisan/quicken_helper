"""Edge-case tests for ``QifFileParserEmitter.parse`` driven by in-memory QIF text.

Covers empty input, a malformed ``!Account`` group, an account entry that cannot be
converted, an account group with an empty transaction body, and an account list
section. The module logger ``log`` is replaced with a recording stub through
``monkeypatch`` so that logging calls can be asserted. Investment security fields
are asserted in ``test_qif_file_parser_emitter_transactions.py``, where the parser
stores them on ``QTransaction.security`` as a ``QSecurity``.
"""

from __future__ import annotations

import pytest

from quicken_helper.data_model.q_wrapper import QAccount
from quicken_helper.data_model.qif_parsers_emitters import (
    qif_file_parser_emitter as parser_module,
)
from quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter import (
    QifFileParserEmitter,
)


class RecordingLog:
    """Logger stub that records each call by level.

    Replaces the module-level ``log`` of the parser module for one test. It writes
    nothing and only appends ``(level, message)`` tuples to ``calls``.
    """

    def __init__(self) -> None:
        """Start with no recorded calls."""
        self.calls: list[tuple[str, str]] = []

    def debug(self, msg: str, *args: object, **kwargs: object) -> None:
        """Record a debug call.

        Args:
            msg: Log message.
            *args: Formatting arguments (ignored).
            **kwargs: Logging keyword arguments (ignored).
        """
        self.calls.append(("debug", msg))

    def warning(self, msg: str, *args: object, **kwargs: object) -> None:
        """Record a warning call.

        Args:
            msg: Log message.
            *args: Formatting arguments (ignored).
            **kwargs: Logging keyword arguments (ignored).
        """
        self.calls.append(("warning", msg))

    def exception(self, msg: str, *args: object, **kwargs: object) -> None:
        """Record an exception call.

        Args:
            msg: Log message.
            *args: Formatting arguments (ignored).
            **kwargs: Logging keyword arguments (ignored).
        """
        self.calls.append(("exception", msg))

    def levels(self) -> list[str]:
        """Return the recorded levels in call order.

        Returns:
            list[str]: One level name per recorded call.
        """
        return [level for level, _ in self.calls]


@pytest.fixture
def recording_log(monkeypatch: pytest.MonkeyPatch) -> RecordingLog:
    """Replace the parser module logger with a ``RecordingLog`` for one test.

    Args:
        monkeypatch: Pytest fixture that restores the logger afterwards.

    Returns:
        RecordingLog: The installed stub.
    """
    stub = RecordingLog()
    monkeypatch.setattr(parser_module, "log", stub)
    return stub


def test_parse_empty_input_yields_empty_file() -> None:
    """Empty text parses to a file with no accounts, tags, categories, or transactions."""
    # Arrange
    parser = QifFileParserEmitter()

    # Act
    result = parser.parse("")

    # Assert
    assert result.accounts == []
    assert result.tags == []
    assert result.categories == []
    assert result.transactions == []
    assert result.emitter is parser


def test_parse_malformed_account_group_raises_value_error() -> None:
    """An ``!Account`` group whose account block is blank raises ``ValueError``."""
    # Arrange
    text = "!Account\n \n \n^\n!Type:Bank\nD1/2'25\nT-1.00\n^\n"

    # Act / Assert
    with pytest.raises(ValueError, match="Malformed QIF"):
        QifFileParserEmitter().parse(text)


def test_parse_unparseable_account_is_skipped(recording_log: RecordingLog) -> None:
    """An account that cannot be converted is logged and its group is skipped."""
    # Arrange
    text = (
        "!Account\nNChecking\nLnot-a-number\n^\n!Type:Bank\n"
        "D1/2'25\nT-1.00\nPStore\nLFood\n^\n"
    )

    # Act
    result = QifFileParserEmitter().parse(text)

    # Assert
    assert result.transactions == []
    assert recording_log.levels() == ["exception"]
    assert "Error constructing IAccount" in recording_log.calls[0][1]


def test_parse_empty_group_body_logs_debug(recording_log: RecordingLog) -> None:
    """An account group with an empty body is logged at debug level and yields no transaction."""
    # Arrange
    text = (
        "!Account\nNChecking\nTBank\n^\n!Type:Bank\n"
        "!Account\nNSavings\nTBank\n^\n!Type:Bank\n"
        "D1/2'25\nT-5.00\nPStore\nLFood\n^\n"
    )

    # Act
    result = QifFileParserEmitter().parse(text)

    # Assert
    assert recording_log.levels() == ["debug"]
    assert "Empty group body" in recording_log.calls[0][1]
    assert len(result.transactions) == 1
    assert result.transactions[0].account == QAccount(name="Savings", type="Bank")
    assert result.transactions[0].payee == "Store"


def test_parse_account_section_builds_accounts(recording_log: RecordingLog) -> None:
    """An account list section yields one account per valid entry; a bad entry is dropped."""
    # Arrange
    text = (
        "!Account\nNChecking\nTBank\nDMain\n^\n"
        "NSavings\nTBank\n^\n"
        "NBroken\nTBank\nLnot-a-number\n^\n"
    )

    # Act
    result = QifFileParserEmitter().parse(text)

    # Assert
    # Reduce each parsed account to its identifying fields for one comparison.
    summary = [(a.name, a.type, a.description) for a in result.accounts]
    assert summary == [("Checking", "Bank", "Main"), ("Savings", "Bank", "")]
    assert recording_log.levels() == ["exception"]
