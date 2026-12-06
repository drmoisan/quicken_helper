# Task Check P3-T2

Timestamp: 2026-12-05T22-31
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar/test_sidecar_contract.py tests/sidecar/test_sidecar_contract_review.py tests/sidecar/test_sidecar_dispatcher.py tests/sidecar/test_sidecar_handlers_review.py; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/contracts/protocol-v1.contract.test.ts tests/desktop/contracts/protocol-v1-review.contract.test.ts tests/desktop/shared/protocol/v1-review.test.ts tests/desktop/shared/protocol/v1-methods.test.ts tests/desktop/shared/ipc/channels.test.ts
EXIT_CODE: 0
Output Summary: pytest 189 passed, 0 failed; Jest 5 suites, 20 tests passed, 0 failed. Black, Ruff, and Pyright clean on the changed Python files; Prettier check, ESLint, `tsc --noEmit` (0 errors), and dependency-cruiser (0 violations) clean.

## Changed files

- quicken_helper/sidecar/dispatcher.py (import, `**REVIEW_HANDLERS`, `review.*` in the module docstring enumeration)
- contracts/sidecar-protocol/v1/review.schema.json (new: `flag_reason`, `split_mode` as a `$ref` to `common.schema.json#/$defs/splits_mode`, `review_state`, `review_split`, `review_item`, `review_row`, `row_result`)
- contracts/sidecar-protocol/v1/methods/review.*.schema.json (7 new)
- contracts/sidecar-protocol/v1/examples/review.*.json (14 request and response examples plus `review.splits.build.finished.json`)
- tests/sidecar/review_methods.py (new, `REVIEW_METHODS`)
- tests/sidecar/sidecar_harness.py (`*REVIEW_METHODS` in `D3_METHODS`, length 44)
- tests/sidecar/review_harness.py (`ContractReviewer`)
- tests/sidecar/test_sidecar_contract.py (`LONG_RUNNING` gains `review.splits.build`, schema count 50, `Session.reviewer` and `review_repository`, `drive_all_methods` calls the reviewer drive)
- tests/sidecar/test_sidecar_contract_review.py (new, six named tests)
- tests/sidecar/test_sidecar_handlers_review.py (one parametrized test added: `test_set_split_mode_maps_settings_failures`; see Note)
- desktop/shared/protocol/v1-review.ts (new), desktop/shared/protocol/v1-methods.ts (import, `extends ReviewMethodMap`, `...REVIEW_METHOD_NAME_RECORD`, `splits.mode` typed `SplitMode`)
- jest.config.cjs (`reviewProductionFiles` with `desktop/shared/protocol/v1-review.ts`)
- tests/desktop/shared/protocol/v1-review.test.ts (new), tests/desktop/contracts/reviewFixtures.ts (new), tests/desktop/contracts/protocol-v1.contract.test.ts (import and spread), tests/desktop/contracts/protocol-v1-review.contract.test.ts (new)
- tests/desktop/shared/protocol/v1-methods.test.ts (`expectedCount` 37 to 44), tests/desktop/shared/ipc/channels.test.ts (length 34 to 41)

## Selection

Rule: the plan's P3-T2 acceptance selection (the Python contract, contract-review, and dispatcher test files and the five Jest files), plus `tests/sidecar/test_sidecar_handlers_review.py`, which this task edited.

## Commands

| Step | Command | EXIT_CODE | Findings |
|---|---|---|---|
| Python format | env -u VIRTUAL_ENV poetry run black --check (7 changed Python files) | 0 | 0 |
| Python lint | env -u VIRTUAL_ENV poetry run ruff check --no-fix (same files) | 0 | 0 |
| Python type check | env -u VIRTUAL_ENV poetry run pyright (same files) | 0 | 0 errors |
| TS format | npm run format:check | 0 | 0 |
| TS lint | npm run lint | 0 | 0 |
| TS type check | npm run typecheck | 0 | 0 errors (the fixtures cover every method) |
| Architecture | npm run lint:arch | 0 | 0 violations |
| pytest selection | launcher pytest (4 files) | 0 | 189 passed |
| Jest selection | launcher jest (5 files) | 0 | 20 passed |

Line counts: `v1-methods.ts` 757 (at or below 800); `protocol-v1.contract.test.ts` 649 (below 700).

## Note

A debugging coverage run of the handler tests showed `handle_set_split_mode`'s two settings-failure branches uncovered. Because P5-T2 holds the repo-wide Python figures at the P0-T4 level, one parametrized test (`test_set_split_mode_maps_settings_failures`: a `SettingsValidationError` maps to -32602 `changes.splits.mode`, a `SettingsIOError` to -32003) was added within this task; `handlers_review.py` then measured 100% lines and branches in that debugging run (not gate evidence). Generated contract files were written by a helper script under `SCRATCH`.
