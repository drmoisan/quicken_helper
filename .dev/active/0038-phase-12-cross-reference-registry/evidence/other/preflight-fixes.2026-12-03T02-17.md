# Preflight Fixes — Issue #38 (round two)

Timestamp: 2026-12-03T02-17
Plan: .dev/active/0038-phase-12-cross-reference-registry/plan.2026-12-02T20-54.md

## Fixes

1. [P4-T4] | missing cross-reference target | The `## Pre-Mortem` `File size` bullet states that `tests/controllers/test_category_match_session.py` stays below 700 lines and that a count of 500 or more is recorded as guidance in [P4-T4], but the [P4-T4] text had neither. Added "with a guidance note for any touched test file at or above 500" to the line-count step and "`tests/controllers/test_category_match_session.py` below 700 (the Pre-Mortem `File size` bound)" to the acceptance. The bound is the one the Pre-Mortem already states; no other assertion changes.
