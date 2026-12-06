# Task Check: P1-T9 (remediation cycle 2, #70)

Timestamp: 2026-12-06T01-42
Head: cfd0462426c46aec1659632aa84ffccf659f8ec2 (pre-merge head; merge in progress, no unmerged path)

## Count pins

| Pin | Test and file | This branch | Integration tip | Derived value | Derivation on the merged tree | Edited in |
|---|---|---|---|---|---|---|
| Schema-file count | `test_contract_completeness`, `tests/sidecar/test_sidecar_contract.py` | 48 | 51 | 57 | number of `*.schema.json` files under `contracts/sidecar-protocol/v1/` | P1-T6 (conflict hunk) |
| `expectedCount` | `METHOD_NAMES lists every v1 method`, `tests/desktop/shared/protocol/v1-methods.test.ts` | 43 | 45 | 51 | number of files in `contracts/sidecar-protocol/v1/methods/` | P1-T7 (conflict hunk) |
| Allowlist length | `isAllowedMethod accepts every allowlisted method`, `tests/desktop/shared/ipc/channels.test.ts` | 40 | 42 | 48 | the method-file count minus 3 | P1-T7 (conflict hunk) |
| Sidecar module count | `test_sidecar_modules_import_no_network_or_schema_module`, `tests/sidecar/test_sidecar_main.py` | 20 | 20 | 23 | number of `*.py` files in `quicken_helper/sidecar/` | this task; the file was not conflicted, because both sides changed 17 to 20 |
| Status listener count | `renders the Split review view with a region name distinct from the Orders review`, `tests/desktop/renderer/app.test.tsx` | test absent | 2 | 4 | listeners registered by the merged `App`: the status store and the adapters of the Convert, QDX Probe, and Grocery Report views; equal to the value the four other listener assertions of the file hold | this task; found by the first Jest run |

Pins checked and left unchanged:

- `D3_METHODS` (`tests/sidecar/sidecar_harness.py`) merged without a conflict and holds the names of both sides; `test_handshake_lists_sorted_d3_methods` and `test_contract_completeness` (which reads one schema file per name and rejects unexpected example files) pass.
- `test_sqlite_default_opens_default_file_and_reports_ready` (`tests/storage/test_storage_selection.py`) merged to categorization, grocery, orders, splits, core; this equals the packages of the merged `MIGRATION_PROVIDERS` sorted by package name, and the test passes.
- `tests/storage/test_storage_postgres_integration.py` merged to the same five packages in both of its tuples; no edit is needed. It is in the CI-only integration lane and was not run locally.
- The pins 6, 5, and 8 of `tests/sidecar/test_sidecar_contract.py` and the `ADDED_METHODS` length pin of 6 in `tests/desktop/contracts/protocol-v1.contract.test.ts` count this feature's methods only and are unchanged.

## Files this task edited

- `tests/sidecar/test_sidecar_main.py` (one pin).
- `tests/desktop/renderer/app.test.tsx` (one pin and its comment). The test of the integration tip is kept; only the pinned count reflects the merged view set.

## Commands (final pass, after the last edit)

| Command | EXIT_CODE | Result |
|---|---|---|
| `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 478 files would be left unchanged |
| `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | All checks passed! |
| `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings, 0 informations |
| `npm run format:check` | 0 | All matched files use Prettier code style! |
| `npm run lint` | 0 | no finding |
| `npm run typecheck` | 0 | no finding |
| `npm run lint:arch` | 0 | no dependency violations found (98 modules, 299 dependencies cruised) |
| `npm run build:renderer` | 0 | built |
| `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar tests/storage` | 0 | 899 passed |
| `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest` with `tests/desktop/contracts`, `tests/desktop/shared`, and the five `tests/desktop/renderer/app*.test.tsx` files | 0 | 14 suites passed; 51 tests passed |

## Earlier pass in this task

- First Jest run of the selection: exit 1, 1 failed and 50 passed. The failure was the status listener pin above (expected 2, received 4). It is a count pin of the integration tip that the merged view set changes; it does not change user-visible scope. The pin was set to 4 and every check was re-run.
- The first pytest run of the selection passed (899) after the sidecar module pin was set from the derivation, before any run.

## Selection rule

The selection is the one P1-T9 states: `tests/sidecar/`, `tests/storage/`, `tests/desktop/contracts/`, `tests/desktop/shared/`, and the five `tests/desktop/renderer/app*.test.tsx` files. The launcher excludes the integration and golden lanes.

Output Summary: five pins set from the merged tree (two outside the conflict list); every static step reports zero findings; pytest selection 899 passed; Jest selection 51 passed.
