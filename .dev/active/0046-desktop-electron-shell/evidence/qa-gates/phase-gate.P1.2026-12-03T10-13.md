# Remediation Gate, Phase 1 (Remediation Cycle 1, [P1-T5])

Timestamp: 2026-12-03T10-13
Command: sh SCRATCH/issue-46-rgate.sh (npm run format:check; npm run lint; npm run typecheck; npm run lint:arch; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop --coverage --coverageReporters=json-summary --coverageReporters=text; node SCRATCH/issue-46-coverage.mjs --files <22 per-file entries>; node SCRATCH/issue-46-coverage.mjs --compare phase0)
EXIT_CODE: 0
Output Summary: Every stage exits 0 in one pass with no rewritten file (`git status --porcelain` identical before and after the gate). Jest: 33 suites passed, 204 tests passed, 0 failed, no threshold error; all-files coverage 100% statements, branches, functions, and lines. `--files` prints PASS for all 22 entries; `--compare phase0` reports no drop.
- Pass type: selection (coverage mode); Tier: CURRENT; Restart reason: none; Trigger files: none.

## Union and Rule

- Cycle union: `tests/desktop/contracts/renderer-build-base.contract.test.ts` (selection of [P1-T1] and [P1-T2]; [P1-T3] and [P1-T4] changed no source, test, or configuration file).
- Rule: `## Test Cadence (Mandatory)` remediation gate, unit stage over the union of the cycle's task selections in coverage mode.
- Extension: the unit stage ran over every test file under `tests/desktop/`, because partial coverage runs fail the `jest.config.cjs` thresholds; recorded in `.dev/active/0046-desktop-electron-shell/evidence/other/deviation-remediation-gate-coverage-scope.2026-12-03T10-13.md`.
- pytest: no selected tests (no Python file changes). Pester: not applicable (no PowerShell change).

## Stages

| Stage | Command | Exit | Result |
|---|---|---|---|
| 1 Format | `npm run format:check` | 0 | `All matched files use Prettier code style!` |
| 2 Lint | `npm run lint` | 0 | 0 findings |
| 3 Type check | `npm run typecheck` | 0 | 0 errors |
| 4 Boundaries | `npm run lint:arch` | 0 | `no dependency violations found (34 modules, 72 dependencies cruised)` |
| 5 Unit (coverage) | launcher `jest tests/desktop --coverage` | 0 | 33 suites, 204 tests passed; first attempt acquired the lock |
| 6 Contracts | contract tests inside stage 5 (`tests/desktop/contracts/`) | 0 | passed, including `renderer-build-base.contract.test.ts` and `package-desktop-entry.contract.test.ts` |
| Per-file | `issue-46-coverage.mjs --files` | 0 | 22 PASS |
| Baseline compare | `issue-46-coverage.mjs --compare phase0` | 0 | no drop |

## Per-File Coverage (22 threshold entries)

| File | Cycle 0 lines / branches (`coverage-per-file.2026-12-03T09-38.md`) | Gate lines | Gate branches | Result |
|---|---|---|---|---|
| `desktop/main/console-logger.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/dialog-adapter.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/index.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/ipc-handlers.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/json-rpc-client.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/lifecycle-status.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/ndjson-framer.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/notification-forwarder.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/python-command.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/sidecar-lifecycle.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/system-clock.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/system-timers.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/main/window-options.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/preload/create-bridge.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/preload/index.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/renderer/app.tsx` | 100 / 100 | 100 | 100 | PASS |
| `desktop/renderer/api/quicken-helper-client.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/renderer/api/sidecar-status-store.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/renderer/components/sidecar-status-banner.tsx` | 100 / 100 | 100 | 100 | PASS |
| `desktop/shared/ipc/channels.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/shared/protocol/json-rpc.ts` | 100 / 100 | 100 | 100 | PASS |
| `desktop/shared/protocol/v1-methods.ts` | 100 / 100 | 100 | 100 | PASS |

## Phase 0 Baseline Comparison (`jest-coverage-baseline.2026-12-03T08-53.md`)

| Entry | Phase 0 lines / branches | Gate lines / branches | Result |
|---|---|---|---|
| total | 100 / 100 | 100 / 100 | OK |
| `desktop/renderer/app.tsx` | 100 / 100 | 100 / 100 | OK |
| `desktop/renderer/main.tsx` | 100 / 100 | 100 / 100 | OK |
| `desktop/renderer/mount.tsx` | 100 / 100 | 100 / 100 | OK |
| `desktop/shared/clock.ts` | 100 / 100 | 100 / 100 | OK |
