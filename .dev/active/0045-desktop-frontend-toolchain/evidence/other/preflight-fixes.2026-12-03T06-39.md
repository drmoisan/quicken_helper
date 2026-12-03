# Preflight Fixes (Round Two) — issue #45 desktop-frontend-toolchain

Timestamp: 2026-12-03T06-39
Plan: .dev/active/0045-desktop-frontend-toolchain/plan.2026-12-03T01-04.md
Command: single-pass confirming preflight review (no toolchain command run); validator `mcp__drm-copilot__validate_orchestration_artifacts` with `artifact_type: plan`
EXIT_CODE: 0
Output Summary: the three round-one substantive defects are resolved ([P1-T7] seven stdin probes; [P2-T4] Dependabot `npm` entry and semver-major `ignore` read; [P2-T4] `typescript-checks` name, runner, and timeout read). Four trivial defects fixed in task text; no task added, removed, or reordered. Plan size 20 tasks, 131 physical lines.

## Fixes

1. [P1-T5] — task-ordering precondition (validator-blind). `jest.config.cjs` sets `roots` to `<rootDir>/tests/desktop`, and Jest rejects a `roots` entry whose folder is missing; the folder receives its first file only in [P1-T7], so the `--showConfig` run of [P1-T5] could not exit 0. Change: the task creates the empty folder `tests/desktop/` before its launcher runs. No file is added and the assertion is unchanged.
2. [P1-T5] — literal-formatting defect (validator-blind). Jest normalizes `coverageDirectory` to the host path separator, so on Windows `--showConfig` prints the value with backslash separators and the forward-slash literal `artifacts/typescript/coverage` is never printed. Change: the acceptance asserts that the printed `coverageDirectory` value ends with the segments `artifacts`, `typescript`, `coverage`. The asserted meaning is unchanged, and no backslash literal is asserted.
3. [P3-T3] — unsatisfiable path set (validator-blind). The branch carries the potential-entry promotion (removal of `.dev/potential/2026-12-03-desktop-frontend-toolchain.md` and its copy under `.dev/potential/promoted/`), which lies outside `FEATURE` and `.claude/agent-memory/`, so "exactly the `## Execution Terms` list" could not hold. Change: the promotion pair is excluded alongside `FEATURE` and `.claude/agent-memory/`.
4. [P3-T4] — task text inconsistent with the plan's own `## Pre-Mortem` `Review checklists` bullet, which states that the inert `office-addins` registration (DD8) is a self-review row. Change: [P3-T4] names that row.
