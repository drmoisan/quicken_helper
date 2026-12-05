# Remediation Inputs: category-configuration (#67)

Review-Verdict: REMEDIATION_REQUIRED
Remediation-Path: full
Remediation-Mode: design

- Base: `origin/epic/all-in-one-helper-integration` (merge base `e2066673b79942f9dc1fb5b0d5baf8a7da14205e`)
- Reviewed head: `ca2ab37db3d7c0554b209264d9dbb7ce15d0f2b6`
- Review artifacts:
  - `.dev/active/0067-category-configuration/policy-audit.2026-12-05T00-49.md`
  - `.dev/active/0067-category-configuration/code-review.2026-12-05T00-49.md`
  - `.dev/active/0067-category-configuration/feature-audit.2026-12-05T00-49.md`

Finding 1 is autonomous. Its fix adds an error mapping to the spec Sidecar Methods table, changes how `CategoryServices` is constructed, and adds a renderer message, so it has design scope and the full remediation path applies.

## Blocking Findings

### Finding 1: categories-storage-unavailable-internal-error

- Severity: Blocker
- Files: `quicken_helper/sidecar/handlers_categories.py` (`_with_services`, `category_services`), `quicken_helper/categories/binding.py` (`open_category_services`, `provide_engine`), `desktop/renderer/settings/settingsState.ts` or `SettingsView.tsx` (message for -32002), `.dev/active/0067-category-configuration/spec.md` (Sidecar Methods error column), tests under `tests/sidecar/`, `tests/categories/`, `tests/desktop/renderer/settings/`
- Description: `open_category_services` calls `provide_engine()`, which raises `StorageUnavailableError` when the storage selector is not `ready` (Postgres unreachable, or the settings file invalid). `_with_services` catches only `DefinitionIOError` and `OSError`, so the dispatcher answers -32603 `internal error` with an ERROR traceback for each of the six `categories.*` methods. The profile methods fail as well although the profile store needs only the file system, because both stores are constructed together. The renderer shows a generic failure and does not render the family profile editor. Child 1 provides `quicken_helper.sidecar.foundation_services.storage_error_to_rpc` (-32002 `invalid_state`, `data.required` `storage`) for downstream handlers in this case. Reviewer reproduction: `make_dispatch_harness(SidecarServices(open_category_services=<raises StorageUnavailableError>))`; `categories.definition.status`, `categories.profile.get`, and `categories.profile.set` each returned `{"code": -32603, "message": "internal error", "data": {"exception_type": "StorageUnavailableError"}}`.
- Resolution: map `StorageUnavailableError` raised during construction and by version-store calls to -32002 through `storage_error_to_rpc`, keeping `handlers_categories.py` and `payloads_categories.py` free of direct `quicken_helper.storage` imports (D-B1; the AC-40 scan), for example by having `binding.py` expose the error type or translate it. Construct or cache the family profile store independently of storage so `categories.profile.get` and `categories.profile.set` work while storage is not ready. Add handler tests for each method under a raising factory (status, reload, validation, versions list answer -32002; profile get and set succeed), a renderer test and message for -32002, and the -32002 entry in the spec Sidecar Methods error column. Consider resolving the engine per operation in the same change (code review Medium: cached repository engine after a storage switch).
Remediability: autonomous
Remediability-Evidence: The handlers, binding, renderer, spec text, and tests are branch files; the mapping uses an existing child-1 helper and an existing error code, and the fix can be verified with the in-memory fakes and the dispatcher harness without an external service, owner decision, or CI run.
Finding-Scope: design

## Non-Blocking Notes (not remediation items)

- Medium: the cached `CategoryServices` keeps the engine selected at the first call; after a storage change, versions continue against the previous database.
- Medium: `binding.register_category_migrations` is not listed in `quicken_helper/storage/catalog.py` `MIGRATION_PROVIDERS`; recorded by the executor as an epic follow-up.
- Low: `_accept` reads every version row to find `recorded_at`.
- Low: `tests/sidecar/sidecar_harness.py` is 502 logical lines against the spec's 500-line statement.
- Low: `ac-verification.2026-12-05T00-41.md` evidence cells are shifted by one criterion in several rows.
- Low: `profile_malformed` for undecodable content uses an empty `element_path`.
- Pending integration CI (non-blocking under `child_ci: integration_only`): AC-48, AC-51, US-3 item 2, US-6 item 3.
