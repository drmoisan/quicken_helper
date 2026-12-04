# Code Review: Storage, Settings, and Credential Foundation (#63)

---

**Review Date:** 2026-12-04
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0063-storage-settings-foundation`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 63.
**Base Branch:** `origin/epic/all-in-one-helper-integration` (merge base `2f4e93851d24e9ead17eea0030fea584895494ed`)
**Head Branch:** `feature/storage-settings-foundation-63-r1` (reviewed head `e620a83d1254d513a9d149564884c8ccf069c54c`; no pull request, `child_ci: integration_only`)
**Review Type:** Re-review after remediation cycle 1

---

## Executive Summary

The review covers the full diff `2f4e938..e620a83` (169 paths), with the cycle-1 delta `ee63acd..e620a83` read in full: `quicken_helper/settings/store.py`, `quicken_helper/storage/selection.py`, `quicken_helper/sidecar/foundation_services.py`, the three test files, the `spec.md` and `user-story.md` edits, the cycle-1 evidence, and four agent-memory files. The cycle-0 findings and notes for unchanged code were re-checked against the head. The reviewer re-ran Black, Ruff, Pyright, and a pytest selection of six settings, selection, and sidecar test files (85 passed). `artifacts/pr_context.*` are at `ee63acd` and are stale for this head; the git diff was used directly.

**What changed in cycle 1:**
- `SettingsStore.source()` returns the source of the last load (loading on first call) and becomes `"file"` after a successful update; a failed update leaves it unchanged.
- `StorageSelector._probe` returns `unavailable` with detail `settings file is invalid` when the source is `invalid_file`, before any credential read, engine factory call, or identity write.
- `FoundationServices.update_settings` invalidates a built selector when the storage section changed or when the settings came from an invalid file before the update.
- Spec text for `### Settings`, the `StorageSelector.invalidate` contract, the `store.py` API, and the `unavailable` state row.

**Top 3 risks:**
1. `settings.update` writes the file before applying the retailer password policy; a vault failure then leaves a stored password for a retailer whose opt-in is off (Medium, carried forward from cycle 0).
2. An explicit update over an invalid file merges into the defaults: every other value of the invalid file is replaced, and a retailer password vaulted under the old file's opt-in is not deleted because the policy compares against in-memory defaults (Low).
3. CI-dependent criteria (AC23, AC29, US2, US13) depend on the integration pull request's run (non-blocking under `child_ci: integration_only`; see the policy audit).

**PR readiness recommendation:** **Ready** for the child's local-QC gate; carry the CI-dependent criteria to the integration pull request.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Info | `quicken_helper/storage/selection.py` | `StorageSelector._probe` (lines 237-247) | Cycle-0 Blocker `invalid-settings-file-rewritten-and-engine-switched` is resolved. The `source() == "invalid_file"` guard runs after `current()` and before `storage.engine`, `_engine_for`, and `_check_identity`, so for an invalid file no engine factory method, credential read, or `SettingsStore.update` is reached. | None. | Spec `### Settings` and US7 now hold; the engine never switches away from the file's engine. | `test_invalid_settings_file_reports_unavailable_without_engine` (postgres and sqlite cases), `test_invalid_settings_file_database_raises_without_engine`, `test_storage_status_reports_invalid_settings_file_through_handler`; reviewer run 85 passed |
| Medium | `quicken_helper/sidecar/foundation_services.py` | `FoundationServices.update_settings` (lines 175-187) | Carried forward: `store.update(changes)` writes the file before `apply_retailer_password_policy`; a `CredentialStoreUnavailableError` on delete is answered with -32603 and the password stays, and a later update sees no true-to-false transition. `credential_store()` is built on every update. | Apply the deletion before the write or reconcile on every update (delete the password of each retailer whose flag is false); map `CredentialStoreUnavailableError` to a documented code. | US9 intent under a vault failure. Not a criterion failure under normal operation. | Code read |
| Low | `quicken_helper/sidecar/foundation_services.py` | `update_settings` with `was_invalid_file` | New observation: when the update follows an invalid load, `previous` is `DEFAULT_SETTINGS` (all `store_password` false), so a retailer whose flag was true in the invalid file and whose password is in the vault is not seen as a true-to-false transition; the replacement file records `false` and the vaulted password stays. | Reconcile on every update (same change as the Medium row), or treat the invalid-file case as a full reconciliation. | Same US9 intent; rare path (requires an invalid file plus an opted-in retailer). | Code read of `apply_retailer_password_policy(self.credential_store(), previous, snapshot.settings)` |
| Low | `quicken_helper/settings/store.py` | `SettingsStore.update` | Carried forward: an explicit update after an `invalid_file` load replaces the whole invalid file with defaults plus the change set. This follows the spec wording ("until the next successful update"). | Consider showing the invalid-file state to the user before the first update; record as a follow-up if kept. | Visibility of a reset of user configuration. | Spec `### Settings` |
| Low | `quicken_helper/storage/selection.py` | `_probe` guard | The status for an invalid file reports `engine: "sqlite"` even when the file names `postgres` (the engine field comes from the `_fail("sqlite", ...)` call). The `detail` makes the state clear, and the spec table does not define the engine for this state. | Consider documenting that `engine` carries the default for this state, or report the engine only when it is known. | A renderer that shows `engine` could display SQLite for a Postgres configuration. | `INVALID_STATUS` in `test_storage_selection_invalid_settings.py` |
| Low | `quicken_helper/settings/store.py` | `LocalSettingsFileSystem.write_text_atomic` | Carried forward: a failed write leaves `settings.json.tmp`. | Remove the temporary file in the failure path without masking the original error. | Avoids stale files. | Code read |
| Low | `quicken_helper/storage/selection.py` | `_check_identity` docstring (lines 337 and 346) | Carried forward: two `Args:` sections. | Remove the first block. | Docstring accuracy. | Code read |
| Low | `scripts/privacy/sources.py` | `DIFF_OPTIONS` `--default-prefix` | Carried forward: requires Git 2.41 or later. | State the minimum Git version. | Clear failure cause for local runs. | Diff read |
| Warning | `tests/scripts/privacy/test_privacy_cli.py` | whole file | 730 logical lines, at or above the 700-line advisory tier (729 at the merge base). | Consider splitting by CLI mode in a later change. | File-size advisory tier. | Reviewer logical line count |
| Info | `.github/workflows/ci.yml` | job `postgres-integration` | The modified workflow has no run for the child head; under `child_ci: integration_only` the run occurs on the integration pull request. Recorded as a non-blocking pending item (policy audit `## Other Workflow Rules`). | Confirm `Postgres integration (Linux)`, `Privacy scan`, and `CI Required Gate` on the integration pull request. | Mode-defined CI location. | `gh run list --branch feature/storage-settings-foundation-63-r1`: empty |
| Info | `quicken_helper/storage/postgres_container.py`, `pyproject.toml` | `build_default_helper`; `keyring`, `psycopg[binary]` | Carried forward: compose path resolved from the source checkout; frozen-build loading unverified. Both in `follow-ups.2026-12-04T22-19.md`. | None for this child. | Documented scope. | Follow-up entries |

---

## Detailed Review Notes

### Cycle-1 change: settings store

- `_source` is set in `load()` and in `update()` after the write succeeds, so a rejected change (`SettingsValidationError` before the write) or a failed write (`SettingsIOError`) leaves it unchanged. `source()` mirrors `current()`: it loads once when nothing has been loaded and propagates `SettingsIOError`.
- `read_settings()` calls `load()` again, which refreshes both `_current` and `_source` from disk. If the file becomes invalid on disk while the sidecar runs, a cached `ready` status persists until the next probe (refresh or invalidate); `database()` returns the open database without a probe, and `_check_identity` runs only inside a probe, so no write occurs. This matches the existing caching contract.

### Cycle-1 change: selector

- The guard is inside the locked probe and after the `SettingsIOError` mapping, so an unreadable file still reports `settings file cannot be read`. It precedes the engine choice, so the invariant "while `storage.engine` is `postgres` the `sqlite` factory method is never called" also holds for an invalid file that names `postgres`.
- `test_refresh_after_corrected_file_reports_ready` shows that an external correction followed by `load()` and `status(refresh=True)` reaches `ready`.

### Cycle-1 change: foundation services

- `was_invalid_file` is read before `update`; after a successful update the selector is invalidated even when the storage section is unchanged relative to the in-memory defaults, so the cached `unavailable` status is not reported after the file is replaced (`test_update_settings_after_invalid_file_invalidates_selector`).
- The container helper (`PostgresContainerHelper.up`) also calls `SettingsStore.update` and runs in its own process; an invalid file at that point is replaced as an explicit update, consistent with the spec.

### Tests

- The new selector tests compare the whole `StorageStatus` value, assert `factory.calls == []`, `file_system.writes == []`, and the file text, which covers each element of the cycle-0 reproduction.
- The sidecar test builds `SidecarServices` from the harness and calls `handle_storage_status`, so the handler result shape for the new detail is verified.

---

## File Size Advisory

One changed covered file is at or above 700 logical lines: `tests/scripts/privacy/test_privacy_cli.py` at 730 (Warning row above). No changed covered file exceeds 800 lines, and `config/file-size-baseline.json` is unchanged. Cycle-1 files: `store.py` 366, `selection.py` 415, `foundation_services.py` 271, `test_settings_store.py` 451, `test_storage_selection_invalid_settings.py` 83, `test_sidecar_foundation_services.py` 414.

---

## Verdict

No blocking finding. Cycle-0 Blocker 1 is resolved with tests. The cycle-0 `awaiting_ci` Blocker is reclassified as a non-blocking pending-integration-CI item under `child_ci: integration_only`. One Medium, five Low, one Warning, and three Info notes are non-blocking. Recommendation: proceed to the local-QC gate; consider the Medium and the related Low retailer-password reconciliation as a follow-up.
