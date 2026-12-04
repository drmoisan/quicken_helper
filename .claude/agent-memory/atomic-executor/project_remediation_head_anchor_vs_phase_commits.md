---
name: remediation-head-anchor-vs-phase-commits
description: remediation plans may anchor scope diffs on HEAD while the delegation requires per-phase commits; fix at preflight with a CYCLE_BASE anchor
metadata:
  type: project
---

Remediation plans in this repo have stated "the executor does not commit" and anchored the cycle's scope check on `git diff --name-status HEAD`, while the orchestrator's delegation asks for a commit at the end of each phase. After the Phase 1 commit that diff is empty, so the scope check would pass vacuously.

**Why:** seen in issue #63 remediation cycle 1 (2026-12-04); fixed in place at preflight as a trivial anchor defect.
**How to apply:** at preflight, compare the plan's commit statement with the delegation; when they differ, define `CYCLE_BASE` (HEAD before [P0-T1], recorded in a Phase 0 artifact) and anchor scope and suppression comparisons on it. Related: [[project-preflight-coverage-compare]].
