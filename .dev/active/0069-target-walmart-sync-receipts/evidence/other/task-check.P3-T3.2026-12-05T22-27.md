# Task check [P3-T3]

- Task: [P3-T3] register the six methods on the protocol surface (schemas, examples, dispatcher, TypeScript method map, main-only method set, tests).
- Timestamp: 2026-12-05T22-27
- Branch: feature/target-walmart-sync-receipts-69-r2
- Note: the edits were made by an earlier executor run that ended before this check; this run re-verified each edit named by the task text against the tree and found none missing, then ran the check below.

## Files

- Added: `contracts/sidecar-protocol/v1/methods/` six `orders.sync.*` / `orders.receipts.import` schema files (`$id` in the `session.load_qif` form; `not_imported_entry` with `additionalProperties: false` and `stated` as `decimal_or_null`; `finished_result` with `additionalProperties: false` for the two long-running methods).
- Added: `contracts/sidecar-protocol/v1/examples/` 14 files (request and response per method; `finished` for `orders.sync.submit` and `orders.receipts.import`, each with one not-imported entry; synthetic identifiers `SYN-ORDER-0002` and `receipt-` form).
- Added: `tests/desktop/contracts/order-sync-fixtures.ts` (this feature's typed fixtures, moved out of the contract test per the task text).
- Modified: `quicken_helper/sidecar/dispatcher.py` (`ORDER_SYNC_HANDLERS`, `RECEIPT_HANDLERS` merged into `Dispatcher._handlers`; 37 served names).
- Modified: `desktop/shared/protocol/v1-methods.ts` (`MethodMap`, `methodNameRecord`, `NotImportedEntry` and related types).
- Modified: `desktop/shared/ipc/channels.ts` (exported `MAIN_ONLY_METHODS`; `isRendererMethodName` uses the set).
- Modified tests: `tests/sidecar/sidecar_harness.py` (`D3_METHODS`), `tests/sidecar/test_sidecar_contract.py` (`LONG_RUNNING`, schema total, `drive_all_methods`, new `test_order_examples_are_synthetic_and_use_reserved_hosts`), `tests/sidecar/test_sidecar_dispatcher.py` (docstring count only), `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/main/ipc-handlers.test.ts` (adds the two main-only names; asserts `harness.request` not called).

## Literal counts (before -> after)

| Literal | Before | After |
|---|---|---|
| Schema file total (`test_contract_completeness`) | 36 | 42 |
| `D3_METHODS` length / `expectedCount` | 31 | 37 |
| Renderer allowlist length (`channels.test.ts`) | 28 | 32 |
| Allowlist = `METHOD_NAMES.length - n` | 3 | 5 |

## File sizes (physical lines)

`desktop/shared/protocol/v1-methods.ts` 717; `tests/desktop/contracts/protocol-v1.contract.test.ts` 638; `tests/sidecar/test_sidecar_contract.py` 592; `tests/desktop/contracts/order-sync-fixtures.ts` 109; `desktop/shared/ipc/channels.ts` 59. None exceeds 800.

## Static checks (changed files)

| Step | Command | Exit | Findings |
|---|---|---|---|
| Python format | `poetry run black --check <4 Python files>` | 0 | 0 (`4 files would be left unchanged.`) |
| Python lint | `poetry run ruff check --no-fix <4 Python files>` | 0 | 0 (`All checks passed!`) |
| Python type check | `poetry run pyright <4 Python files>` | 0 | `0 errors, 0 warnings, 0 informations` |
| TS format | `npx prettier --check <TS source and test files>` | 0 | 0 |
| TS lint | `npx eslint <TS source and test files>` | 0 | 0 |
| TS type check | `npm run typecheck` | 0 | 0 |

The contract JSON files are outside the `format:check` scope of `package.json` (`desktop`, `tests/desktop`, and config files); the existing contract files are not Prettier-formatted either, so no formatting step applies to them.

## Test selection

Rule (`### Test Selections`): a change under `contracts/sidecar-protocol/v1/` selects both contract suites; plus the mirrored tests of each changed production file and every test file that imports a changed module (`quicken_helper.sidecar.dispatcher`, `sidecar_harness`, `desktop/shared/protocol/v1-methods`, `desktop/shared/ipc/channels`, and fixture modules that import them). Selected as directories (a superset of the grep result).

| Suite | Command | Exit | Result |
|---|---|---|---|
| pytest | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar` | 0 | 577 passed, 0 failed |
| jest | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/contracts tests/desktop/shared tests/desktop/main tests/desktop/preload tests/desktop/renderer/orders tests/desktop/renderer/merge tests/desktop/renderer/settings` | 0 | 54 suites, 481 tests passed, 0 failed |

Both contract suites (`tests/sidecar/test_sidecar_contract.py`, `tests/desktop/contracts/protocol-v1.contract.test.ts`) pass. `test_handshake_lists_sorted_d3_methods` passes against the updated `D3_METHODS` (each added name, `protocol_version` `1.0`).

## Scope check

- `git diff --name-status BASE -- contracts/sidecar-protocol/v1/` (BASE = merge base of `origin/epic/all-in-one-helper-integration` and `HEAD`): empty (no tracked file modified). Exit 0.
- `git status --porcelain -- contracts/sidecar-protocol/v1/`: 20 lines, every one `??` (added files only).

## Notes

- All example values are synthetic; host-like tokens end in `.invalid` (enforced by `test_order_examples_are_synthetic_and_use_reserved_hosts`).
- No suppression added. No #64 (child 3) file edited.

Result: PASS
