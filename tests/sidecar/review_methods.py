"""The names of the seven ``review.*`` sidecar methods, for the shared pins.

The list is in its own module so that ``sidecar_harness`` can build
``D3_METHODS`` from it without importing ``review_harness``, which itself
imports ``sidecar_harness``.
"""

from __future__ import annotations

REVIEW_METHODS: tuple[str, ...] = (
    "review.items.set_category",
    "review.rows.approve",
    "review.rows.approve_unflagged",
    "review.rows.list",
    "review.settings.set_split_mode",
    "review.splits.build",
    "review.splits.set_tag",
)
