# Task Check — [P4-T2]

Timestamp: 2026-12-05T03-17
Command: sh SCRATCH/issue-64-tc-p4t2.sh (runs SCRATCH/issue-64-taskcheck-r1.sh py, then ts)
EXIT_CODE: 0
Output Summary: Python half: Black 0, Ruff 0 (All checks passed!), Pyright 0 (0 errors), pytest 424 passed, 0 failed. TypeScript half: Prettier 0, ESLint 0, typecheck 0, Jest 6 suites, 57 passed, 0 failed. `test_handshake_lists_sorted_d3_methods` passes again.

## Changed Files

- Contracts (new): `contracts/sidecar-protocol/v1/methods/orders.{get,list,match.list,match.pair,match.run,match.unpair}.schema.json`; thirteen `contracts/sidecar-protocol/v1/examples/orders.*.json` (six request, six response, `orders.match.run.finished.json`).
- Contracts (edited): `contracts/sidecar-protocol/v1/common.schema.json` (additive `$defs`: `decimal_or_null`, `orders_target_kind`, `orders_match_status`, `orders_transaction_key`, `orders_order_summary`, `orders_order_detail`, `orders_match_row`, `orders_review_row`, `orders_candidate_transaction`).
- Production: `desktop/shared/protocol/v1-methods.ts` (payload types, six `MethodMap` entries, six `methodNameRecord` keys).
- Tests: `tests/sidecar/sidecar_harness.py` (`D3_METHODS` 25 names, comment count), `tests/sidecar/test_sidecar_dispatcher.py` (docstring count only), `tests/sidecar/test_sidecar_contract.py` (`LONG_RUNNING`, `rglob` count 30, `Session` orders backend, `drive_all_methods`, docstrings), `tests/sidecar/test_sidecar_orders_schema.py` (new), `tests/desktop/contracts/protocol-v1.contract.test.ts` (six fixtures), `tests/desktop/shared/protocol/v1-methods.test.ts` (`expectedCount` 25), `tests/desktop/shared/ipc/channels.test.ts` (`toHaveLength` 22).

## Selection and Rule

Rule: tests that import or name a changed module, plus the contract tests for the changed contract paths.

- pytest: all sixteen `tests/sidecar/test_*.py` files (each imports `sidecar_harness.py` or reads the contract tree).
- Jest: `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, and the direct importers of `v1-methods.ts`: `tests/desktop/main/json-rpc-client.test.ts`, `tests/desktop/renderer/merge/TransactionMatchView.errors.test.tsx`, `tests/desktop/renderer/merge/useSidecarTask.test.tsx`.

## Steps

| Step | Command | EXIT_CODE |
|---|---|---|
| Format (Python) | `env -u VIRTUAL_ENV poetry run black --check <py files>` | 0 |
| Lint (Python) | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <py files>` | 0 |
| Type check (Python) | `env -u VIRTUAL_ENV poetry run pyright <py files>` | 0 |
| Tests (pytest) | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest -n auto <selection>` | 0 |
| Format (TS) | `npx prettier --check <ts files>` | 0 |
| Lint (TS) | `npx eslint <ts files>` | 0 |
| Type check (TS) | `npm run typecheck` | 0 |
| Tests (Jest) | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest <selection>` | 0 |

## Restart

The first pass failed formatting only (Black reformatted `tests/sidecar/test_sidecar_contract.py`; Prettier reformatted `desktop/shared/protocol/v1-methods.ts`); all tests passed in that pass. The formatters were applied and the check restarted from step 1; the pass above is clean. Launcher exit 75 queue timeouts (lock held by other repositories) were retried.

## Acceptance

- `git diff --name-status BASE -- contracts/sidecar-protocol/v1/methods contracts/sidecar-protocol/v1/examples` (BASE = merge base of `origin/epic/all-in-one-helper-integration` and `HEAD`): empty output; no pre-existing method or example file is modified or deleted.
- `git status --porcelain` of the same folders: exactly 19 `??` entries, the six `orders.` method schemas and the thirteen `orders.` examples.
- The `common.schema.json` diff removes no line.
