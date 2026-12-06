---
name: progress-hook-preflight-traps
description: Preflight traps for plans that add keyword hooks (progress/cancellation) to loaders and matchers in this repo (issue 40)
metadata:
  type: project
---

Traps found in the issue 40 preflight (progress and cancellation hooks):

- A fail-before stub of a function that a later task makes forward new keywords must accept `**_kwargs: object`; `load_transactions_with_stats` has a broad `except Exception`, so a `TypeError` from a narrow stub is converted and the regression test never turns green.
- `QifFileParserEmitter.parse_transactions` only finds entries under an `!Account ... ^` block followed by `!Type:`; a bare `!Type:Bank` text yields zero entries, so no cancellation check or `advance` runs.
- Spec rules such as "finish never without start" or "check after start" need an explicit test per hooked operation; tests named "skips start" do not by themselves assert no `finish`.
- Removing `self._links.clear()` from `MatchSession.auto_match` leaves prior manual pairs in `self._links`; candidate selection must read the local registry, and the existing control `test_auto_match_discards_manual_matches` does not discriminate that bug.

**Why:** each passed the MCP validator and surfaced only by reading the plan against the code.
**How to apply:** at preflight of any hook-adding plan, check stub signatures across the expect-fail window, QIF fixture shape, and one failing test per spec rule. See [[preflight-coverage-compare]] and [[qif-round-trip-pitfalls]].
