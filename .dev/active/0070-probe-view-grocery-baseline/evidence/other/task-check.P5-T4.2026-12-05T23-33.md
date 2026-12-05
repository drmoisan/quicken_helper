# Task Check P5-T4

Timestamp: 2026-12-05T23-33
Task: [P5-T4] the Probe and Grocery Report hosts in `App`, the Jest per-file lists, and the grocery packaging data option

## Changed files

- `desktop/renderer/app.tsx`: `ProbeViewHost` after `ConvertViewHost`, `GroceryReportHost` before `SettingsViewHost`.
- `jest.config.cjs`: `probeViewProductionFiles` (5 files) and `groceryViewProductionFiles` (7 files), both spread into the list that builds `perFileThresholds`; the type-only `probeApi.ts` and `groceryApi.ts` have no entry.
- `package.json`: `--collect-data quicken_helper.grocery` inserted directly before `--collect-data quicken_helper.categories` in `package:sidecar`.
- `tests/desktop/renderer/app.test.tsx`: the three `statusListeners.size` assertions become 4 (comments updated); new test `renders the Probe and Grocery Report views with a fake client`.
- `tests/desktop/renderer/app.status-banner.test.tsx`: `renders the banner when the bridge is present` asserts a mounted count of 4 (comment updated) and zero after unmount.
- New: `tests/sidecar/test_sidecar_packaging_data.py` (`test_package_sidecar_collects_grocery_data`).

## Selection and rule

Rule: the mirrored tests of each changed production file, every test file that imports a changed module, and the contract tests that read a changed configuration path.

- Jest: `tests/desktop/renderer/app` (the four App test files `app.test.tsx`, `app.status-banner.test.tsx`, `app.settings.test.tsx`, `app.convert.test.tsx`), `tests/desktop/renderer/probe`, `tests/desktop/renderer/grocery`, `tests/desktop/contracts/package-desktop-entry.contract.test.ts`.
- pytest: `tests/sidecar/test_sidecar_packaging_data.py`.

## Commands

Command: `npm run format:check`
EXIT_CODE: 0

Command: `npm run lint`
EXIT_CODE: 0 (0 findings)

Command: `npm run typecheck`
EXIT_CODE: 0 (0 errors)

Command: `npm run lint:arch`
EXIT_CODE: 0 (no dependency violations; 88 modules, 257 dependencies)

Command: `env -u VIRTUAL_ENV poetry run black --check tests/sidecar/test_sidecar_packaging_data.py`
EXIT_CODE: 0 (1 file would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix tests/sidecar/test_sidecar_packaging_data.py`
EXIT_CODE: 0 (All checks passed!)

Command: `env -u VIRTUAL_ENV poetry run pyright tests/sidecar/test_sidecar_packaging_data.py`
EXIT_CODE: 0 (0 errors)

Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app tests/desktop/renderer/probe tests/desktop/renderer/grocery tests/desktop/contracts/package-desktop-entry.contract.test.ts`
EXIT_CODE: 0
Output Summary: 17 suites, 206 tests passed, 0 failed.

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar/test_sidecar_packaging_data.py`
EXIT_CODE: 0
Output Summary: 1 passed, 0 failed.

Command: `git diff --stat BASE -- desktop/preload/create-bridge.ts desktop/shared/ipc/bridge-api.ts` (`BASE` is the merge base of `origin/epic/all-in-one-helper-integration` and `HEAD`)
EXIT_CODE: 0
Output Summary: empty output; both bridge files are unchanged against `BASE`.

## Acceptance

- The App test files pass: `app.test.tsx` (including the new test, which finds region `QDX Probe` and region `Grocery Report` inside `main`), `app.status-banner.test.tsx`, `app.settings.test.tsx` (unchanged), and `app.convert.test.tsx` (unchanged).
- The Probe and grocery view tests pass.
- `test_package_sidecar_collects_grocery_data` passes; `package:sidecar collects the categories package data` in `package-desktop-entry.contract.test.ts` passes unchanged.
- `npm run lint:arch` reports no violation.
- The frozen-sidecar check of the `Desktop packaging smoke` job was not run locally (pending integration CI).

## Notes

- `tests/desktop/support/fake-quicken-helper-api.ts` was not edited. With the default task-reference result the grocery view shows a malformed-result error for `grocery.report.get` when a test sets the status `ready`, and no App test asserts on that text or on role `alert`; all four App test files pass with the fake unchanged, so the edit that the previous run anticipated was not needed.
- The Python test reads `package.json` with typed casts and no suppression comment.
