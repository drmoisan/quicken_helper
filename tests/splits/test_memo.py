"""Tests for ``quicken_helper.splits.memo`` (SB16, SB17)."""

from __future__ import annotations

import pytest
from hypothesis import given, settings, strategies as st

from quicken_helper.splits.memo import (
    SPLIT_CATEGORY_FIELD_MAX_LENGTH,
    SPLIT_MEMO_MAX_LENGTH,
    build_memo,
    category_field,
    normalize_item_name,
)

PROPERTY_SETTINGS = settings(derandomize=True, database=None, deadline=None)


def test_memo_constants_hold_the_spec_values() -> None:
    """The memo and category-field limits hold the SB16 and SB17 values."""
    assert SPLIT_MEMO_MAX_LENGTH == 64
    assert SPLIT_CATEGORY_FIELD_MAX_LENGTH == 40


def test_joined_form_used_when_it_fits() -> None:
    """Names that fit are joined with a semicolon and a space."""
    memo = build_memo(["Example Widget", "Example Soap"], limit=64)

    assert memo == "Example Widget; Example Soap"


def test_more_form_keeps_longest_whole_name_prefix() -> None:
    """When the names do not fit, the longest prefix plus ``+N more`` is used."""
    names = ["Widget", "Gadget", "Sprocket", "Flange"]

    memo = build_memo(names, limit=30)

    assert memo == "Widget; Gadget +2 more"
    assert len(memo) <= 30


def test_ellipsis_form_used_when_no_prefix_fits() -> None:
    """When no whole name fits, the first name is truncated with an ellipsis."""
    names = ["Example Extra Long Product Name", "Second"]

    memo = build_memo(names, limit=20)

    assert memo == "Example E... +1 more"
    assert len(memo) == 20


def test_single_long_name_uses_ellipsis_without_suffix() -> None:
    """A single name that does not fit is truncated and ends with an ellipsis."""
    memo = build_memo(["A" * 80], limit=64)

    assert memo == "A" * 61 + "..."


def test_whitespace_normalized_before_joining() -> None:
    """CR, LF, tab, and whitespace runs become one space and ends are stripped."""
    memo = build_memo(["  Example\tStore\r\nWidget  ", "Soap"], limit=64)

    assert memo == "Example Store Widget; Soap"


def test_normalize_item_name_collapses_whitespace() -> None:
    """``normalize_item_name`` collapses runs and strips the ends."""
    assert normalize_item_name("\tExample   Widget\n") == "Example Widget"


def test_empty_names_yield_empty_memo() -> None:
    """A split without names has an empty memo."""
    assert build_memo([]) == ""


def test_limit_shorter_than_suffix_is_cut_to_limit() -> None:
    """A limit shorter than the suffix still yields a memo within the limit."""
    memo = build_memo(["Widget", "Gadget", "Sprocket"], limit=4)

    assert len(memo) == 4


def test_non_positive_limit_rejected() -> None:
    """A memo limit below one is rejected."""
    with pytest.raises(ValueError, match="at least one"):
        build_memo(["Widget"], limit=0)


@pytest.mark.parametrize(
    ("category", "tag", "expected"),
    [("Groceries", "", "Groceries"), ("Groceries", "Trip", "Groceries/Trip")],
)
def test_category_field_with_and_without_tag(
    category: str, tag: str, expected: str
) -> None:
    """The ``S`` field is the category, plus ``/tag`` when a tag is set."""
    assert category_field(category, tag) == expected


_NAMES = st.lists(st.text(min_size=0, max_size=40), min_size=0, max_size=12)


@PROPERTY_SETTINGS
@given(names=_NAMES, limit=st.integers(min_value=1, max_value=80))
def test_memo_length_never_exceeds_limit(names: list[str], limit: int) -> None:
    """For every name list and limit, the memo length is at most the limit."""
    assert len(build_memo(names, limit=limit)) <= limit
