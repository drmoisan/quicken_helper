# Phase Gate P2 — Probe Path and Probe Contract

Timestamp: 2026-12-05T15-06
Command: stages 1 to 6 across the repository, unit stage over the union of the Phase 2 task selections (commands listed per stage below)
EXIT_CODE: 0
Output Summary: one clean pass. Python: Black 0 files to change, Ruff 0 findings, Pyright 0 errors, pytest union 621 passed and 0 failed. TypeScript: Prettier check clean, ESLint 0 findings, tsc 0 errors, dependency-cruiser 0 violations, Jest union 59 suites and 500 tests passed and 0 failed, renderer build exit 0. No coverage is measured at a phase gate. Logs are under SCRATCH.

## Union and rule

Rule: the union of the test selections of P2-T1 and P2-T2. A task's selection is the mirrored tests of each changed production file, every test file that imports a changed module, and the contract tests that read a changed contract path.

- pytest union: `tests/sidecar/` (mirrors of `context.py`, `handlers_probe.py`, and `dispatcher.py`; the shared harness imports `context` and `dispatcher`, and `test_sidecar_contract.py` reads the contract tree), `tests/legacy/test_qdx_probe.py`, `tests/legacy/test_qdx_probe_cli.py`.
- Jest union: `tests/desktop/shared` and `tests/desktop/contracts` (the P2-T2 task-check selection), widened at the gate to every folder holding a test file or test helper that imports `desktop/shared/protocol/v1-methods.ts` or `desktop/shared/ipc/channels.ts`: `tests/desktop/main`, `tests/desktop/preload`, `tests/desktop/renderer/categorize`, `tests/desktop/renderer/merge`, `tests/desktop/renderer/orders`, `tests/desktop/renderer/settings`.

## Stages

| Stage | Command | Exit code | Findings |
|---|---|---|---|
| 1 Format (Python) | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 397 files would be left unchanged |
| 1 Format (TypeScript) | `npm run format:check` | 0 | All matched files use Prettier code style |
| 2 Lint (Python) | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 |
| 2 Lint (TypeScript) | `npm run lint` | 0 | 0 |
| 3 Type check (Python) | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings |
| 3 Type check (TypeScript) | `npm run typecheck` | 0 | 0 errors |
| 4 Architecture boundaries | `npm run lint:arch` | 0 | no dependency violations (74 modules, 216 dependencies) |
| 5 Unit (pytest) | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar tests/legacy/test_qdx_probe.py tests/legacy/test_qdx_probe_cli.py -q` | 0 | 621 passed, 0 failed |
| 5 Unit (Jest) | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/main tests/desktop/preload tests/desktop/renderer/categorize tests/desktop/renderer/merge tests/desktop/renderer/orders tests/desktop/renderer/settings tests/desktop/shared tests/desktop/contracts` | 0 | 59 suites, 500 tests passed, 0 failed |
| 6 Contract checks | included in stage 5: `tests/sidecar/test_sidecar_contract.py` and `tests/desktop/contracts/protocol-v1.contract.test.ts` | 0 | every example and typed fixture validates; method map keys equal the method schema files |
| Build | `npm run build:renderer` | 0 | build completed |

Stage 7 (integration) runs in CI; this child is `child_ci: integration_only`, so it is verified at the integration pull request.

## Counts after Phase 2

- Served methods: 38 (37 at `BASE`). Method schema files under the contract tree: 43 (42 at `BASE`). Renderer allowlist: 35 (34 at `BASE`). Sidecar modules: 18 (17 at `BASE`).
- `desktop/shared/protocol/v1-methods.ts`: 754 logical lines (750 at `BASE`), below the 800-line hard limit. `desktop/shared/protocol/v1-grocery.ts`: 28 lines. `quicken_helper/sidecar/handlers_probe.py`: 160 lines.

## Notes

- `quicken_helper/legacy/qdx_probe.py`, `tests/legacy/test_qdx_probe.py`, and `tests/legacy/test_qdx_probe_cli.py` are unmodified in the working tree.
- The task-check Prettier run of P2-T2 reported style differences for two new contract JSON files when they were named explicitly; `npm run format:check` does not cover the contract tree and passes, and the new files follow the layout of the existing contract JSON files.
