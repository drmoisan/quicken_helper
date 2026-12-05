# Phase Gate P4

Timestamp: 2026-12-05T23-11
Command: stages 1 to 6 across the repository; unit stage over the union of the Phase 4 task selections (no coverage)
EXIT_CODE: 0
Output Summary: every stage exited 0 in one pass; pytest 682 passed, 0 failed; Jest 27 suites, 190 tests passed, 0 failed. No stage rewrote a file (`git status --short` listed no source file after the pass).

## Union and rule

Rule: the union of the test selections of the Phase 4 tasks (the mirrored tests of each changed production file, every test file that imports a changed module, and the contract tests that read a changed contract path).

- pytest: `tests/sidecar/` (P4-T1, P4-T2).
- Jest: `tests/desktop/shared`, `tests/desktop/contracts`, `tests/desktop/main`, `tests/desktop/preload` (P4-T2).

## Stages

| Stage | Command | Exit code | Findings |
|---|---|---|---|
| 1 Format (Python) | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 416 files would be left unchanged |
| 1 Format (TypeScript) | `npm run format:check` | 0 | All matched files use Prettier code style |
| 2 Lint (Python) | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 |
| 2 Lint (TypeScript) | `npm run lint` | 0 | 0 |
| 3 Type check (Python) | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings |
| 3 Type check (TypeScript) | `npm run typecheck` | 0 | 0 errors |
| 4 Architecture | `npm run lint:arch` | 0 | no dependency violations (74 modules, 216 dependencies) |
| 5 Unit (pytest) | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar -q -p no:cacheprovider` | 0 | 682 passed, 0 failed |
| 5 Unit (Jest) | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/shared tests/desktop/contracts tests/desktop/main tests/desktop/preload` | 0 | 27 suites, 190 passed, 0 failed |
| 6 Contract | part of stage 5: `tests/sidecar/test_sidecar_contract.py` and `tests/desktop/contracts/protocol-v1.contract.test.ts` validate the examples and fixtures against `contracts/sidecar-protocol/v1/` | 0 | 0 |
| Build | `npm run build:renderer` | 0 | built |

## Notes

- The static stages were run from a helper under `SCRATCH` (`issue-70-gate-static.sh`) that runs each command once with its last output line read and once with the output discarded to record the exit code.
- Stage 7 (integration) runs in CI and is not part of the phase gate.
- Coverage is not evaluated at a phase gate. The P4-T1 task check measured `context.py`, `handlers_grocery.py`, and `payloads_grocery.py` at 100% line and branch.

## Acceptance criteria checked at this gate

A supplementary run of `tests/grocery`, `tests/legacy/test_qdx_probe.py`, and `tests/legacy/test_qdx_probe_cli.py` through the launcher exited 0 with 443 passed; `git diff --stat BASE` over `quicken_helper/legacy/qdx_probe.py` and the two legacy test files is empty. Each criterion below was checked off because the tests the plan names for it exist and pass in that run or in the stage 5 run.

- `spec.md`: the legacy probe tests and unchanged `qdx_probe.py`; `probe.run` finished-result derivation and error mapping; schemas and examples of the six methods; the subset assertions on both sides; `PROTOCOL_VERSION` `1.0` with no existing method schema modified; list and judgment tagging; deposit inheritance; normalization; corrections; baseline resolution order; unit conversion; bucket arithmetic; the sum check and mismatch; the property tests; the disabled setting.
- `user-story.md`: deposit classification; organic and premium-brand equivalents; correction then `List` tag; the bucket definitions; the protocol version and contract coverage criterion.

Left unchecked: the criteria that depend on the Phase 5 views, on the final-QA coverage run, on the Phase 6 `float` and file-size checks, and on the CI `Privacy scan` job.
