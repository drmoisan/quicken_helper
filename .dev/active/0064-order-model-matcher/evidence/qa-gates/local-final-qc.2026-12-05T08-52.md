EXIT_CODE: 0

# Local Final QC: order-model-matcher (#64)

Timestamp: 2026-12-05T08:52:44Z
Head: 0e1d09f0c90a77fc287f00e8629d2e78ddb327e7
Branch: feature/order-model-matcher-64-r2
Child CI: integration_only (epic fast mode; this file is the local_qc_gate evidence)
Command: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright ; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term
Output Summary: Black, Ruff, and Pyright clean; pytest 2649 passed, 0 failed; repository coverage 99.59% line, 98.44% branch.

## Head Binding

- Remediation cycle 2 resolved the fan-in merge conflict with integration tip `8145e0421efb369615de4185337fcf3aadf2d78f` in the true merge commit `69299aded91718a469797554f92b6be3213244ff`. The executor's full final QC ran at that commit (`local-final-qc.2026-12-05T08-46.md`).
- After the merge, `ae31c72` changes only feature-folder evidence and `0e1d09f` changes only `.claude/agent-memory/` files. The head above therefore has the same production, test, contract, and configuration tree as `69299ad`.
- This pass re-runs the Python toolchain at the head above. It is the head that the cycle-2 re-audit reviews.

## Toolchain (one clean pass at the head above)

| Stage | Command | Exit | Result |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 316 files would be left unchanged |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | All checks passed |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings, 0 informations |
| Test | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term` | 0 | 2649 passed, 0 failed |

## Coverage

Thresholds from `CLAUDE.md`: line >= 85%, branch >= 75%.

| Scope | Lines covered | Line % | Branches covered | Branch % |
|---|---|---|---|---|
| Repository total (`artifacts/python/coverage.json`) | 7786 / 7818 | 99.59% | 1955 / 1986 | 98.44% |
| `quicken_helper/sidecar/context.py` | 116 / 116 | 100.00% | 10 / 10 | 100.00% |
| `quicken_helper/sidecar/dispatcher.py` | 96 / 96 | 100.00% | 24 / 24 | 100.00% |

## TypeScript

No file under `desktop/`, `tests/desktop/`, or `contracts/` changed after `69299ad`. The TypeScript final QC at that commit is `final-qc-typescript-static.2026-12-05T08-37.md` (Prettier, ESLint, tsc, and dependency-cruiser clean) together with `final-qc-jest.2026-12-05T08-42.md` (70 suites and 720 tests passed, 100% line and branch, `build:renderer` exit 0).

## Conclusion

All gates pass at the head above.
