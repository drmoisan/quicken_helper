"""The closed flag-reason and split-mode enumerations of the split builder.

``FlagReason`` holds the SB12 codes. The first seven leave a transaction
without splits (``NO_SPLIT_REASONS``); the other six keep the built splits and
mark the transaction for review. This class is distinct from
``quicken_helper.categorization.response_parser.FlagReason``, which holds the
categorizer's per-item review reasons; a module that needs both imports the
categorization one under an alias.

``SplitMode`` holds the values of the settings literal
``quicken_helper.settings.model.SplitsMode``.
"""

from __future__ import annotations

from enum import StrEnum

__all__ = ["NO_SPLIT_REASONS", "FlagReason", "SplitMode"]


class FlagReason(StrEnum):
    """The closed set of transaction flag reasons of the split builder (SB12).

    The value of each member is the code written to storage and to the
    sidecar protocol. Members are declared in the order used for every
    serialized flag list: the no-split reasons first, then the reasons that
    keep the splits.
    """

    ORDER_UNRECONCILED = "order_unreconciled"
    CHARGE_MISMATCH = "charge_mismatch"
    MULTI_CHARGE_UNRECONCILED = "multi_charge_unreconciled"
    TAX_INCONSISTENT = "tax_inconsistent"
    SUB_CENT_AMOUNT = "sub_cent_amount"
    MISSING_CATEGORY = "missing_category"
    ZERO_AMOUNT = "zero_amount"
    DEPOSIT_UNLINKED = "deposit_unlinked"
    CHARGE_ITEMS_UNKNOWN = "charge_items_unknown"
    FEE_KINDS_UNKNOWN = "fee_kinds_unknown"
    CATEGORY_FIELD_TOO_LONG = "category_field_too_long"
    ITEM_LOW_CONFIDENCE = "item_low_confidence"
    ITEM_REVIEW = "item_review"


NO_SPLIT_REASONS: frozenset[FlagReason] = frozenset(
    {
        FlagReason.ORDER_UNRECONCILED,
        FlagReason.CHARGE_MISMATCH,
        FlagReason.MULTI_CHARGE_UNRECONCILED,
        FlagReason.TAX_INCONSISTENT,
        FlagReason.SUB_CENT_AMOUNT,
        FlagReason.MISSING_CATEGORY,
        FlagReason.ZERO_AMOUNT,
    }
)
"""The SB12 reasons that leave a transaction without splits."""


class SplitMode(StrEnum):
    """How the builder groups items into splits (SB15).

    ``per_category_tag`` yields one split per (category, tag) group and is the
    default; ``per_item`` yields one split per item.
    """

    PER_CATEGORY_TAG = "per_category_tag"
    PER_ITEM = "per_item"
