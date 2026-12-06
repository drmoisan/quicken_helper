# Phase Gate P5

Timestamp: 2026-12-05T23-35
Command: stages 1 to 6 across the repository; unit stage over the union of the Phase 5 task selections (no coverage)
EXIT_CODE: 0
Output Summary: every stage exited 0 in one pass; Jest 17 suites, 206 tests passed, 0 failed; pytest 1 passed, 0 failed. No stage rewrote a file (`git status --porcelain` printed nothing after the pass).

## Union and rule

Rule: the union of the test selections of the Phase 5 tasks (the mirrored tests of each changed production file, every test file that imports a changed module, and the contract tests that read a changed configuration path).

- Jest: `tests/desktop/renderer/probe` (P5-T1, P5-T4), `tests/desktop/renderer/grocery` (P5-T2, P5-T3, P5-T4), the four App test files matched by `tests/desktop/renderer/app` (P5-T4), and `tests/desktop/contracts/package-desktop-entry.contract.test.ts` (P5-T4).
- pytest: `tests/sidecar/test_sidecar_packaging_data.py` (P5-T4).

## Stages

| Stage | Command | Exit code | Findings |
|---|---|---|---|
| 1 Format (Python) | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 417 files would be left unchanged |
| 1 Format (TypeScript) | `npm run format:check` | 0 | All matched files use Prettier code style |
| 2 Lint (Python) | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 (All checks passed!) |
| 2 Lint (TypeScript) | `npm run lint` | 0 | 0 |
| 3 Type check (Python) | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings |
| 3 Type check (TypeScript) | `npm run typecheck` | 0 | 0 errors |
| 4 Architecture | `npm run lint:arch` | 0 | no dependency violations (88 modules, 257 dependencies) |
| 5 Unit (Jest) | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app tests/desktop/renderer/probe tests/desktop/renderer/grocery tests/desktop/contracts/package-desktop-entry.contract.test.ts` | 0 | 17 suites, 206 passed, 0 failed |
| 5 Unit (pytest) | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar/test_sidecar_packaging_data.py` | 0 | 1 passed, 0 failed |
| 6 Contract | part of stage 5: `tests/desktop/contracts/package-desktop-entry.contract.test.ts` and `tests/sidecar/test_sidecar_packaging_data.py` read the `package:sidecar` script of `package.json`; Phase 5 changes no file under `contracts/sidecar-protocol/v1/` | 0 | 0 |
| Build | `npm run build:renderer` | 0 | built |

## Notes

- Stage 7 (integration) runs in CI and is not part of the phase gate. The frozen-sidecar check of the `Desktop packaging smoke` job is pending integration CI.
- Coverage is not evaluated at a phase gate. The P5-T1 and P5-T2 task checks read 100% for the Probe files and the grocery state, adapter, and result files from scoped runs; the four view files of P5-T3 and `app.tsx` are measured in the final-QA Jest run (P6-T4, P6-T5).
- Test output was written to files under `SCRATCH` and the exit code of each launcher run was read directly.

## Acceptance criteria checked in Phase 5

Checked off after P5-T4, because the tests the plan names for each exist and pass in the stage 5 run and both views are mounted in `App`:

- `spec.md`: the grocery report view criterion and the Probe view criterion.
- `user-story.md`: the Probe path fields and Browse buttons; the report text shown by the Probe view; the summary lines; the inline missing-QDX error; the analysis start on open; the classification and source tag per item; the baseline source per necessary item; pack-size conversion and the estimated line with a review flag; the sum check with the mismatch shown as an error; the analysis-off state; exact decimal amounts with no export.

Left unchecked: the coverage criterion (P6-T5), the `float` and fixed-point criterion (P6-T6), the synthetic-data and `Privacy scan` criterion (pending integration CI), the `lint:arch`, bridge, and file-size criterion (P6-T6), the user-story criterion on user-data storage and synthetic examples (P6-T6), and the Definition of Done items of `spec.md`.
