"""Tests of ``MatchSession`` internals reached through its public methods.

Covers item coercion at construction (through the module alias ``convert_value``,
which is documented as retained for monkeypatching), the candidate sort key used by
``nonmatch_reason`` for each feature type (through ``compare_txn`` patched on the
``match_session`` module), the skip of already-matched candidates, and index
validation.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.controllers import match_session
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.controllers.transaction_compare import MatchScore
from quicken_helper.data_model.interfaces import ISplit
from quicken_helper.data_model.q_wrapper import QTransaction

TXN_DATE = date(2025, 2, 3)


def make_txn(amount: str = "-5.00", payee: str = "Store") -> QTransaction:
    """Build a transaction dated ``TXN_DATE`` with explicit empty splits.

    Args:
        amount: Amount as text.
        payee: Payee text.

    Returns:
        QTransaction: The transaction.
    """
    splits: list[ISplit] = []
    return QTransaction(
        date=TXN_DATE, amount=Decimal(amount), payee=payee, splits=splits
    )


class DuckTransaction:
    """Object with the attributes ``MatchSession`` checks structurally, but no protocol methods."""

    def __init__(self) -> None:
        """Populate the structurally required attributes."""
        self.account = None
        self.type = None
        self.date = TXN_DATE
        self.action_chk = ""
        self.amount = Decimal("-5.00")
        self.cleared = None
        self.payee = "Duck"


def failing_convert(target_type: object, value: object) -> object:
    """Stand-in for ``convert_value`` that always fails.

    Args:
        target_type: Requested type (unused).
        value: Value to convert (unused).

    Raises:
        TypeError: Always.
    """
    raise TypeError(f"cannot convert {value!r} to {target_type!r}")


def test_session_rejects_unconvertible_item(monkeypatch: pytest.MonkeyPatch) -> None:
    """An item that neither converts nor has the transaction attributes raises ``TypeError``."""
    # Arrange
    monkeypatch.setattr(match_session, "convert_value", failing_convert)

    # Act / Assert
    with pytest.raises(TypeError, match="Expected ITransaction; got object"):
        MatchSession([object()], [])


def test_session_converts_item_through_convert_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A converted value is used when it satisfies the protocol; a raw structural item is kept otherwise."""
    # Arrange
    converted = make_txn(payee="Converted")
    requests: list[object] = []

    def fake_convert(target_type: object, value: object) -> object:
        """Record the request and return ``converted`` for strings only."""
        requests.append(value)
        if isinstance(value, str):
            return converted
        raise TypeError("not convertible")

    monkeypatch.setattr(match_session, "convert_value", fake_convert)
    duck = DuckTransaction()

    # Act
    session = MatchSession(["raw record"], [duck])

    # Assert
    assert session.bank_txns == [converted]
    assert session.excel_txns[0] is duck
    assert requests == ["raw record", duck]


def scripted_compare(
    scores: dict[str, MatchScore],
) -> object:
    """Build a ``compare_txn`` stand-in that returns a scripted score per Excel payee.

    Args:
        scores: Map from Excel transaction payee to the score to return.

    Returns:
        object: A callable with the ``compare_txn`` signature.
    """

    def fake_compare(bank: object, excel: QTransaction) -> MatchScore:
        """Return the scripted score for ``excel.payee``."""
        return scores[excel.payee]

    return fake_compare


def test_nonmatch_reason_orders_by_feature_types(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Text, missing, and non-numeric features sort after numeric ones; the best candidate is reported."""
    # Arrange
    scores = {
        "text-date": MatchScore(50, ["r-text"], {"date_days": "2", "payee_sim": 0.9}),
        "bad-text": MatchScore(50, ["r-bad"], {"date_days": "x", "payee_sim": "bad"}),
        "list-date": MatchScore(50, ["r-list"], {"date_days": [1], "payee_sim": None}),
        "no-date": MatchScore(50, ["r-none"], {"payee_sim": "0.99"}),
        "best": MatchScore(50, ["r-best"], {"date_days": 1, "payee_sim": 0.25}),
    }
    monkeypatch.setattr(match_session, "compare_txn", scripted_compare(scores))
    excel = [make_txn(payee=name) for name in scores]
    session = MatchSession([make_txn()], excel)

    # Act
    reason = session.nonmatch_reason(0)

    # Assert
    assert reason == (
        "Best candidate index 4 (score 50).; Date Δ = 1 day(s); "
        "Payee sim = 0.25; r-best"
    )


def test_nonmatch_reason_prefers_parsed_text_date(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A text day count is parsed and can win over a larger numeric day count."""
    # Arrange
    scores = {
        "numeric": MatchScore(50, ["r-num"], {"date_days": 3, "payee_sim": 0.5}),
        "text": MatchScore(50, ["r-text"], {"date_days": "0", "payee_sim": 0.5}),
    }
    monkeypatch.setattr(match_session, "compare_txn", scripted_compare(scores))
    session = MatchSession([make_txn()], [make_txn(payee=n) for n in scores])

    # Act
    reason = session.nonmatch_reason(0)

    # Assert
    assert reason.startswith("Best candidate index 1 (score 50).; Date Δ = 0 day(s)")


def test_nonmatch_reason_skips_matched_candidates() -> None:
    """Excel transactions already paired are not offered as candidates."""
    # Arrange
    session = MatchSession(
        [make_txn(), make_txn()], [make_txn(payee="Store"), make_txn(payee="Store")]
    )
    session.manual_match(0, 0)

    # Act
    reason = session.nonmatch_reason(1)

    # Assert
    assert reason.startswith("Best candidate index 1 ")


@pytest.mark.parametrize(
    ("method_name", "kwargs", "message"),
    [
        ("manual_match", {"bank_index": 5, "excel_index": 0}, "bank_index .* 5"),
        ("manual_match", {"bank_index": 0, "excel_index": 5}, "excel_index .* 5"),
        ("manual_unmatch", {"bank_index": -1}, "bank_index .* -1"),
        ("manual_unmatch", {"excel_index": 9}, "excel_index .* 9"),
        ("nonmatch_reason", {"bank_index": 3}, "bank_index .* 3"),
    ],
    ids=["match-bank", "match-excel", "unmatch-bank", "unmatch-excel", "reason"],
)
def test_index_errors_raise(
    method_name: str, kwargs: dict[str, int], message: str
) -> None:
    """Every public method that takes an index rejects an out-of-range value."""
    # Arrange
    session = MatchSession([make_txn()], [make_txn()])
    method = getattr(session, method_name)

    # Act / Assert
    with pytest.raises(IndexError, match=message):
        method(**kwargs)
