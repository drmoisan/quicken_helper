# Remediation gate (cycle 1, [P1-T5])

Timestamp: 2026-12-04T22-45
Command: sh SCRATCH/issue-63-r1-gate.sh
EXIT_CODE: 0
Output Summary:
- Pass type: remediation gate (selection, coverage mode); Tier: CURRENT; Restart reason: none (one clean pass).
- Union rule: the union of the task selections of [P1-T1] to [P1-T4] (mirrored tests of each changed production file, every `tests/` file a Grep finds for `quicken_helper.settings.store`, `quicken_helper.storage.selection`, `quicken_helper.sidecar.foundation_services`, or `selection_fakes`, and each created or edited test file; the integration-lane file `tests/storage/test_storage_postgres_integration.py` excluded; [P1-T4] contributes no selected tests).
- Union: `tests/settings/test_settings_store.py`, `tests/storage/test_storage_postgres_container.py`, `tests/storage/test_storage_selection.py`, `tests/storage/test_storage_selection_identity.py`, `tests/storage/test_storage_selection_invalid_settings.py`, `tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_settings_handlers.py`, `tests/sidecar/test_sidecar_foundation_services.py`.

| Stage | Command | Exit code | Result |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | `237 files would be left unchanged.` (baseline 236; one new test file) |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | `All checks passed!` (0 findings; baseline 0) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | `0 errors, 0 warnings, 0 informations` (baseline 0) |
| Lock | `env -u VIRTUAL_ENV poetry check --lock` | 0 | 0 errors; the pre-existing dependency-table notice only (baseline identical) |
| TS format | `npm run format:check` | 0 | `All matched files use Prettier code style!` |
| TS lint | `npm run lint` | 0 | no problem |
| TS type check | `npm run typecheck` | 0 | no diagnostic |
| Architecture | `npm run lint:arch` | 0 | `no dependency violations found (57 modules, 157 dependencies cruised)` |
| Unit (union, coverage) | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <union> --cov=quicken_helper.storage.selection --cov=quicken_helper.settings.store --cov=quicken_helper.sidecar.foundation_services --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json` | 0 | `166 passed, 5 warnings`; 0 failures |
| Per-file coverage | `env -u VIRTUAL_ENV poetry run python SCRATCH/issue-63-r1-coverage.py` | 0 | see below |

Coverage helper output (85% line, 75% branch):

- `quicken_helper/storage/selection.py` line 100.00% branch 100.00% PASS (pre-cycle 100.00% / 100.00%)
- `quicken_helper/settings/store.py` line 100.00% branch 100.00% PASS (pre-cycle 100.00% / 100.00%)
- `quicken_helper/sidecar/foundation_services.py` line 97.44% branch 100.00% PASS (pre-cycle 97.37% / 100.00%; the two missed lines are the bodies of the production defaults `_new_database_id` and `_utc_now`, unchanged by this cycle)

Static findings are no worse than the [P0-T1] and [P0-T2] artifacts (all zero).
