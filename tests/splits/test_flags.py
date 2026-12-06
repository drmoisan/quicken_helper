"""Tests for ``quicken_helper.splits.flags`` (SB12, split mode)."""

from __future__ import annotations

from typing import get_args

from quicken_helper.settings.model import SplitsMode
from quicken_helper.splits.flags import NO_SPLIT_REASONS, FlagReason, SplitMode

_NO_SPLIT_CODES = {
    "order_unreconciled",
    "charge_mismatch",
    "multi_charge_unreconciled",
    "tax_inconsistent",
    "sub_cent_amount",
    "missing_category",
    "zero_amount",
}
_KEEP_SPLIT_CODES = {
    "deposit_unlinked",
    "charge_items_unknown",
    "fee_kinds_unknown",
    "category_field_too_long",
    "item_low_confidence",
    "item_review",
}


def test_flag_reason_values_are_the_sb12_codes() -> None:
    """``FlagReason`` holds exactly the thirteen SB12 codes."""
    values = {member.value for member in FlagReason}

    assert len(FlagReason) == 13
    assert values == _NO_SPLIT_CODES | _KEEP_SPLIT_CODES


def test_no_split_reasons_are_the_seven_sb12_no_split_codes() -> None:
    """``NO_SPLIT_REASONS`` holds exactly the seven no-split codes."""
    assert {reason.value for reason in NO_SPLIT_REASONS} == _NO_SPLIT_CODES


def test_split_mode_values_are_per_category_tag_and_per_item() -> None:
    """``SplitMode`` holds the two split-mode values."""
    assert [mode.value for mode in SplitMode] == ["per_category_tag", "per_item"]


def test_split_mode_values_equal_settings_literal() -> None:
    """The ``SplitMode`` values equal the settings ``SplitsMode`` literal."""
    assert {mode.value for mode in SplitMode} == set(get_args(SplitsMode))
