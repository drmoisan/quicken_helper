# Preflight Fixes

Timestamp: 2026-12-03T18-17
Plan: .dev/active/0067-category-configuration/plan.2026-12-03T12-08.md

Trivial defects fixed in place in task text only. No task was added, removed, or reordered.

1. `### Test Selections` (coverage helper) | literal-formatting, validator-blind | The helper now normalizes every coverage key to repository-relative form with `/` separators before matching. Reason: `coverage-summary.json` of Jest keys files by absolute path, and Python coverage keys can carry `\` on Windows, so `--files` and `--compare` would report a present file as missing.
2. [P2-T2] `test_engine_is_pure` | literal-formatting | Added `__future__` to the permitted import list. Reason: the repository's modules start with `from __future__ import annotations`; the purity meaning of the assertion is unchanged.
3. [P5-T1] Acceptance | validator-blind | Stated that the per-file figures of the selection coverage run are read through `issue-67-coverage.py --files`, and that the run's exit code is not the criterion. Reason: the glob key `./desktop/**/*.{ts,tsx}` in `jest.config.cjs` applies to every file in `collectCoverageFrom`, so files outside the selection fail the threshold and the run exits non-zero.
4. [P5-T2] Acceptance | validator-blind | Same clarification as fix 3 for the seven settings files and the `app.tsx` comparison.
5. [P5-T2] `SettingsView.tsx` text | validator-blind | Stated that the settings components render no element with role `status` or `tab`. Reason: the unchanged `app.status-banner.test.tsx` test "updates the banner on a status change" calls `screen.getByRole("status")` with the bridge present, and `app.test.tsx` calls `getByRole("tab", { name: "Categories" })`; a second match would fail those unchanged tests, which the task already requires to pass.

Validator results:

- MCP `validate_orchestration_artifacts` (artifact_type plan): ok, no warnings.
- Python CLI `scripts/dev_tools/validate_orchestration_artifacts.py` plan: not available; the module does not exist in this repository (ModuleNotFoundError for `scripts.dev_tools`). G13 was applied by hand: 29 tasks and 174 physical lines, with a non-empty `## Size Justification` section; no line-number or commit-SHA citation was found (G11, G12); `SCRATCH` is namespaced by issue number (G10).
