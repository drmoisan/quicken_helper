# Scope Check ([P6-T3])

Timestamp: 2026-12-06T00-06
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-69-scope.py (runs git diff --name-status BASE HEAD and git status --porcelain, classifies each path against the feature paths of the plan's `### Staging`, lists the contract-tree statuses, checks quicken_helper/orders and tests/orders for paths outside adapters/, counts logical lines of every new or modified non-Markdown file, Globs tests/**/test_*.py for duplicate basenames, searches new and changed test files for tmp_path, tmpdir, tempfile, time.sleep, setTimeout, Date.now, socket, urllib, and searches git diff BASE HEAD -- pyproject.toml jest.config.cjs for added omit, exclude, coveragePathIgnorePatterns lines)
EXIT_CODE: 1
Output Summary:
- BASE = 31e0ea028d6401993e8132d82cf971756691e0bc (merge base of origin/epic/all-in-one-helper-integration and HEAD 3eb3a20, after the integration sync), so the sibling issue 66 files are outside the diff.
- Exit code 1 is caused only by the eight `.claude/agent-memory/` paths listed below, which the script classifies as outside the `### Staging` feature paths. They are agent-memory notes committed with the work under the owner's standing rule that agent-memory changes are committed with the work; they are not production, test, contract, or configuration files. No other path lies outside the feature paths. Result: PASS with this recorded exception.
- Contract tree `contracts/sidecar-protocol/v1/`: 20 paths, all status `A` (6 method schemas, 14 examples). No pre-existing contract file is modified (S-PRO-3).
- `quicken_helper/orders/` and `tests/orders/` outside `adapters/`: none. No child 3 file is modified.
- File size: no file above 800 logical lines. Largest modified files: `desktop/shared/protocol/v1-methods.ts` 734 (advisory tier, after the integration-merge split), `tests/sidecar/test_sidecar_handlers_order_sync.py` 655, `tests/desktop/contracts/protocol-v1.contract.test.ts` 659, `tests/desktop/main/index.test.ts` 659, `tests/desktop/shared/retailer-sync/sync-state.test.ts` 629. Every new production module is below 500: largest `quicken_helper/orders/adapters/capture_orders.py` 466, `quicken_helper/orders/adapters/receipts/reconcile.py` 488, `quicken_helper/sidecar/order_sync_payloads.py` 461, `quicken_helper/orders/adapters/strict_readers.py` 459 (530 in pass 2; split in this phase, see `final-qc-python-static.2026-12-06T00-05.md`), `quicken_helper/sidecar/order_sync_handlers.py` 454, `desktop/shared/retailer-sync/sync-state.ts` 429. Modified (not new) `quicken_helper/sidecar/context.py` is 518, below 800.
- Duplicate test basenames under `tests/**/test_*.py`: none.
- Determinism and isolation tokens in new or changed test files: 2 matches, both in `tests/sidecar/test_sidecar_main.py` and neither a use: the module docstring sentence stating that no socket is used, and the `DENIED_MODULES` set that the test asserts the sidecar does not import (`socket`, `urllib`). No temporary file, sleep, timer, wall clock, or network use.
- Coverage exclusion lines added to `pyproject.toml` or `jest.config.cjs` against BASE: none.

## Paths outside the feature paths

- `.claude/agent-memory/atomic-executor/MEMORY.md` (M)
- `.claude/agent-memory/atomic-executor/project_jsdom_and_renderer_test_pitfalls.md` (A)
- `.claude/agent-memory/atomic-executor/project_order_model_no_review_flags.md` (A)
- `.claude/agent-memory/atomic-executor/project_order_sources_default_consumers.md` (A)
- `.claude/agent-memory/atomic-executor/project_pypdf_and_s106_pitfalls.md` (A)
- `.claude/agent-memory/atomic-executor/project_pytest_dir_after_file_collapse.md` (A)
- `.claude/agent-memory/atomic-planner/MEMORY.md` (M)
- `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md` (M)

## Literal counts

| Literal | Before ([P0-T4]) | After (merged head) | Change from this feature | Change from the sibling merge (issue 66) |
|---|---|---|---|---|
| Schema file total (`test_contract_completeness`) | 36 | 48 | +6 | +6 |
| `D3_METHODS` length | 31 | 43 | +6 | +6 |
| `expectedCount` of `METHOD_NAMES` | 31 | 43 | +6 | +6 |
| Renderer allowlist length (`channels.test.ts`) | 28 | 38 | +4 (two of the six are main-only) | +6 |
| Main-only offset (`protocol-v1.contract.test.ts`) | 3 | 5 | +2 (`orders.sync.submit`, `orders.sync.login_secret`) | 0 |
| Sidecar module count (`test_sidecar_modules_import_no_network_or_schema_module`) | 15 | 21 | +4 | +2 |
| Bridge members (`exposes exactly the eight members`) | 6 | 8 | +2 | 0 |
| Renderer-to-main channels (`registers exactly the five renderer-to-main channels`) | 4 | 5 | +1 | 0 |
| `MIGRATION_PROVIDERS` length | 2 | 4 | +1 (`sync_history_migrations.register`) | +1 (categorization) |
| Applied `schema_versions` | orders 1, storage 1 | categorization 1, orders 1, orders.adapters 1, storage 1 | + `quicken_helper.orders.adapters` 1 | + `quicken_helper.categorization` 1 |
