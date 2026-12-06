# Local Final-QC Gate — Issue #70 (S9, current head)

Timestamp: 2026-12-06T03-17
Command: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright ; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing ; npm run format:check ; npm run lint ; npm run typecheck ; npm run lint:arch ; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage ; npm run build:renderer
EXIT_CODE: 0
Head: 7e660aad03a5cb4456487923e56fe76fc5ec5b15
Output Summary:

One pass of the ten steps of the Python and TypeScript loops, in the order of the `Command:` field, with the head above checked out (`git rev-parse HEAD` returned it before the first step and after the last step). Every step exited 0 and no step rewrote a file. The tracked tree was clean before the first step and after the last step (`git status --porcelain` printed nothing both times). No launcher queue timeout (exit 75) occurred. Test logs were written under `SCRATCH`.

## Run Fields

- Pass type: full
- Tier: CURRENT (pytest), CURRENT (jest)
- Restart reason: none
- Trigger files: none
- Branch: feature/probe-view-grocery-baseline-70-exec-r2
- Local lanes: integration and golden lanes excluded by the test-execution launcher

## Python Steps

| Step | Step command | Exit | Findings |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 (526 files would be left unchanged) |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 (All checks passed) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings, 0 informations |
| Test | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing` | 0 | 0 failed |

Pytest result (one `pytest -n auto` run):

- Passed: 4343
- Failed: 0
- Errors: 0
- Line coverage: 99.76% (14156 of 14190 statements covered; 34 missing), from `artifacts/python/coverage.json` totals
- Branch coverage: 98.77% (3297 of 3338 branches covered; 41 missing), from `artifacts/python/coverage.json` totals
- Combined terminal column: 99%

## TypeScript Steps

| Step | Step command | Exit | Findings |
|---|---|---|---|
| Format | `npm run format:check` | 0 | 0 (all matched files use Prettier code style) |
| Lint | `npm run lint` | 0 | 0 |
| Type check | `npm run typecheck` | 0 | 0 |
| Architecture boundaries | `npm run lint:arch` | 0 | 0 violations (122 modules, 390 dependencies cruised) |
| Test | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage` | 0 | 0 failed |
| Build | `npm run build:renderer` | 0 | 0 (89 modules transformed) |

Jest result (one coverage run):

- Test suites: 121 passed, 0 failed, 121 total
- Tests: 1265 passed, 0 failed, 1265 total
- Coverage (all files): statements 100%, branches 100%, functions 100%, lines 100%

## Comparison with the Phase 0 baseline

The baseline figures are those recorded in `local-final-qc.2026-12-06T02-59.md`.

| Gate | Metric | Phase 0 baseline | This run | Result |
|---|---|---|---|---|
| pytest | Passed | 2990 | 4343 | no new failing test (0 failed) |
| pytest | Line coverage | 99.65% | 99.76% | no drop (+0.11) |
| pytest | Branch coverage | 98.65% | 98.77% | no drop (+0.12) |
| Jest | Passed | 739 | 1265 | no new failing test (0 failed) |
| Jest | Coverage | 100% | 100% | no drop |

Thresholds of the root `CLAUDE.md` (line >= 85%, branch >= 75%) are met by both suites.
