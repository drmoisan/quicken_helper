# Code Review: Storage, Settings, and Credential Foundation (#63)

---

**Review Date:** 2026-12-04
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0063-storage-settings-foundation`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 63.
**Base Branch:** `origin/epic/all-in-one-helper-integration` (merge base `2f4e93851d24e9ead17eea0030fea584895494ed`)
**Head Branch:** `feature/storage-settings-foundation-63-r1` (reviewed head `ee63acd6d5bf489ec08ec2e76add0ed12ed2e670`; no pull request, `child_ci: integration_only`)
**Review Type:** Initial review

---

## Executive Summary

The review covers the full diff `2f4e938..ee63acd` (141 paths). Evidence reviewed: the production modules `storage/selection.py`, `storage/types.py`, `storage/postgres_container.py`, `settings/store.py`, `credentials/keyring_store.py`, `credentials/policy.py`, `sidecar/foundation_services.py`, `sidecar/handlers_settings.py`, the diffs of `sidecar/context.py`, `sidecar/dispatcher.py`, `scripts/privacy/sources.py`, `.github/workflows/ci.yml`, `pyproject.toml`, `.gitignore`, `CLAUDE.md`, epic E2, `deploy/postgres/compose.yaml`, the selector test fakes, the test inventories of the settings, handler, and foundation tests, all final-QC and deviation records, `artifacts/python/coverage.json`, `artifacts/typescript/coverage/coverage-summary.json`, and `artifacts/pr_context.summary.txt` (generated 2026-12-04 22:23:24 UTC at the reviewed head). The reviewer also ran one reproduction script against the branch code (in the session scratch directory; nothing written to the repository).

**What changed:**
- Storage: `ExactDecimal` (decimal text on SQLite, `NUMERIC(p, s)` on PostgreSQL, exact binding), `Database` with transactional context, SQLite and PostgreSQL engine factories, dialect-specific `upsert`, `MigrationRegistry` and `MigrationRunner`, core catalog with `storage_identity`, `StorageSelector` with identity checks, and the Docker container helper.
- Settings: data-directory resolution, defaults, validation and field checks, `SettingsStore` with atomic writes.
- Credentials: `CredentialStore` protocol, in-memory store, keyring adapter with `WinVaultKeyring` on Windows, retailer password policy.
- Sidecar: `settings.get`, `settings.update`, `storage.status` handlers and lazy `FoundationServices`; schemas, examples, TypeScript method table.
- CI: job `postgres-integration` (`Postgres integration (Linux)`), required by `CI full run` and `CI Required Gate`.
- Privacy scanner: C-style unquoting of quoted diff headers; pinned git options.

**Top 3 risks:**
1. An invalid settings file makes the selector open the default SQLite database and overwrite the file with defaults during identity adoption, so a PostgreSQL configuration is replaced by SQLite (Blocker, reproduced).
2. The `Postgres integration (Linux)` job and the changed workflow have not run (Blocker, `awaiting_ci`).
3. `settings.update` writes the file before applying the retailer password policy; a vault failure then leaves a stored password for a retailer whose opt-in is off, and no later update retries the deletion (Medium).

**PR readiness recommendation:** **Not ready** — fix blocking finding 1 with tests, then carry the CI-dependent criteria to the integration pull request.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Blocker | `quicken_helper/storage/selection.py` | `StorageSelector._probe` (lines 233-263), `_check_identity` (lines 347-370) | With an invalid settings file, `SettingsStore.current()` returns `DEFAULT_SETTINGS`, so the probe opens the default SQLite file regardless of the engine the file names, reports `ready`, and identity adoption calls `SettingsStore.update`, which writes the defaults over the invalid file. Reproduction: a file with `"engine": "postgres"` and `"port": 70000` yields `load()` source `invalid_file`, `status()` engine `sqlite` state `ready`, one `sqlite` factory call, and a rewritten file holding `"engine": "sqlite"` and `"port": 55432`. | Do not probe or write while the settings source is `invalid_file`: expose the last load source from `SettingsStore` (for example a `source()` accessor or the snapshot from `current`), and have the selector return `unavailable` with detail `settings file is invalid` without an engine call. Add selector tests for an invalid file naming `postgres` and naming `sqlite`, asserting no engine call and an unchanged file. | Spec `### Settings` says an invalid file "is not overwritten until the next successful update" (research: the next successful `settings.update`); US7 says the file is left unchanged; the story statement requires that storage never silently splits across two engines. | Reviewer script `probe_invalid63.py` using `tests/storage/selection_fakes.make_selector`; no test in `tests/storage/` covers `invalid_file` |
| Blocker | `.github/workflows/ci.yml` | job `postgres-integration`; `needs` of `full-run-marker` and `ci-required-gate` | Rule `modified-workflow-needs-green-run`: the workflow is modified and no run of workflow `CI` exists for the head. AC23, AC29 (Privacy scan part), US13, and the Postgres half of US2 depend on that run. Classified `awaiting_ci`. | Run workflow `CI` on the integration pull request (or a `workflow_dispatch` run on this branch) and confirm `Postgres integration (Linux)`, `Privacy scan`, `Workflow lint`, and `CI Required Gate`. | A new required job blocks every later merge into the integration branch if it fails. | `gh run list --branch feature/storage-settings-foundation-63-r1`: empty; `deviation-integration-lane.2026-12-04T22-02.md` |
| Medium | `quicken_helper/sidecar/foundation_services.py` | `FoundationServices.update_settings` (lines 170-180) | `store.update(changes)` writes the file before `apply_retailer_password_policy` runs. When the vault raises `CredentialStoreUnavailableError` on `delete`, the handler does not map it, the dispatcher answers -32603, the file already records `store_password: false`, and the stored password stays; a later update sees no true-to-false transition and never deletes it. `credential_store()` is also built on every update, which imports `keyring` even when no retailer flag changed. | Apply the policy deletion before the write (or reconcile on every update: delete the password of each retailer whose flag is false), map `CredentialStoreUnavailableError` to a documented error code, and build the credential store only when a flag changes. | US9 requires that turning the opt-in off removes the stored password; the current order leaves it in a vault-failure case. | Code read; `handlers_settings.handle_settings_update` catches only `SettingsValidationError` and `SettingsIOError`; dispatcher maps other exceptions to -32603 |
| Low | `quicken_helper/settings/store.py` | `LocalSettingsFileSystem.write_text_atomic` (lines 126-136) | A failure after the temporary sibling `settings.json.tmp` is created leaves that file behind. The previous `settings.json` stays intact as required. | Remove the temporary file in the failure path (best effort, without masking the original `SettingsIOError`). | Avoids stale files in the user data directory. | Code read |
| Low | `quicken_helper/storage/selection.py` | `_check_identity` docstring | The docstring has two `Args:` sections. | Remove the first `Args:` block. | Docstring accuracy (commenting policy). | Code read |
| Low | `scripts/privacy/sources.py` | `DIFF_OPTIONS` `--default-prefix` | `--default-prefix` requires Git 2.41 or later; an older local Git fails the scanner with `GitCommandError`. CI runners carry a newer Git. | State the minimum Git version in `docs/developer-tooling.md` or the scanner docstring. | Clear failure cause for local runs. | Diff read |
| Low | `quicken_helper/settings/store.py` | `SettingsStore.update` | An explicit `settings.update` after an `invalid_file` load merges into the defaults and replaces the whole invalid file, so every other user value in that file is lost. This follows the spec wording ("until the next successful update"). | Consider returning the invalid-file state to the renderer before the first update so the user can confirm the reset; record it as a follow-up if kept. | Visibility of a reset of user configuration. | Spec `### Settings` line 61; code read |
| Warning | `tests/scripts/privacy/test_privacy_cli.py` | whole file | 730 logical lines (729 at the merge base; +1 on this branch), at or above the 700-line advisory tier. | Consider splitting by CLI mode in a later change. | File-size advisory tier. | Reviewer logical line count |
| Info | `quicken_helper/storage/postgres_container.py` | `build_default_helper` `compose_path` | The compose path is resolved from the source checkout (`parents[2] / deploy / postgres`), so the helper works only from a development checkout. Recorded in `follow-ups.2026-12-04T22-19.md`. | None for this child. | Consistent with the documented scope. | Follow-up entry |
| Info | `pyproject.toml` | `keyring`, `psycopg[binary]` | Loading both in the PyInstaller sidecar is unverified; construction is lazy, so the packaging handshake does not import them. Recorded in `follow-ups.2026-12-04T22-19.md`. | Verify at the first packaged run that calls `storage.status`. | Runtime risk only in the frozen build. | `test_foundation_modules_defer_keyring_and_psycopg_imports` |

---

## Detailed Review Notes

### Storage

- `ExactDecimal.quantize` uses a `Context(prec=precision, traps=[Inexact, InvalidOperation])`, so rounding raises `Inexact` and precision overflow raises `InvalidOperation`; both become `InvalidMoneyValueError`. Non-`Decimal` values (including `bool` and `int`) raise `TypeError`. SQLite receives `format(q, "f")`, which avoids exponent form.
- `StorageSelector` serializes probes with a lock, disposes the previous engine before each probe, and never calls the SQLite factory method while the engine setting is `postgres`. The `detail` strings carry the host, port, or file path and the exception type name only.
- The identity adoption writes through the same `SettingsStore` instance, not through `FoundationServices.update_settings`, so it does not invalidate the selector recursively. The same write is the cause of blocking finding 1 when the source is `invalid_file`.

### Container helper

- The password travels only in the runner's environment mapping; argv, settings, and log records carry none. Ownership is checked by the Compose project label before any `up`. A volume without a vaulted password is refused instead of initialized with a new password.

### Settings and credentials

- Atomic write: temporary sibling, `fsync`, `os.replace`; every `OSError` becomes `SettingsIOError`.
- `KeyringCredentialStore` maps `KeyringError` to `CredentialStoreUnavailableError` with the service label and exception type only; `PasswordDeleteError` on delete is success.

### Sidecar

- The three methods are non-control methods, so the busy gate returns -32007 while a task runs (tested). `serialize_settings` strips preserved unknown keys to match the closed schema. `storage_error_to_rpc` returns -32002 with `data.required = "storage"`.

### Privacy scanner

- `_unquote_c_style` implements git `quote.c` escapes (letters, `\\`, `\"`, three-digit octal starting 0-3) and decodes bytes as UTF-8 with `surrogateescape`. `_binary_path` locates a quoted new side by ` and "b/`, which cannot occur inside a quoted old side because inner quotes are escaped.
- `GIT_CONFIG_OPTIONS` (`-c core.quotePath=true`) precede every subcommand; diff and log option tuples pin color, external drivers, prefixes, renames, encoding, and notes.

### CI job

- `postgres-integration` uses the pinned `checkout`, `setup-python`, and `cache` SHAs, `persist-credentials: false`, a health-checked `postgres:16` service with trust authentication, and a password-free URL. It runs `pytest -m integration tests/storage` without coverage. `CI Required Gate` evaluates every entry of `needs`, so the new job is enforced.

---

## File Size Advisory

One changed covered file is at or above 700 logical lines: `tests/scripts/privacy/test_privacy_cli.py` at 730 (Warning row above). No changed covered file exceeds 800 lines, and `config/file-size-baseline.json` is unchanged. The largest production file is `scripts/privacy/sources.py` at 477; the largest new module is `quicken_helper/settings/validation.py` at 407.

---

## Verdict

Two blocking findings: `invalid-settings-file-rewritten-and-engine-switched` (autonomous, design scope) and `modified-workflow-needs-green-run` with the CI-dependent criteria (awaiting_ci). One Medium, four Low, one Warning, and two Info notes are non-blocking. Recommendation: remediate finding 1 with selector tests, consider the Medium retailer-policy ordering in the same cycle, then confirm CI on the integration pull request.
