# Code Review: Target and Walmart Session Sync and Receipt Import (#69)

---

**Review Date:** 2026-12-06
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0069-target-walmart-sync-receipts`
**Base Branch:** `origin/epic/all-in-one-helper-integration` at merge base `31e0ea028d6401993e8132d82cf971756691e0bc`
**Head Branch:** `feature/target-walmart-sync-receipts-69-r3` at `1056fe684010433b5e4a6f612219b312220388ba`
**Review Type:** First full review (epic #62 child 7, fast mode, `child_ci: integration_only`, review mode concurrent; no pull request and no workflow run)

---

## Executive Summary

The branch adds epic #62 child 7. `git diff 31e0ea0...1056fe6` lists 238 files, 23326 insertions, and 527 deletions: 28 new and 3 modified Python production files, 24 new and 11 modified TypeScript production files (four of them type-only), 20 new contract JSON files, the `pypdf` dependency with its lock file, and tests, evidence, and agent-memory notes. The branch contains one `--no-ff` sync merge of the integration tip (issue #66), recorded in `evidence/other/integration-merge.2026-12-05T23-49.md`.

The reviewer read the stored-login path in full (`order_sync_login.py`, `login-fill.ts`), the submit handler of `order_sync_handlers.py`, the diffs of every modified production file (`index.ts`, `ipc-handlers.ts`, `channels.ts`, `json-rpc-client.ts`, `notification-forwarder.ts`, `useSidecarTask.ts`, `context.py`, `dispatcher.py`, `catalog.py`, `jest.config.cjs`, `pyproject.toml`), the adapters package initializers and the migration module, and the final-QC, coverage, scope, privacy, self-review, and acceptance-verification evidence. The code is typed, documented, and separated into pure modules and thin Electron or I/O wiring. The secret path is confined to the main process and never logged.

No Blocker. The findings are Minor, Nit, Info, and one advisory-tier Warning.

**Top 3 risks:**
1. Live-site correctness of the retailer profiles and payload key names is unverified (spec D5, risk K1); the first real sync may end in `error(no_expected_payload)` or `error(unknown_shape)`. This is a documented known risk, not an acceptance criterion.
2. The frozen sidecar has not been built with `pypdf` (risk K6); `Desktop packaging smoke` runs on the integration pull request only.
3. The `retailer_sync_history` migration has not run on PostgreSQL; the integration lane runs in CI only.

**PR readiness recommendation:** **Ready** — no blocking finding.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `desktop/main/index.ts` | `createRetailerSync`, `isFillOffered: () => true` | Non-blocking (recorded deviation). Every `login_required` status reports `fillOffered: true`, and every visible login page triggers an `orders.sync.login_secret` request, also when the opt-in is off or nothing is stored. No value is inserted in that case: `runLoginFill` returns `not_enabled` when the reply is not `{enabled: true, ...}`, and `read_login` returns `None` unless `store_password` is true and both values are stored. The renderer does not read `fillOffered`, so the field has no visible effect today. | Either derive `isFillOffered` from the last `orders.sync.status` result (`store_password && login_stored`), or document in `sync-state.ts` that `fillOffered` means "a fill will be attempted" rather than "a login is stored". | The status field name suggests a stored login exists; a later renderer change could display it. | `index.ts` lines 121-123; `login-fill.ts` lines 156-174; `order_sync_login.py` lines 151-174 |
| Minor | `quicken_helper/sidecar/order_sync_login.py` | `store_login` | Non-blocking. The opt-in is written before the two credential writes. When the vault write fails (`CredentialStoreUnavailableError`, mapped to -32002), `retailers.<id>.store_password` stays `true` with no stored login. The effect is limited: `login_stored` reports `false` and `read_login` returns `None`, so no fill happens. The order follows spec D3 ("sets `store_password` to `true`, then stores both values"), and the child 1 policy `set_retailer_password` needs the updated settings. | On a vault failure, reset the opt-in with a second `update_settings` call, or state the outcome in the spec. | The panel would show the option on without a stored login after a vault outage. | `order_sync_login.py` lines 122-124; spec `### Sidecar methods` `orders.sync.set_login` row |
| Nit | `quicken_helper/orders/adapters/receipts/reconcile.py`, `receipts/parser.py` | uncovered arcs | 2 statements and 8 branch arcs are uncovered (98.80% / 89.71% and 100% / 97.50%). Both files are above the thresholds. | Add a case for each remaining arc when the receipt grammar is next extended (risk K9). | Completeness of the reconciliation branches. | `coverage-per-file.2026-12-06T00-18.md`; `artifacts/python/coverage.json` |
| Info | `tests/` (pytest warnings) | suite-wide | `ResourceWarning: unclosed database` count rose from 60 at Phase 0 to 132; the executor attributes the class to garbage-collection timing and notes it existed at Phase 0. `default_sync_history` builds a repository per `orders.sync.submit` and `orders.sync.status` request over the shared orders database accessor, so it opens no engine of its own. | Track with the epic's existing data-directory and isolation follow-up. | A rise in unclosed-resource warnings can hide a real leak. | `final-qc-pytest.2026-12-06T00-18.md`; `context.py` `default_sync_history` |
| Info | `quicken_helper/orders/adapters/capture_orders.py` | new module | Recorded deviation: a module not named in the plan holds the capture parsing shared by Target and Walmart. It lies in the planned package, is 466 lines, and is at 100% / 100%. | None. | Avoids duplicating the parsing in two adapters. | `scope-check.2026-12-06T00-06.md` |
| Info | `desktop/main/json-rpc-client.ts`, `notification-forwarder.ts`, `desktop/renderer/merge/useSidecarTask.ts`, `desktop/main/retailers/capture-filter.ts`, `tests/desktop/support/` | recorded deviations | `handleLine` logs `length` instead of the line on both drop paths (addresses risk K8); the forwarder gains `forwardRetailerSyncStatus` for the spec channel `quicken-helper:retailer-sync-status`; `TaskMethod` gains `orders.receipts.import`; `capture-filter.ts` changed again in [P4-T6]; two test-support files added. Each is within the spec's intent and fully covered. | None. | Recorded for traceability. | diffs of the named files |
| Info | `desktop/shared/protocol/v1-categorize.ts` | integration merge | The sibling's categorize types moved out of `v1-methods.ts` during the integration sync and are re-exported by type, so the import surface of `v1-methods.ts` is unchanged. The file is type-only (no runtime declaration). | None. | Keeps `v1-methods.ts` below the 800-line hard limit. | `integration-merge.2026-12-05T23-49.md` |
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 734 logical lines: at or above the 700-line advisory tier. | Split the remaining method map into per-family type modules (as done for `v1-order-sync.ts` and `v1-categorize.ts`) before the next child adds methods. | The next children add methods to the same file. | reviewer logical line count |

No Blocker.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- Report and skip (OD-25) is implemented in one place: `not_imported.py` constructs an `Order` through the child 3 model or returns an entry with the failed check name and the stated amounts; no child 3 file is edited (`scope-check.2026-12-06T00-18.md`).
- `handle_sync_submit` parses every capture before the import service is called, so an unknown shape or rule stores no order; the failure path records the value-free shape report in the sync-history row and a warning log line, and returns only `{retailer, reason, rule}`.
- `sync_start` is read from the settings at call time, and the orders backend is taken through `SidecarState.require_orders`, which the #64 fix drops after a successful `settings.update`; the sync-history repository is built per request. The reviewer checked this path because the #64 review found a stale cached backend.
- `storage/catalog.py` imports only `sync_history_migrations`, and the adapters package `__init__.py` imports nothing, so the catalog loads neither the adapters nor `pypdf`.
- `StoredLogin` excludes both secret fields from `repr`; the stored-login handlers log the retailer identifier only.

#### Typing and API notes

- Pyright strict reports 0 errors; the three adapters satisfy `OrderSourceAdapter` under Pyright and a runtime check.
- `SidecarServices` gains two injected factories (`credential_store`, `sync_history`) with production defaults; existing callers are unaffected.

#### Error handling and logging

- -32602 with `param` and `reason` from `order_sync_payloads.py`; -32004 with a reason for unknown shapes and PDF failures; -32002 when storage or the vault is unavailable. No broad `except` added.

### TypeScript implementation audit

#### What changed well

- The sync state machine is a pure reducer over discriminated unions; the controller executes effects through ports and injected `Timers` and `Clock`.
- Electron values (`session.fromPartition`, `new BrowserWindow`) are created only in `index.ts`; retailer sessions deny every permission, windows deny `window.open`, and the navigation guard allows only allowlisted `https:` hosts.
- The IPC handler of `quicken-helper:retailer-sync` checks the sender before the payload and validates the command against literal sets; the status guard drops any status with an unexpected key.
- The login fill runs constant isolated-world scripts, passes the secret only to `insertText`, re-checks the state, visibility, protocol, host, and login path after the secret reply and before each insert, and logs an outcome code only.
- `MAIN_ONLY_METHODS` replaces the `system.` prefix rule, so `orders.sync.submit` and `orders.sync.login_secret` are rejected with -32601 from the renderer.

#### Type safety and maintainability

- No `any`, no suppression, no new npm dependency; ESLint strict-type-checked and tsc report 0 findings. The 22 new executable files have explicit per-file threshold entries in `jest.config.cjs`.

#### Error handling and logging

- Main-process log records hold retailer identifiers, state names, counts, and outcome codes; no URL, body, user name, or password.

---

## Test Quality Audit

### Reviewed test and QA artifacts

- Named acceptance tests located by `grep` in `tests/sidecar/test_sidecar_handlers_order_sync.py`, `test_sidecar_handlers_order_sync_fees.py`, `test_sidecar_handlers_receipts.py`, `test_sidecar_contract.py`, `tests/orders/adapters/test_adapters_source_scan.py`, `tests/desktop/main/index.test.ts`, `retailers/login-fill.test.ts`, `page-classifier.test.ts`, `sync-controller.test.ts`, `RetailerSyncPanel.test.tsx`, `ReceiptImportPanel.test.tsx`.
- `.dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-python-static.2026-12-06T00-18.md`, `final-qc-typescript-static.2026-12-06T00-18.md`, `final-qc-pytest.2026-12-06T00-18.md`, `final-qc-jest.2026-12-06T00-18.md`, `coverage-per-file.2026-12-06T00-18.md`, `scope-check.2026-12-06T00-18.md`, `privacy-tree-scan.2026-12-06T00-22.md`, `self-review.2026-12-06T00-22.md`; `evidence/other/ac-verification.2026-12-06T00-20.md`, `integration-merge.2026-12-05T23-49.md`.

### Quality assessment prompts

- **Determinism:** fake scheduler through the `Timers` port; fixed clocks; no wall-clock wait, timer, or random source in added lines.
- **Isolation:** fake retailer window and debugger, fake sync sidecar, in-memory SQLite and credential store; no temporary file; PDF bytes built in memory.
- **Speed:** pytest 34.98 s for 3292 tests; Jest 5 s for 964 tests.
- **Diagnostics:** value assertions on named fields; log-capture tests assert the absence of the synthetic user name, password, capture body, receipt text, and base64 data.
- **Gap noted:** no test exercises a vault failure between the opt-in update and the credential writes of `set_login` (Minor finding above).

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Fixtures use `synthetic-user` and `synthetic-password`; reviewer privacy range scan and executor tree scan report PRV001-PRV012 all 0. |
| Stored-login secret confined to the main process | ✅ PASS | `orders.sync.login_secret` in `MAIN_ONLY_METHODS`; renderer-callable results hold no secret (`test_renderer_callable_results_hold_no_secret`); `StoredLogin` `repr=False`; the fill passes no secret to script source. |
| No secret or content in logs | ✅ PASS | `test_handlers_log_no_secret_or_body`, `test_receipt_import_logs_no_text_or_base64`, `logs no user name or password`; `JsonRpcClient` logs line length only. |
| No unsafe subprocess or command construction | ✅ PASS | No `subprocess` use added. |
| Input validation at boundaries | ✅ PASS | Payload readers with caps checked before decoding; strict JSON readers; IPC sender and command guards; bridge shape guards; identifier pattern before URL templating. |
| Electron isolation of retailer windows | ✅ PASS | No preload, `contextIsolation`, `sandbox`, `webSecurity`, `devTools: false`; permission handlers deny; navigation guard; `denyWindowOpen`. |
| Money never in binary floating point | ✅ PASS | `Decimal` with `parse_float=Decimal`; decimal strings across the protocol; source-scan test. |
| Synthetic data only | ✅ PASS | Fixture hosts end in `.invalid` or `.example`; no `.pdf`, `.qif`, `.db`, or `.sqlite` file in the diff. |

---

## Research Log

No external research was required. The `pypdf` and Electron API facts the spec flags as unconfirmed (risk K11) are recorded as checked at plan time in `evidence/other/pypdf-premises.2026-12-05T14-13.md` and are type-checked against the pinned versions.

---

## Verdict

The implementation is cohesive, typed, and tested at or above the per-file thresholds for every changed production file, the stored-login secret stays in the main process and out of every log, and report-and-skip follows OD-25 without editing child 3. There is no Blocker; the two Minor findings concern status-field semantics and the opt-in state after a vault failure, and neither changes what is stored or inserted. The change is ready for the child's DONE.
