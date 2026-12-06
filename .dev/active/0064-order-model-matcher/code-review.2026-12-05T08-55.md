# Code Review: Order Model and Matcher (#64)

---

**Review Date:** 2026-12-05
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0064-order-model-matcher`
**Base Branch:** `origin/epic/all-in-one-helper-integration` at `8145e0421efb369615de4185337fcf3aadf2d78f` (merge base of the reviewed head and the integration tip)
**Head Branch:** `feature/order-model-matcher-64-r2` at `0e1d09f0c90a77fc287f00e8629d2e78ddb327e7`
**Review Type:** Full re-review after remediation cycle 2 (fan-in merge `69299ad` of the integration tip carrying #67). Prior full review `code-review.2026-12-05T07-35.md` at `f429bfa`; delta review `code-review.2026-12-05T07-55.md`.

---

## Executive Summary

The branch adds epic #62 child 3: the order model, order persistence, the pure matcher, six `orders.*` sidecar methods with contracts, and the Orders view. Against the integration tip, `git diff 8145e04...0e1d09f` lists 218 files (97 outside `.dev/` and `.claude/`). Cycle 2 merged `8145e04` into the branch as `69299ad` (parents `797251f` and `8145e04`) and resolved nine conflicted files; `ae31c72` adds feature-folder evidence and `0e1d09f` adds agent-memory notes only.

The reviewer checked the merge resolution file by file against both parents. Both features survive: no registration is lost, no key is duplicated, and every count pin matches the merged tree. The six executor deviations are non-blocking. No Blocker and no Major finding.

**What changed in cycle 2:**
The merge resolution of `contracts/sidecar-protocol/v1/common.schema.json`, `desktop/renderer/app.tsx`, `desktop/shared/protocol/v1-methods.ts`, `jest.config.cjs`, `quicken_helper/sidecar/context.py`, `quicken_helper/sidecar/dispatcher.py`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/sidecar/test_sidecar_contract.py`, and `tests/sidecar/test_sidecar_dispatcher.py`; count-pin updates in `tests/sidecar/sidecar_harness.py`, `tests/sidecar/test_sidecar_main.py`, `tests/desktop/shared/protocol/v1-methods.test.ts`, and `tests/desktop/shared/ipc/channels.test.ts`.

**Top 3 risks:**
1. The orders migrations have not run on PostgreSQL; `test_postgres_migrations_apply_once` runs in the integration lane only (pending integration CI).
2. Later fan-in merges of #65 to #70 will hit the same shared surfaces (handler table, `MethodMap`, `$defs`, count pins); auto-merged count pins can be wrong without a textual conflict.
3. The `CCard` sign convention (OD1) is not verified against a real export (recorded residual risk in the spec).

**PR readiness recommendation:** **Ready** — no blocking finding.

---

## Merge Resolution Verification

| Surface | Requirement | Result | Evidence |
|---|---|---|---|
| `quicken_helper/sidecar/dispatcher.py` handler table | `**ORDERS_HANDLERS` and `**CATEGORY_HANDLERS` both registered | ✅ PASS | `git diff 8145e04 69299ad`: one added import and one added `**ORDERS_HANDLERS` line; `CATEGORY_HANDLERS` kept. Handler keys are disjoint (`orders.*` vs `categories.*`), so the dict merge drops nothing. |
| Dispatcher docstrings | Merged count 31 | ✅ PASS | Module docstring "31 served names ... six `categories.*` methods, and the six `orders.*` methods"; `_handlers: The 31 served methods by name.` |
| `quicken_helper/sidecar/context.py` | Both factories and both state fields | ✅ PASS | `SidecarServices.orders_backend` and `.open_category_services`; `SidecarState.orders_backend` with `require_orders` and `drop_orders_backend`, and `.categories`; docstrings list all four. 116/116 lines, 10/10 branches. |
| `handlers_settings.py` interaction | `settings.update` invalidation still correct with categories present | ✅ PASS | The drop of the orders backend is unchanged. `categories.binding._EngineVersionStore` resolves the storage engine per operation, so the category services follow a storage change without a drop; no new stale-cache path is created by the merge. |
| `desktop/shared/protocol/v1-methods.ts` | `MethodMap` and `METHOD_NAMES` hold both sets and both type groups | ✅ PASS | 31 `MethodMap` keys (lines 403-525) and 31 `METHOD_NAMES` entries, sorted; `tsc` 0 errors; `method map keys equal the method schema files` passes. |
| Renderer allowlist | Both sets allowed | ✅ PASS | `RENDERER_METHOD_ALLOWLIST` is derived from `METHOD_NAMES` minus `system.*` (3), so 28 entries; `channels.test.ts` pins 28. |
| `common.schema.json` | Every `$defs` entry of both sides, complete and valid | ✅ PASS | Reviewer script: #64 side 35 keys, #67 side 31 keys, merged 40 = union; no entry differs from its side's value; 0 duplicate keys; top-level keys equal the #64 side. |
| `desktop/renderer/app.tsx` | Imports and renders `OrdersView` and `SettingsViewHost` | ✅ PASS | `OrdersView` inside `MergeApiProvider` after `MergeView`; `SettingsViewHost` after the provider; doc comment names the Convert, Merge, and Orders views and the settings view. 22/22 lines, 14/14 branches. |
| `jest.config.cjs` | Both production-file lists spread into `perFileThresholds` | ✅ PASS | `ordersProductionFiles` (4) and `settingsProductionFiles` (7) both spread; no ignore pattern added. |
| `tests/sidecar/test_sidecar_contract.py` | `Session` supplies both factories; `drive_all_methods` sends every method | ✅ PASS | `orders_backend=lambda: self.orders.backend`, `open_category_services=CategoryServicesFactory()`; six `categories.*` and six `orders.*` sends with the orders `target`; schema-file count pin 36 equals `rglob("*.schema.json")` on the tree (31 method schemas + 5 shared). |
| `tests/sidecar/sidecar_harness.py` | `D3_METHODS` lists 31 sorted names | ✅ PASS | Comment and list updated; six `orders.*` names inserted in sorted position. |
| `tests/sidecar/test_sidecar_main.py` | Sidecar module count | ✅ PASS | Pin 15 equals the 15 `.py` files in `quicken_helper/sidecar/`. |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` | Fixtures of both sides | ✅ PASS | `methodFixtures` holds the six `categories.*` and six `orders.*` fixtures; allowlist assertion `METHOD_NAMES.length - 3`. |
| `tests/desktop/shared/protocol/v1-methods.test.ts` | Count pin | ✅ PASS | `METHOD_NAMES lists the thirty-one v1 methods`, `expectedCount = 31`. |
| Conflict markers | None left | ✅ PASS | `git grep` for marker lines outside `.dev/` at `0e1d09f`: 0 matches. |
| Post-merge commits | No product change after the gated head | ✅ PASS | `git diff --name-only 69299ad 0e1d09f` lists feature-folder and agent-memory Markdown only. |

---

## Executor Deviation Classification

| # | Deviation | Classification | Reason |
|---|---|---|---|
| D1 | Prettier mismatch in `contracts/sidecar-protocol/v1/common.schema.json` | Non-blocking | `npx prettier --check` reports differences on the file at the merge base `e206667`, at `797251f`, at `8145e04`, and at `69299ad`, so it is pre-existing on every side. The path is not in the `format:check` script's path list, so no gate applies. Reformatting would add unrelated churn to a shared contract file. |
| D2 | Trailing whitespace brought in by the integration side | Non-blocking | `git diff --check 797251f 69299ad` reports only Markdown hard-break spaces in #67 audit files, one #67 evidence line, and one line of `quicken_helper/categories/data/categories-definition.xml`, all #67 content. The #64 product files carry none; the merged `common.schema.json` has 0 trailing-whitespace lines. |
| D3 | `common.schema.json` is 1317 lines | Non-blocking, no finding | The file-size policy covers the code extensions listed in `.claude/rules/general-code-change.md`; `.json` is not one of them. |
| D4 | Launcher queue-timeout retries | Non-blocking | Exit 75 is the launcher's queue timeout while another repository held the machine lock; the recorded runs completed with exit 0 and the retries are recorded in `phase-gate.P1.2026-12-05T08-32.md` and `final-qc-pytest.2026-12-05T08-37.md`. No test failure was retried. |
| D5 | Docstring addition | Non-blocking | The `Session` docstring in `tests/sidecar/test_sidecar_contract.py` adds one sentence naming the `open_category_services` factory; it is accurate and required by the docstring policy once the field was added. |
| D6 | Planner memory restore | Non-blocking | `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md` at `69299ad` keeps both sides' bullets (the #67 G11 bullet and the #64 storage-catalog bullet); `0e1d09f` adds one bullet on fan-in count pins. Neutral tone, no personal data. |

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `tests/` (suite configuration) | no root `tests/conftest.py` | Carried from the prior review: no suite-level guard keeps unit tests away from the host data directory. The merge adds a second lazily built service (`open_category_services`) whose default also reaches `default_foundation()`. | Add an autouse session fixture that sets `QUICKEN_HELPER_DATA_DIR` to a synthetic path that cannot be created; track as an epic follow-up. | A guard turns an isolation regression into a test failure. | `code-review.2026-12-05T07-35.md`; `categories/binding.py` line 173-175 |
| Minor | `quicken_helper/sidecar/handlers_orders.py` | `_manual_error` | Carried: target refusals are answered with an empty `data.param`. | Name a request field. | Unchanged. | `code-review.2026-12-05T06-08.md` |
| Nit | `quicken_helper/sidecar/handlers_orders.py` | `handle_orders_get` | Carried: match and review tables read twice per request. | Read each list once. | Unchanged. | `code-review.2026-12-05T06-08.md` |
| Info | `.dev/active/0064-order-model-matcher/remediation-inputs.2026-12-05T07-47.md` | conflict excerpts | The file quotes conflict markers inside fenced blocks, so `git diff --check` over the branch reports "leftover conflict marker" for it. | None required; scope `--check` to product paths in later cycles. | Documentation content, not a merge defect. | `git diff --check 8145e04...0e1d09f` |
| Info | shared protocol surfaces | `dispatcher.py`, `v1-methods.ts`, `common.schema.json`, count pins | Each later epic child that adds methods will conflict on the same lines and change the same count pins from the same base value. | During each fan-in, derive every count pin from the merged tree (the executor's new planner-memory bullet records this). | Auto-merged pins can be wrong without a textual conflict. | `remediation-inputs.2026-12-05T07-47.md`, `### Semantic conflicts in auto-merged text` |

No Blocker and no Major finding. No covered file at or above 700 logical lines (largest changed covered file `tests/desktop/contracts/protocol-v1.contract.test.ts` at 626), so there is no file-size Warning row.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- The resolution of `context.py` keeps the #64 orders block and the #67 `categories` field side by side in declaration order with docstring entries for each, and adds no behavior.
- `dispatcher.py` changes only the import, the handler-table line, and the two count docstrings.
- The contract `Session` injects both lazily built services, so the contract test cannot reach host storage through either default.

#### Typing and API notes

- No public signature changed by the merge. `SidecarServices` gains the #67 field next to the #64 field; both have defaults, so callers that pass keywords are unaffected.

#### Error handling and logging

- Unchanged: `require_orders` maps `StorageUnavailableError` to -32002 and caches nothing on failure.

### TypeScript implementation audit

#### What changed well

- `app.tsx` keeps `OrdersView` inside the Merge port provider, which it requires, and `SettingsViewHost` outside it, as #67 placed it.
- The renderer allowlist is derived from `METHOD_NAMES`, so it needed no hand edit.

#### Type safety and maintainability

- No `any`, cast, or suppression added; `tsc` 0 errors.

#### Error handling and logging

- Unchanged.

---

## Test Quality Audit

The merge adds no test. Count pins and docstrings were updated in place to values derived from the merged tree; the sync check ran the union of both sides' test selections (1116 Python, 704 Jest), and the final QC ran both full suites (2649 and 720 passed).

### Reviewed test and QA artifacts

- `tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_dispatcher.py`, `tests/sidecar/sidecar_harness.py`, `tests/sidecar/test_sidecar_main.py`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`.
- `.dev/active/0064-order-model-matcher/evidence/qa-gates/phase-gate.P1.2026-12-05T08-32.md`, `final-qc-python-static.2026-12-05T08-33.md`, `final-qc-pytest.2026-12-05T08-37.md`, `final-qc-typescript-static.2026-12-05T08-37.md`, `final-qc-jest.2026-12-05T08-42.md`, `coverage-per-file.2026-12-05T08-42.md`, `privacy-scan.2026-12-05T08-42.md`, `self-review.2026-12-05T08-45.md`, `local-final-qc.2026-12-05T08-46.md`.

### Quality assessment prompts

- **Determinism:** fixed count values; no clock or random input added.
- **Isolation:** in-memory orders backend and category fakes in the contract `Session`.
- **Speed:** pytest 22 s; Jest about 5 s.
- **Diagnostics:** count assertions compare exact values; contract tests name the method on failure.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Reviewer range-mode privacy scan `8145e04` to `0e1d09f`: PRV001-PRV012 all 0; executor tree and staged scans 0 unbaselined. |
| No unsafe subprocess or command construction | ✅ PASS | No subprocess use in the resolution. |
| Input validation at boundaries | ✅ PASS | Unknown methods still -32601; both method sets validated by their handlers and schemas. |
| Error handling remains explicit | ✅ PASS | No exception handling changed. |
| Configuration / path handling is safe | ✅ PASS | `SidecarServices` defaults unchanged per field. |
| Synthetic data only | ✅ PASS | Fixtures use `example-retailer`, `SYN-ORDER-0001`, and generated keys; no `.qif`, `.csv`, `.db`, or `.sqlite` file in the diff. |

---

## Research Log

No external research was required.

---

## Verdict

The fan-in merge keeps the #64 orders surface and the #67 categories surface intact in every shared file, with count pins that match the merged tree and clean toolchains and coverage on the merged head. The six executor deviations are non-blocking. The change is ready for the child's DONE; the remaining notes are non-blocking.
