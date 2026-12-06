# Local Final-QC Gate — Issue #70 (merged head, remediation cycle 3)

Timestamp: 2026-12-06T02-59
Command: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright ; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing ; npm run format:check ; npm run lint ; npm run typecheck ; npm run lint:arch ; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage ; npm run build:renderer
EXIT_CODE: 0
Head: 8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6
Output Summary:

One pass of the ten steps of the Python and TypeScript loops on the merged code head above (the merge commit of the integration tip ed1222128dbf7eddd84ddfe135d66a0e1b672bc3 into the branch). Every step exited 0 and no step rewrote a file. The figures are those of the P2-T1 to P2-T3 pass. The steps ran with commit 42fc23e21e5bbf79a275fd800a5b144d573bbc48 checked out, which differs from the merged code head only in files under `.dev/active/0070-probe-view-grocery-baseline/` (`git diff --name-only` of the two commits with the feature folder and `.claude/agent-memory` excluded lists no file, `invariants-privacy` check 17). The tracked tree was clean before the first step and after the last step. The static steps of both languages and the build ran first, then the pytest gate, then the Jest gate. Test logs were written under `SCRATCH`.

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
| Test | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing` | 0 | 0 failed |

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

| Gate | Metric | Phase 0 baseline | This run | Result |
|---|---|---|---|---|
| pytest | Passed | 2990 | 4343 | no new failing test (0 failed) |
| pytest | Line coverage | 99.65% | 99.76% | no drop (+0.11) |
| pytest | Branch coverage | 98.65% | 98.77% | no drop (+0.12) |
| Jest | Passed | 739 | 1265 | no new failing test (0 failed) |
| Jest | Coverage | 100% | 100% | no drop |

Thresholds of the root `CLAUDE.md` (line >= 85%, branch >= 75%) are met by both suites. The pass counts are higher than the baseline because the head includes the feature's tests and the tests merged from the integration branch (#65, #68, and #69).
