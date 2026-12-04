Timestamp: 2026-12-04T23-00
Head: 5a4b8fdc853ae2044238cd8640fc916857d84299
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: pytest 1918 passed, 0 failed (85 warnings); Python repo-wide line 99.46%, branch 98.04% (Phase 0 99.38%, 97.76%). Jest 590 passed, 0 failed in 57 suites; repo-wide line 100.00%, branch 100.00% (Phase 0 100.00%, 100.00%). All 11 steps exited 0; no step rewrote a file. 27 of 27 changed production files at or above 85% line and 75% branch; no per-file or repo-wide drop against the Phase 0 baseline.

# Local Final QC (single full pass, issue 63)

- Pass type: full
- Tier: CURRENT (all suites)
- Restart reason: none
- Trigger files: none
- `git rev-parse HEAD` before and after the pass: 5a4b8fdc853ae2044238cd8640fc916857d84299. Its code is identical to e620a83; the delta from e620a83 is documentation and agent memory only.
- `git status --porcelain` was empty before the pass. After the pass, the only entry was the untracked `.dev/active/0063-storage-settings-foundation/policy-audit.2026-12-04T22-57.md`, written by the feature-review agent that runs in parallel; no toolchain step rewrote or created a tracked file.
- Pass window: 2026-12-04T22-57 to 2026-12-04T23-00 UTC.
- Note: the pytest gate ran twice. The first run exited 0, but its standard output was discarded, so it recorded no counts; the second run, on the same unchanged tree, exited 0 and is the run recorded here.

## Python static

### Black

- Command: `env -u VIRTUAL_ENV poetry run black --check .`
- EXIT_CODE: 0
- Findings: 0 (237 files would be left unchanged)

### Ruff

- Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix`
- EXIT_CODE: 0
- Findings: 0 (All checks passed!)

### Pyright

- Command: `env -u VIRTUAL_ENV poetry run pyright`
- EXIT_CODE: 0
- Findings: 0 (0 errors, 0 warnings, 0 informations)

### Poetry lock check

- Command: `env -u VIRTUAL_ENV poetry check --lock`
- EXIT_CODE: 0
- Findings: 0 errors (one pre-existing pyproject metadata warning about `[tool.poetry.dependencies]` without `[project.dependencies]`, unchanged from the Phase 0 baseline)

## Python test gate

- Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing`
- EXIT_CODE: 0
- Result: 1918 passed, 0 failed, 85 warnings
- Coverage (artifacts/python/coverage.json): line 99.46%, branch 98.04%; terminal TOTAL 5905 statements, 32 missed, 1580 branches, 29 partial
- Phase 0 comparison (SCRATCH coverage helper, `--compare-all phase0`): 92 entries compared, drops=0

## TypeScript static

### Prettier

- Command: `npm run format:check`
- EXIT_CODE: 0
- Findings: 0 (All matched files use Prettier code style!)

### ESLint

- Command: `npm run lint`
- EXIT_CODE: 0
- Findings: 0

### tsc

- Command: `npm run typecheck`
- EXIT_CODE: 0
- Findings: 0

### dependency-cruiser

- Command: `npm run lint:arch`
- EXIT_CODE: 0
- Findings: 0 (no dependency violations found, 57 modules, 157 dependencies cruised)

## Jest test gate

- Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`
- EXIT_CODE: 0
- Result: 57 of 57 suites passed; 590 passed, 0 failed
- Coverage (artifacts/typescript/coverage/coverage-summary.json): line 100.00%, branch 100.00%
- Phase 0 comparison (SCRATCH coverage helper, `--compare-all phase0-jest`): 48 entries compared, drops=0

## Renderer build

- Command: `npm run build:renderer`
- EXIT_CODE: 0
- Findings: 0 (built dist/renderer/index.html and one asset bundle)

## Per-file coverage of changed production files

Changed files: `git diff --name-status` from the merge base of `origin/main` and `HEAD` to `HEAD` over `quicken_helper`, `desktop`, and `scripts`, excluding Markdown files. Thresholds: 85% line, 75% branch. "new" means the file has no pre-change run and is judged against the thresholds.

| File | Status | Phase 0 line / branch | Final line / branch | Result |
|---|---|---|---|---|
| desktop/shared/protocol/v1-methods.ts | M | 100.00 / 100.00 | 100.00 / 100.00 | PASS, no drop |
| quicken_helper/sidecar/__init__.py | M | 100.00 / 100.00 | 100.00 / 100.00 | PASS, no drop |
| quicken_helper/sidecar/context.py | M | 100.00 / 100.00 | 100.00 / 100.00 | PASS, no drop |
| quicken_helper/sidecar/dispatcher.py | M | 100.00 / 100.00 | 100.00 / 100.00 | PASS, no drop |
| scripts/privacy/sources.py | M | 100.00 / 100.00 | 100.00 / 100.00 | PASS, no drop |
| quicken_helper/credentials/__init__.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/credentials/keyring_store.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/credentials/policy.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/credentials/store.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/settings/__init__.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/settings/field_checks.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/settings/model.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/settings/paths.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/settings/store.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/settings/validation.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/sidecar/foundation_services.py | A | new | 97.44 / 100.00 | PASS |
| quicken_helper/sidecar/handlers_settings.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/storage/__init__.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/storage/catalog.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/storage/database.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/storage/engines.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/storage/errors.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/storage/migrations.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/storage/postgres_container.py | A | new | 99.12 / 95.00 | PASS |
| quicken_helper/storage/selection.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/storage/types.py | A | new | 100.00 / 100.00 | PASS |
| quicken_helper/storage/upsert.py | A | new | 100.00 / 100.00 | PASS |

Result: 27 of 27 PASS; repo-wide Python line 99.38% -> 99.46%, branch 97.76% -> 98.04%; Jest 100.00% / 100.00% unchanged. No failure.
