---
name: jest-full-coverage-compare
description: Desktop Jest Phase 0 total is 100/100, so any uncovered new line or branch fails the repo-wide --compare; also worktree Bash refuses heredoc and multi-git commands
metadata:
  type: project
---

The desktop TypeScript suite (`tests/desktop`) had a 100% line and 100% branch Phase 0 total at issue 46. The final-QA `--compare phase0` rule allows no repo-wide drop, so new TypeScript files must reach 100/100, not just the 85/75 per-file thresholds. Defensive branches need real tests (re-entrant listeners, uncancellable timers, `jest.spyOn(map, "get")` for map fallbacks); chasing them found a real re-entrancy defect in the sidecar lifecycle.

**Why:** issue 46 first final pass failed the compare at 99.83/98.65 and needed a restart.

A selection Jest run with bare `--coverage` fails: the `jest.config.cjs` glob threshold covers every `desktop/` file, so always pair it with `--collectCoverageFrom=<file>`. `tests/desktop/renderer/merge/mergeSourceScan.test.ts` reads Merge sources by path, so a "test files that import" selection rule misses it; flag at preflight (issue 58).

**How to apply:** while writing each task's tests, run the selection with `--coverage --collectCoverageFrom=<file>` and close every uncovered branch before the phase gate. In the isolated worktree, write helper scripts with the Write tool into SCRATCH instead of Bash heredocs, and run `git` commands one per call. See [[coverage-compare-vs-deletions]].
