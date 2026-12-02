"""Unit tests for section splitting and list parsing of QifFileParserEmitter.

Every test works on in-memory QIF strings or line lists and calls public
methods only; no file is read or written.
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from typing import cast

import pytest

from quicken_helper.data_model.interfaces import IQuickenFile
from quicken_helper.data_model.q_wrapper import QAccount, QCategory, QTag
from quicken_helper.data_model.qif_parsers_emitters import (
    qif_file_parser_emitter as parser_module,
)
from quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter import (
    QifFileParserEmitter,
)

ACCOUNT_FIELDS = {
    "N": "name",
    "D": "description",
    "T": "type",
    "L": "limit",
    "/": "balance_date",
    "$": "balance_amount",
}
CATEGORY_FIELDS = {
    "N": "name",
    "D": "description",
    "E": "expense_category",
    "I": "income_category",
    "T": "tax_related",
    "R": "tax_schedule",
}
TAG_FIELDS = {"N": "name", "D": "description"}

# Each case names an entry parser and the field map that parse_* passes to it.
ENTRY_PARSERS = [
    pytest.param("parse_account_entry", ACCOUNT_FIELDS, id="account"),
    pytest.param("parse_category_entry", CATEGORY_FIELDS, id="category"),
    pytest.param("parse_tag_entry", TAG_FIELDS, id="tag"),
]


def _entry_parser(
    parser: QifFileParserEmitter, method_name: str
) -> Callable[[dict[str, str], list[str]], object]:
    """Return the bound public entry-parser method named ``method_name``."""
    return cast(
        "Callable[[dict[str, str], list[str]], object]", getattr(parser, method_name)
    )


# --------------------------
# break_into_sections
# --------------------------


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        pytest.param(
            ["!Type:Bank", "Nx", "^"],
            {"Transaction": ["!Type:Bank", "Nx", "^"]},
            id="bank",
        ),
        pytest.param(
            ["!Type:Cat", "Nx", "^"], {"Category": ["!Type:Cat", "Nx", "^"]}, id="cat"
        ),
        pytest.param(
            ["!Type:Tag", "Nx", "^"], {"Tag": ["!Type:Tag", "Nx", "^"]}, id="tag"
        ),
        pytest.param(
            ["!Type:Memorized", "Nx", "^"],
            {"Memorized": ["!Type:Memorized", "Nx", "^"]},
            id="memorized",
        ),
        pytest.param(
            ["!Type:Security", "Nx", "^"],
            {"Security": ["!Type:Security", "Nx", "^"]},
            id="security",
        ),
        pytest.param(
            ["!Type:Weird", "Nx", "^"],
            {"Unknown": ["!Type:Weird", "Nx", "^"]},
            id="unrecognized-type",
        ),
        pytest.param(
            ["!Clear:AutoSwitch", "!Type:Tag", "Nx"],
            {"Tag": ["!Type:Tag", "Nx"]},
            id="clear-autoswitch-skipped",
        ),
        pytest.param(
            ["!Option:AutoSwitch", "!Account", "Nx", "^"],
            {"Account": ["!Option:AutoSwitch", "!Account", "Nx", "^"]},
            id="option-autoswitch-resolved-by-next-line",
        ),
        pytest.param(
            ["!Type:Tag", "Nx", "!Option:AutoSwitch"],
            {"Tag": ["!Type:Tag", "Nx"], "Unknown": ["!Option:AutoSwitch"]},
            id="option-autoswitch-last-line",
        ),
        pytest.param(
            ["junk", "!Type:Tag", "Nx"],
            {"Unknown": ["junk"], "Tag": ["!Type:Tag", "Nx"]},
            id="leading-non-header",
        ),
    ],
)
def test_break_into_sections_classifies_headers(
    lines: list[str], expected: dict[str, list[str]]
) -> None:
    """Each header line opens a section keyed by its normalized type."""
    parser = QifFileParserEmitter()

    result = parser.break_into_sections(lines)

    assert result == expected, f"unexpected sections for {lines!r}"


def test_break_into_sections_collapses_consecutive_duplicate_sections() -> None:
    """Two adjacent headers of the same type form one section with all lines."""
    lines = ["!Type:Tag", "Na", "!Type:Tag", "Nb"]
    parser = QifFileParserEmitter()

    result = parser.break_into_sections(lines)

    assert result == {"Tag": lines}, "adjacent Tag sections must merge"


# --------------------------
# parse_accounts / parse_categories / parse_tags
# --------------------------


def test_parse_accounts_builds_accounts_from_caret_separated_entries() -> None:
    """Account fields are mapped, header and AutoSwitch lines dropped, whitespace collapsed."""
    lines = [
        "!Account",
        "NMy   Checking",
        "TBank",
        "DMain account",
        "L100",
        "$5.25",
        "^",
        "!Option:AutoSwitch",
        "NCard",
        "/01/02/2024",
        "^",
    ]
    parser = QifFileParserEmitter()

    result = parser.parse_accounts(lines)

    accounts = cast("list[QAccount]", result)
    assert len(accounts) == 2, "two caret-separated entries expected"
    first, second = accounts
    assert (first.name, first.type, first.description) == (
        "My Checking",
        "Bank",
        "Main account",
    )
    assert first.limit == Decimal("100")
    assert first.balance_amount == Decimal("5.25")
    assert second.name == "Card"
    assert str(second.balance_date) == "2024-01-02"
    assert parser.parse_accounts([]) == [], "empty input yields no accounts"


def test_parse_categories_sets_flag_fields_and_tax_schedule() -> None:
    """E, I, and T codes set boolean flags; R sets the tax schedule."""
    lines = ["!Type:Cat", "NFood", "DMeals", "E", "T", "RSched A", "^", "NSalary", "I"]
    parser = QifFileParserEmitter()

    result = cast("list[QCategory]", parser.parse_categories(lines))

    assert [c.name for c in result] == ["Food", "Salary"]
    food, salary = result
    assert (food.description, food.expense_category, food.tax_related) == (
        "Meals",
        True,
        True,
    )
    assert food.income_category is False
    assert food.tax_schedule == "Sched A"
    assert (salary.income_category, salary.expense_category) == (True, False)
    assert parser.parse_categories([]) == [], "empty input yields no categories"


def test_parse_tags_builds_tags() -> None:
    """Each caret-separated tag entry becomes a tag with name and description."""
    lines = ["!Type:Tag", "NTrip", "DVacation", "^", "NWork", "^"]
    parser = QifFileParserEmitter()

    result = parser.parse_tags(lines)

    assert result == [QTag(name="Trip", description="Vacation"), QTag(name="Work")]
    assert parser.parse_tags(["!Type:Tag"]) == [], "header-only input yields no tags"


# --------------------------
# parse_*_entry
# --------------------------


@pytest.mark.parametrize(("method_name", "field_map"), ENTRY_PARSERS)
def test_parse_entry_rejects_unknown_field_code(
    method_name: str, field_map: dict[str, str]
) -> None:
    """A line whose first character is not in the field map raises ValueError."""
    parse_entry = _entry_parser(QifFileParserEmitter(), method_name)

    with pytest.raises(ValueError, match="Unknown field code Z"):
        parse_entry(field_map, ["NName", "Zbad"])


@pytest.mark.parametrize(("method_name", "field_map"), ENTRY_PARSERS)
def test_parse_entry_returns_none_for_empty_entry(
    method_name: str, field_map: dict[str, str]
) -> None:
    """An empty entry produces no object."""
    parse_entry = _entry_parser(QifFileParserEmitter(), method_name)

    result = parse_entry(field_map, [])

    assert result is None, f"{method_name} must return None for []"


@pytest.mark.parametrize(("method_name", "field_map"), ENTRY_PARSERS)
def test_parse_entry_returns_none_when_construction_fails(
    method_name: str, field_map: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A construction error is logged and reported as None instead of raised."""
    construction_calls: list[dict[str, object]] = []

    def failing_from_dict(target_type: type, data: dict[str, object]) -> object:
        """Record the data and fail as an invalid construction would."""
        construction_calls.append(data)
        raise TypeError(f"cannot build {target_type.__name__}")

    monkeypatch.setattr(parser_module, "from_dict", failing_from_dict)
    parse_entry = _entry_parser(QifFileParserEmitter(), method_name)

    result = parse_entry(field_map, ["", "NName"])

    assert result is None, f"{method_name} must swallow the construction error"
    assert construction_calls == [{"name": "Name"}], "blank lines are skipped"


# --------------------------
# parse / emit
# --------------------------


def test_emit_delegates_to_quicken_file_emit_qif() -> None:
    """emit returns the text produced by the file's own emit_qif."""
    emit_calls: list[str] = []

    class _StubFile:
        """Stand-in Quicken file that records emit_qif calls."""

        def emit_qif(self) -> str:
            """Record the call and return fixed QIF text."""
            emit_calls.append("emit_qif")
            return "!Type:Tag\nNx\n^\n"

    result = QifFileParserEmitter().emit(cast("IQuickenFile", _StubFile()))

    assert result == "!Type:Tag\nNx\n^\n"
    assert emit_calls == ["emit_qif"], "emit_qif must be called exactly once"


def test_parse_returns_file_with_emitter_back_reference() -> None:
    """A list-only file is parsed into tags and categories and refers back to its parser."""
    text = "!Type:Tag\nNTrip\nDVacation\n^\n!Type:Cat\nNFood\nE\n^\n"
    parser = QifFileParserEmitter()

    result = parser.parse(text)

    assert result.emitter is parser, "parse must set the emitter back-reference"
    assert list(result.tags) == [QTag(name="Trip", description="Vacation")]
    assert [c.name for c in result.categories] == ["Food"]
    assert list(result.transactions) == [], "no transaction section expected"
