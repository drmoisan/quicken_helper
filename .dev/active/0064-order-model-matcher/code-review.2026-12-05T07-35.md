# Code Review: Order Model and Matcher (#64)

---

**Review Date:** 2026-12-05
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0064-order-model-matcher`
**Base Branch:** `origin/epic/all-in-one-helper-integration` (merge base `e2066673b79942f9dc1fb5b0d5baf8a7da14205e`)
**Head Branch:** `feature/order-model-matcher-64-r1` at `f429bfa9a0dd54cca96eb1d70b1a5f848d3e7adf`
**Review Type:** Re-review after remediation cycle 1 (prior review `code-review.2026-12-05T06-08.md` at `cecc2f7`)

---

## Executive Summary

The branch adds epic #62 child 3: the order model, order persistence, the pure matcher, six `orders.*` sidecar methods with contracts, and the Orders view. The full branch diff is 183 files (14831 insertions, 130 deletions). Remediation cycle 1 (`f429bfa`) changes two production files (`quicken_helper/sidecar/context.py`, `quicken_helper/sidecar/handlers_settings.py`) and four test files, and adds one test module.

The prior Blocker `orders-backend-stale-after-settings-update` is resolved. `handle_settings_update` now calls `SidecarState.drop_orders_backend()` after `update_settings` returns, so the next `orders.*` request builds a backend from the current storage selector and `orders.sync_start_date`; a failed update raises before the drop and keeps the cached backend. Tests cover the storage change, the sync-start change in `orders.list` and `orders.match.pair`, and three failure modes.

Regression check: the drop exposed one test, `test_dispatcher_messages_validate`, whose `Session` seeded a backend without an `orders_backend` factory; during the stopped [P1-T4] task check, that test rebuilt the backend through `default_orders_backend` and opened the host default storage once. Commit `f429bfa` injects `orders_backend=lambda: self.orders.backend` into the `Session`. A search of `tests/` finds no other test that sends `settings.update` and then an `orders.*` request with the default factory, and a reviewer run of `tests/sidecar` and `tests/orders` with `QUICKEN_HELPER_DATA_DIR` pointed at an empty scratch directory left that directory empty.

**What changed in cycle 1:**
`SidecarState.drop_orders_backend` and docstring updates in `context.py`; the drop call, comment, and docstrings in `handlers_settings.py`; a `services` parameter in `tests/sidecar/orders_harness.py`; `test_drop_orders_backend_rebuilds_on_next_require`; the `Session` factory injection in `test_sidecar_contract.py`; and `tests/sidecar/test_sidecar_settings_orders_refresh.py`.

**Top 3 risks:**
1. No suite-level guard prevents a future test from rebuilding a backend through `default_foundation()` and the host data directory (Minor below).
2. The orders migrations have not run on PostgreSQL; `test_postgres_migrations_apply_once` runs in the integration lane only (pending integration CI).
3. The `CCard` sign convention (OD1) is not verified against a real export (recorded residual risk in the spec).

**PR readiness recommendation:** **Ready** — no blocking finding.

---

## Prior Finding Disposition

| Prior finding | Severity | Disposition | Evidence |
|---|---|---|---|
| `orders-backend-stale-after-settings-update` | Blocker | Resolved | `handlers_settings.py` `handle_settings_update` calls `context.state.drop_orders_backend()` after the `try` block (both error branches raise first); `context.py` `drop_orders_backend` sets `orders_backend = None`; `require_orders` rebuilds when `None` and still caches nothing on `StorageUnavailableError`. Tests: `test_settings_update_storage_change_rebuilds_orders_backend` (factory called twice), `test_settings_update_sync_start_excludes_order_in_list` (`unmatched` then `excluded`), `test_settings_update_sync_start_refuses_pair_with_order_excluded` (-32602 `order_excluded`), `test_failed_settings_update_keeps_orders_backend` (three cases, factory called once), `test_drop_orders_backend_rebuilds_on_next_require`. Coverage: `context.py` 113/113 lines, 10/10 branches; `handlers_settings.py` 46/46 lines, 4/4 branches. |
| `_manual_error` empty `data.param` | Minor | Open (non-blocking) | `handlers_orders.py` not changed in cycle 1. |
| `handle_orders_get` double reads | Nit | Open (non-blocking) | Not changed in cycle 1. |

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `tests/` (suite configuration) | no root `tests/conftest.py`; `quicken_helper/sidecar/context.py` `default_orders_database` | No suite-level guard keeps unit tests away from the host data directory. A test that places a backend in `SidecarState` without injecting `SidecarServices.orders_backend` and then sends `settings.update` rebuilds through `default_foundation()`, which resolves `QUICKEN_HELPER_DATA_DIR` or `%APPDATA%/quicken_helper`. This happened once during the stopped [P1-T4] task check (`execution-stop.2026-12-05T06-55.md`); the committed tests no longer do it. | Add an autouse session fixture (or a root `conftest.py`) that sets `QUICKEN_HELPER_DATA_DIR` to a synthetic path that cannot be created, so any accidental default-storage access fails the test instead of touching the host. Track it as a follow-up for the later #62 children, which add more sidecar-cached backends. | The repository rule forbids tests from depending on external state; a guard turns an isolation regression into a test failure. | Reviewer data-directory isolation run (policy audit section 7); `quicken_helper/settings/paths.py`; Grep of `tests/` for `QUICKEN_HELPER_DATA_DIR` (two local uses only) |
| Minor | `quicken_helper/sidecar/handlers_orders.py` | `_manual_error` | Carried from the prior review: target refusals are answered with an empty `data.param`. | Name a request field. | Unchanged. | `code-review.2026-12-05T06-08.md` |
| Nit | `quicken_helper/sidecar/handlers_orders.py` | `handle_orders_get` | Carried from the prior review: match and review tables read twice per request. | Read each list once. | Unchanged. | `code-review.2026-12-05T06-08.md` |
| Info | `quicken_helper/sidecar/handlers_settings.py` | `handle_settings_update` | The backend is dropped after every successful update, including updates that change neither `storage.*` nor `orders.*`. | None required. | The rebuild is lazy and cheap; dropping unconditionally avoids comparing settings sections and keeps the rule simple. | Inspection |
| Info | `quicken_helper/sidecar/handlers_settings.py` | `handle_settings_update` | A drop cannot race a running `orders.match.run` task: the settings methods return -32007 while a task is registered, and the running task holds its own backend reference. | None. | Recorded as the concurrency argument for the change. | `test_settings_methods_busy_return_32007` |

No Blocker and no Major finding. No file at or above 700 logical lines (largest changed covered file 555), so there is no file-size Warning row.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- The drop is placed after the `try` block, so `SettingsValidationError`, `SettingsIOError`, and the non-object `changes` check all leave the cache intact; the parametrized failure test asserts each case.
- `drop_orders_backend` documents that the backend does not own its database, so dropping it disposes nothing; the old engine is disposed by `FoundationServices.update_settings` through selector invalidation.
- `SharedFactory` in the new tests builds through the real `default_orders_backend` with injected database, settings, and clock, so the sync-start tests exercise the production read of `orders.sync_start_date`.
- The `Session` docstring states why the factory is injected.

#### Typing and API notes

- New public method `SidecarState.drop_orders_backend() -> None`, parallel to `drop_match_sessions`. No change to the protocol surface.

#### Error handling and logging

- Unchanged mapping of settings errors; storage-not-ready during a rebuild still maps to -32002 and caches nothing.

### TypeScript implementation audit

#### What changed well

- No TypeScript change in cycle 1; the prior assessment stands (pure reducer and formatter, reuse of `useSidecarTask` and the Merge port).

#### Type safety and maintainability

- Unchanged; no `any` or suppression.

#### Error handling and logging

- Unchanged.

---

## Test Quality Audit

The cycle adds seven test cases (2316 to 2323). Each asserts an observable outcome through the dispatcher rather than the private field, except the state-level test, which checks the field and the factory call count directly. Fixtures dispose every in-memory engine they create.

### Reviewed test and QA artifacts

- `tests/sidecar/test_sidecar_settings_orders_refresh.py` — rebuild after a storage change, sync-start exclusion in `orders.list` and `orders.match.pair`, backend kept on three failure modes.
- `tests/sidecar/test_sidecar_context.py::test_drop_orders_backend_rebuilds_on_next_require` — drop, single rebuild.
- `tests/sidecar/test_sidecar_contract.py` — `Session` factory injection; `test_dispatcher_messages_validate` answers every method again.
- `.dev/active/0064-order-model-matcher/evidence/qa-gates/phase-gate.P1.2026-12-05T07-19.md`, `final-qc-python-static.2026-12-05T07-19.md`, `final-qc-pytest.2026-12-05T07-20.md`, `coverage-per-file.2026-12-05T07-20.md`, `scope-check.2026-12-05T07-20.md`, `self-review.2026-12-05T07-21.md`.
- `.dev/active/0064-order-model-matcher/evidence/other/execution-stop.2026-12-05T06-55.md` — the stop at [P1-T4] and its cause.

### Quality assessment prompts

- **Determinism:** fixed clock, synthetic dates.
- **Isolation:** in-memory settings fake and in-memory databases; reviewer data-directory isolation run confirms no default-storage access in `tests/sidecar` and `tests/orders`.
- **Speed:** full pytest run 24 s.
- **Diagnostics:** the pair test includes the result in the assertion message when no error is returned.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Reviewer range-mode privacy scan to `f429bfa` and tree scan: PRV001-PRV012 all 0. |
| No unsafe subprocess or command construction | ✅ PASS | No subprocess use in the change. |
| Input validation at boundaries | ✅ PASS | Unchanged; failed updates are rejected before the drop. |
| Error handling remains explicit | ✅ PASS | No broad `except` added. |
| Configuration / path handling is safe | ✅ PASS | The orders backend now follows storage and sync-start changes; tests do not reach the host data directory. |
| Synthetic data only | ✅ PASS | New tests use `O1`, synthetic dates, and amounts; no data file added. |

---

## Research Log

No external research was required.

---

## Verdict

The remediation resolves the stale orders backend with a minimal, correctly placed change and tests for both the storage and the sync-start paths, and it fixes the one test that the change would otherwise have sent to the host storage. No regression was found in the full branch diff. The change is ready for the child's DONE; the remaining notes are non-blocking.
