---
name: preflight-design-check-enumeration
description: In round-one preflight, list every parameter of each spec rule with no failing check; round two cannot add assertion tokens in place
metadata:
  type: project
---

During the design check of the first preflight round, list every parameter, boundary, and sub-rule of each spec decision that lacks a failing check (for example CI job setup versions, a reworded workflow comment, a `files`/`filter` key, a spawn option). Do not stop at the first few.

**Why:** adding an acceptance token is an assertion change and therefore substantive. A second-round preflight that finds sibling parameters the first round did not list must return REVISIONS REQUIRED, and the orchestration then halts at the round limit (issue #50, 2026-12-03).

**How to apply:** for each spec rule, walk its full parameter list against the task acceptance text in round one. Check search patterns against the current file text; a `gui_viewers|tkinter` pattern does not match the phrase "Tk desktop interface". Related: [[preflight-coverage-compare]].
