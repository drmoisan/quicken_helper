# Scope Check — [P6-T4]

Timestamp: 2026-12-05T05-31
Command: sh SCRATCH/issue-64-scope-r1.sh (explicit `git add -- <plan paths>`; no `-A`, no `.`, no commit)
EXIT_CODE: 0
Output Summary: staging repeated after the final QA restart. Changed paths from `BASE` are exactly the plan's files plus `FEATURE`, `.claude/agent-memory/`, and the recorded test-support placements; the only changed path under `quicken_helper/storage/` or `quicken_helper/settings/` is `quicken_helper/storage/catalog.py`; the parser, dependency, and lock diff is empty; `common.schema.json` removes no line; staged and tree privacy scans exit 0 with zero findings; no data-file extension added; no suppression token; every new file is below 500 logical lines. The forbidden-token search matches three string literals of the import denylist in `test_matching_purity.py` (not uses; see below).

`BASE` is `git merge-base origin/epic/all-in-one-helper-integration HEAD`. The earlier pass of this check (stamp 2026-12-05T04-53, not recorded as an artifact) found two new test files at or above 500 lines; they were split and the loop restarted (`evidence/other/final-qa-restart.2026-12-05T05-18.md`).

## Pre-Staging Porcelain

The first staging pass had already staged the first-pass evidence (`A`/`M` entries); this listing is the state before the repeated staging.

```text
A  FEATURE/evidence/other/task-check.P5-T3.2026-12-05T04-33.md
A  FEATURE/evidence/qa-gates/coverage-per-file.2026-12-05T04-52.md
A  FEATURE/evidence/qa-gates/final-qc-jest.2026-12-05T04-49.md
A  FEATURE/evidence/qa-gates/final-qc-pytest.2026-12-05T04-52.md
A  FEATURE/evidence/qa-gates/final-qc-python-static.2026-12-05T04-40.md
A  FEATURE/evidence/qa-gates/final-qc-typescript-static.2026-12-05T04-40.md
A  FEATURE/evidence/qa-gates/phase-gate.P5.2026-12-05T04-39.md
M  FEATURE/plan.2026-12-03T12-07.md
M  FEATURE/spec.md
 M tests/desktop/renderer/orders/OrdersView.test.tsx
 M tests/sidecar/orders_harness.py
 M tests/sidecar/test_sidecar_handlers_orders.py
?? FEATURE/evidence/other/final-qa-restart.2026-12-05T05-18.md
?? FEATURE/evidence/qa-gates/coverage-per-file.2026-12-05T05-31.md
?? FEATURE/evidence/qa-gates/final-qc-jest.2026-12-05T05-20.md
?? FEATURE/evidence/qa-gates/final-qc-pytest.2026-12-05T05-31.md
?? FEATURE/evidence/qa-gates/final-qc-python-static.2026-12-05T05-18.md
?? FEATURE/evidence/qa-gates/final-qc-typescript-static.2026-12-05T05-18.md
?? tests/desktop/renderer/orders/OrdersView.pairing.test.tsx
?? tests/desktop/renderer/orders/ordersViewFixtures.ts
?? tests/sidecar/test_sidecar_handlers_orders_match.py
```

The P0 to P5 work is committed on the branch (HEAD `feat(orders): add sidecar orders methods, contracts, and Orders view (P4-P5) for #64`), so `git diff --cached --name-status` against HEAD lists only this run's evidence, the plan and spec check-offs, and the six split test files; `git diff --cached --name-status BASE` lists the whole change set.

## `git diff --cached --name-status` (against HEAD)

```text
A  FEATURE/evidence/other/final-qa-restart.2026-12-05T05-18.md
A  FEATURE/evidence/other/task-check.P5-T3.2026-12-05T04-33.md
A  FEATURE/evidence/qa-gates/coverage-per-file.* (two passes)
A  FEATURE/evidence/qa-gates/final-qc-jest.* (two passes)
A  FEATURE/evidence/qa-gates/final-qc-pytest.* (two passes)
A  FEATURE/evidence/qa-gates/final-qc-python-static.* (two passes)
A  FEATURE/evidence/qa-gates/final-qc-typescript-static.* (two passes)
A  FEATURE/evidence/qa-gates/phase-gate.P5.2026-12-05T04-39.md
M  FEATURE/plan.2026-12-03T12-07.md
M  FEATURE/spec.md
A  tests/desktop/renderer/orders/OrdersView.pairing.test.tsx
M  tests/desktop/renderer/orders/OrdersView.test.tsx
A  tests/desktop/renderer/orders/ordersViewFixtures.ts
M  tests/sidecar/orders_harness.py
M  tests/sidecar/test_sidecar_handlers_orders.py
A  tests/sidecar/test_sidecar_handlers_orders_match.py
```

## Change Set from `BASE` (`git diff --cached --name-status BASE`), outside `FEATURE`

- `.claude/agent-memory/`: `M atomic-executor/MEMORY.md`, `A atomic-executor/project_storage_catalog_registration.md`, `M atomic-planner/feedback_plan_design_traps.md` (permitted area).
- Documentation and configuration: `M CLAUDE.md`, `M docs/README.md`, `M jest.config.cjs`.
- Contracts: `M contracts/sidecar-protocol/v1/common.schema.json`; `A` six `methods/orders.*.schema.json`; `A` thirteen `examples/orders.*.json`. No pre-existing method or example file is modified or deleted.
- TypeScript production: `A desktop/renderer/orders/{OrdersView.tsx, ordersFormat.ts, ordersReducer.ts, sources.ts}`; `M desktop/renderer/app.tsx`, `M desktop/renderer/merge/useSidecarTask.ts`, `M desktop/shared/protocol/v1-methods.ts`.
- Python production: `A` the sixteen `quicken_helper/orders/` files; `A quicken_helper/sidecar/handlers_orders.py`, `A payloads_orders.py`; `M quicken_helper/sidecar/__init__.py`, `context.py`, `dispatcher.py`; `M quicken_helper/storage/catalog.py`.
- Tests (TypeScript): `M tests/desktop/contracts/protocol-v1.contract.test.ts`, `M tests/desktop/renderer/app.test.tsx`, `A tests/desktop/renderer/orders/{OrdersView.test.tsx, OrdersView.pairing.test.tsx, ordersViewFixtures.ts, ordersFormat.test.ts, ordersReducer.test.ts, sources.test.ts}`, `M tests/desktop/shared/ipc/channels.test.ts`, `M tests/desktop/shared/protocol/v1-methods.test.ts`, `M tests/desktop/support/fake-quicken-helper-api.ts`.
- Tests (Python): `A tests/orders/` (conftest, strategies, `match_strategies.py`, `fake_clock.py`, eleven test modules) and `A tests/orders/matching/` (five test modules); `A tests/sidecar/orders_harness.py`, `test_sidecar_handlers_orders.py`, `test_sidecar_handlers_orders_match.py`, `test_sidecar_orders_schema.py`, `test_sidecar_payloads_orders.py`; `M tests/sidecar/sidecar_harness.py`, `test_sidecar_contract.py`, `test_sidecar_dispatcher.py`, `test_sidecar_main.py`; `M tests/storage/test_storage_catalog.py`, `test_storage_postgres_integration.py`, `test_storage_selection.py`.

Test-support files not named verbatim in the plan, each a file-size placement of plan content: `tests/orders/fake_clock.py` ([P2-T2] task check), `tests/orders/match_strategies.py` ([P3-T1] task check), `tests/sidecar/test_sidecar_handlers_orders_match.py`, `tests/desktop/renderer/orders/OrdersView.pairing.test.tsx`, and `tests/desktop/renderer/orders/ordersViewFixtures.ts` (final QA restart record). No path outside the plan's areas changes.

`git diff --name-status BASE` (worktree) equals the cached list; `git status --porcelain` after staging shows only `A`/`M` index entries (no unstaged or untracked path).

## Parser, Dependency, and Lock Diff (S-10, S-39)

`git diff --name-only BASE -- quicken_helper/data_model/qif_parsers_emitters/ pyproject.toml poetry.lock package.json package-lock.json`: empty (EXIT_CODE 0).

## Storage and Settings

`git diff --cached --name-only BASE -- quicken_helper/storage quicken_helper/settings`: `quicken_helper/storage/catalog.py` only.

## `common.schema.json` (S-31)

The diff adds one `+    },` line that closes the former last `$defs` entry (`storage_status`) followed by the new defs `decimal_or_null`, `orders_target_kind`, `orders_match_status`, `orders_transaction_key`, `orders_order_summary`, `orders_order_detail`, `orders_match_row`, `orders_review_row`, `orders_candidate_transaction`. Removed lines: none. The former closing `    }` of `storage_status` is retained as the closing brace of `orders_candidate_transaction`; git reports it as context.

## Privacy Scans (S-40 staged and tree legs, U-15)

| Mode | Command | EXIT_CODE | Findings |
|---|---|---|---|
| staged | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode staged` | 0 | PRV001 to PRV012 all 0; baselined 0; stale 0 |
| tree | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree` | 0 | PRV001 to PRV012 all 0; baselined 3; stale 0 |

Owner patterns are not supplied locally (generic rules only). The range-mode leg needs the commit; it is owned by the committing orchestrator and repeated by the integration `Privacy scan` job (pending integration CI).

## Data-File Extensions

Search of added paths for `.qif`, `.csv`, `.db`, `.sqlite`: no match.

## Forbidden Test Tokens (S-41)

Search of added test files for `tmp_path`, `tempfile`, `sleep(`, `subprocess`, `socket`, `setTimeout`:

```text
tests/orders/matching/test_matching_purity.py:37:    "socket",
tests/orders/matching/test_matching_purity.py:38:    "subprocess",
tests/orders/matching/test_matching_purity.py:40:    "tempfile",
```

These are string literals in the import denylist that `test_pure_modules_import_no_storage_or_io` asserts the pure modules never import; the test parses source with `ast` and imports none of these modules. No added test file creates a temporary file, sleeps, opens a socket, or starts a subprocess.

## Suppression Tokens

Search of added files for `noqa`, `type: ignore`, `eslint-disable`, `@ts-`: no match.

## Logical Line Counts

Every new file is below 500 logical lines; the largest new files are `quicken_helper/orders/repository.py` (488), `tests/sidecar/test_sidecar_handlers_orders.py` (463), `tests/orders/matching/test_orders_match_service.py` (451). Modified files at or above 500: `contracts/sidecar-protocol/v1/common.schema.json` (1136, JSON contract data, 774 at `BASE`), `tests/desktop/contracts/protocol-v1.contract.test.ts` (555), `desktop/shared/protocol/v1-methods.ts` (514), `tests/sidecar/sidecar_harness.py` (502); each is below the 800-line hard limit except the JSON schema, which is contract data rather than production code, test code, or a script, and is not covered by the file-size tiers. Full counts are in the script output under SCRATCH.
