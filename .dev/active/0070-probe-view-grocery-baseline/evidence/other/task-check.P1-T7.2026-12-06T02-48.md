# Task Check: [P1-T7] Count pins and deferred checks (cycle 3)

Timestamp: 2026-12-06T02-48
Command: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright ; npm run format:check ; npm run lint ; npm run typecheck ; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar tests/storage tests/grocery/test_grocery_migrations.py ; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/contracts tests/desktop/shared tests/desktop/renderer/app tests/desktop/renderer/probe/probeApiAdapter.test.ts
EXIT_CODE: 0
Head: 687716065fe7bcbc45aa7020b5471b7c8e9c544d (pre-merge head; merge in progress, no unmerged path)
Output Summary:

## Pins

| Pin | Branch | Tip | `OLD_BASE` | Derived | Derivation on the merged tree |
|---|---|---|---|---|---|
| Schema-file pin of `test_contract_completeness` (`tests/sidecar/test_sidecar_contract.py`) | 57 | 57 | 51 | 63 | number of `*.schema.json` files under `contracts/sidecar-protocol/v1/`; both parents held 57, so the pin merged without a conflict at a wrong value |
| `expectedCount` of the `METHOD_NAMES` count test (`tests/desktop/shared/protocol/v1-methods.test.ts`) | 51 | 51 | 45 | 57 | number of files in `contracts/sidecar-protocol/v1/methods/`; merged without a conflict at a wrong value |
| Allowlist length pin of `isAllowedMethod accepts every allowlisted method` (`tests/desktop/shared/ipc/channels.test.ts`) | 48 | 46 | 42 | 52 | 57 minus the 5 entries of `MAIN_ONLY_METHODS` in the merged `desktop/shared/ipc/channels.ts`; set in P1-T5 inside the conflict hunk |
| Allowlist subtrahend of `renderer allowlist equals method map keys minus main-only methods` (`protocol-v1.contract.test.ts`) | 3 | 5 | 3 | 5 | number of entries of `MAIN_ONLY_METHODS`; the tip's value is kept |
| File-count pin of `test_sidecar_modules_import_no_network_or_schema_module` (`tests/sidecar/test_sidecar_main.py`) | 23 | 24 | 20 | 27 | number of `*.py` files in `quicken_helper/sidecar/`; set in P1-T4 inside the conflict hunk |
| Position pins of the grocery provider (`tests/grocery/test_grocery_migrations.py`: slice bound and index) | 4 | absent | absent | 5 | index of `grocery_migrations.register` in the merged `MIGRATION_PROVIDERS` (six entries, grocery last) |
| `statusListeners.size` pins of `tests/desktop/renderer/app.test.tsx` (four assertions) | 4 | 2 | 2 | 4 | listeners the merged `App` registers: the status store and the Convert, QDX Probe, and Grocery Report adapters; the tip's retailer panels subscribe through `onRetailerSyncStatus` and add none. Confirmed by the passing Jest selection |
| `ADDED_METHODS` length (Python and TypeScript) and the 5 and 8 of `test_grocery_money_fields_reference_decimal` | 6, 5, 8 | absent | absent | 6, 5, 8 | count this feature's methods only; unchanged |
| `D3_METHODS` (`tests/sidecar/sidecar_harness.py`) | 51 names | 51 names | 45 | 57 names | equals the stems of the 57 method schema files; `test_handshake_lists_sorted_d3_methods` and `test_contract_completeness` pass |
| `methods` array of `examples/system.handshake.response.json` | branch array | equal to `OLD_BASE` | base array | branch array, unchanged | the tip did not change the file since `OLD_BASE`, so the sorted union of both parents' arrays is this branch's array. The example does not list the `review.*`, `orders.sync.*`, or `orders.receipts.import` methods on either parent; no test compares it with the method table. Recorded as an epic hand-off, not changed here |
| Expected versions of `test_sqlite_default_opens_default_file_and_reports_ready` | 5 packages | 5 packages | 4 | 6 packages | auto-merged to categorization, grocery, orders, orders.adapters, splits after the core package, which equals the packages of the merged `MIGRATION_PROVIDERS` in sorted order; passes |
| Expected versions of `test_postgres_migrations_apply_once` (CI-only lane) | 5 | 5 | 4 | 6 | auto-merged to the same six packages in both tuples; read, not run locally |

Counts stated in comments and titles were aligned with the derived values: the test title in `v1-methods.test.ts` (the tip's `fifty-one` is now `fifty-seven`), the docstring of `test_handshake_lists_sorted_d3_methods`, and the comment of the grocery slice.

## Fix made in this task

- `npm run typecheck` first failed with TS2739 in `tests/desktop/renderer/probe/probeApiAdapter.test.ts`: the hand-built `QuickenHelperApi` of `bridgeWithDialogs` lacked the members `retailerSync` and `onRetailerSyncStatus` that the integration tip added to the interface. The two members are now taken from the fake, as the tip did in `convertApiAdapter.test.ts`. This changes no user-visible scope. All static steps were then re-run.

## Static steps on the merged tree (final pass)

| Step | Exit | Findings |
|---|---|---|
| Black (check) | 0 | 0 (526 files would be left unchanged) |
| Ruff (`--no-fix`) | 0 | 0 (All checks passed) |
| Pyright | 0 | 0 errors, 0 warnings, 0 informations |
| `format:check` | 0 | 0 |
| `lint` | 0 | 0 |
| `typecheck` | 0 | 0 (after the fix above) |

## Test selection

Rule: the test folders of the conflicted files, the checked auto-merged files, and the files this task edited.

- pytest (`tests/sidecar`, `tests/storage`, `tests/grocery/test_grocery_migrations.py`, one `-n auto` run through the launcher, integration and golden lanes excluded): exit 0, 1003 passed, 0 failed. Log `SCRATCH/issue-70-r3-p1t7-pytest.log`.
- Jest (`tests/desktop/contracts`, `tests/desktop/shared`, the `tests/desktop/renderer/app*.test.tsx` files, and `probeApiAdapter.test.ts`, through the launcher, which loads `jest.config.cjs`): exit 0, 17 suites passed, 102 tests passed, 0 failed. Log `SCRATCH/issue-70-r3-p1t7-jest.log`.

## Files edited in this task

- `tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_dispatcher.py`, `tests/grocery/test_grocery_migrations.py`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/renderer/probe/probeApiAdapter.test.ts`.
