"""The names of the six ``categorize.*`` sidecar methods, for the shared pins.

The list is in its own module so that ``sidecar_harness`` can build
``D3_METHODS`` from it without importing ``categorize_harness``, which itself
imports ``sidecar_harness``. ``categorize_harness`` re-exports the name.
"""

from __future__ import annotations

CATEGORIZE_METHODS: tuple[str, ...] = (
    "categorize.correction.record",
    "categorize.cost.summary",
    "categorize.results.list",
    "categorize.rules.delete",
    "categorize.rules.list",
    "categorize.run",
)
