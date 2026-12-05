# Code Review: Category Configuration (#67)

---

**Review Date:** 2026-12-05
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0067-category-configuration`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 67.
**Base Branch:** `origin/epic/all-in-one-helper-integration` (merge base `e2066673b79942f9dc1fb5b0d5baf8a7da14205e`)
**Head Branch:** `feature/category-configuration-67` (reviewed head `ca2ab37db3d7c0554b209264d9dbb7ce15d0f2b6`; no pull request, `child_ci: integration_only`)
**Review Type:** Initial full review

---

## Executive Summary

The review covers the full diff `e206667..ca2ab37` (130 paths). Production files read in full: `quicken_helper/categories/binding.py`, `working_copy.py`, `file_store.py`, `profile_store.py`, `version_repository.py`, `quicken_helper/sidecar/handlers_categories.py`, the diffs of `context.py`, `dispatcher.py`, `app.tsx`, `jest.config.cjs`, and `package.json`, and `desktop/renderer/settings/SettingsView.tsx` and `settingsApiAdapter.ts`; the remaining modules and tests were read selectively against the spec. The child-1 modules the binding depends on (`storage/catalog.py`, `storage/migrations.py`, `storage/selection.py`, `sidecar/foundation_services.py`, `storage/errors.py`) were read to check the cross-component paths. `artifacts/pr_context.summary.txt` was generated at 00:44 UTC for head `ca2ab37` and is current.

The pure modules (parser, validator, references, content hash, profile, date rules) are typed, tested at every stated boundary, and at 100% line and branch coverage. The keep-last-valid state machine matches spec §4, including the deleted-working-copy and unloadable-history cases. The defects are at the boundary with child 1's storage foundation.

**Top 3 risks:**
1. While storage is not ready, every `categories.*` method answers -32603 `internal error` with an ERROR traceback, and the family-profile methods, which need no database, are unavailable in that state (Blocker, reproduced).
2. The cached `CategoryServices` keeps the engine of the storage selection at the first `categories.*` call; after a `settings.update` that changes storage, versions are still read from and written to the previous database (Medium, code read).
3. The categories migration is not listed in `storage/catalog.py` `MIGRATION_PROVIDERS`, so the table is created outside the migration registry (Medium, recorded by the executor as an epic follow-up).

**PR readiness recommendation:** **Not ready** for the child's local-QC gate until Blocker 1 is remediated.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Blocker | `quicken_helper/sidecar/handlers_categories.py`, `quicken_helper/categories/binding.py` | `_with_services` (lines 76-95), `category_services` (lines 45-58), `open_category_services` / `provide_engine` | `categories-storage-unavailable-internal-error`: `open_category_services` calls `provide_engine()`, which raises `StorageUnavailableError` when the storage selector is not `ready` (for example Postgres unreachable, or the settings file invalid after the #63 fix). `_with_services` catches only `DefinitionIOError` and `OSError`, so the error reaches the dispatcher catch-all: -32603 `internal error`, `data.exception_type` `StorageUnavailableError`, and an ERROR log with traceback for each call. `categories.profile.get` and `categories.profile.set` fail the same way although the profile store needs only the file system, because both stores are built together. The renderer then shows a generic failure and never renders the family profile editor (`loadAll` dispatches `failed` on the first error). Child 1 supplies `foundation_services.storage_error_to_rpc` (-32002 `invalid_state`, `data.required` `storage`) for downstream handlers in exactly this case; it is not used. No test covers the path. | Map `StorageUnavailableError` (at construction and from version-store calls) to -32002 through `storage_error_to_rpc`, keeping `handlers_categories.py` free of direct `quicken_helper.storage` imports (D-B1), for example by having `binding.py` expose the error type or a translating wrapper. Build or cache the profile store independently of storage so the two profile methods work while storage is not ready. Add handler tests for each method under a raising factory, a renderer message for -32002, and the -32002 row in the spec Sidecar Methods error column. | Expected operational state answered as an internal fault; profile editing blocked by an unrelated subsystem; inconsistent with the child-1 contract for downstream handlers and with the owner rule that work is flagged rather than failed. | Reviewer probe: `make_dispatch_harness(SidecarServices(open_category_services=<raises StorageUnavailableError>))`; `categories.definition.status`, `categories.profile.get`, `categories.profile.set` each returned `{"code": -32603, "message": "internal error", "data": {"exception_type": "StorageUnavailableError"}}` with a logged traceback |
| Medium | `quicken_helper/categories/binding.py`, `quicken_helper/sidecar/handlers_categories.py` | `open_category_services` (`CategoryVersionRepository(engine)`); `SidecarState.categories` cache | The services are cached for the process with the `Engine` of the storage database selected at the first call. `FoundationServices.update_settings` invalidates the selector after a storage change, which disposes that database; SQLAlchemy `Engine.dispose()` replaces the pool and the engine stays usable, so later `record`, `list_versions`, and `latest` calls continue against the previous database. | Resolve the engine per operation (for example a repository over an engine provider callable, or invalidate `SidecarState.categories` when storage is invalidated). Can be addressed with Blocker 1. | Version history could split across two databases after a storage switch; the epic story requires storage not to split silently. | Code read of `selection.invalidate`, `Database.dispose`, `foundation_services.update_settings`, `handlers_categories.category_services` |
| Medium | `quicken_helper/categories/binding.py` | `register_category_migrations`, `open_category_services` | The spec Overview ("a version-history table registered as a storage migration") and plan task P3-T5 ("registering `CATEGORY_MIGRATIONS` with the A3 registry") are met only in part: `register_category_migrations` exists and is tested, but it is not listed in `quicken_helper/storage/catalog.py` `MIGRATION_PROVIDERS`, and `open_category_services` runs `upgrade` directly. The executor recorded the reason (`child1-binding.2026-12-04T23-32.md`: recording a version absent from the catalog registry makes the next probe raise `SchemaAheadError`; `catalog.py` is outside this child's file set) and an epic follow-up. Adding the provider later is safe because `upgrade` is `checkfirst`-idempotent. | Add `binding.register_category_migrations` to `MIGRATION_PROVIDERS` in an epic-level change, or record the follow-up in the epic status so it is not lost. | Table creation outside `schema_migrations` leaves later category schema changes without version tracking. | `grep register_category_migrations`: no production caller; `storage/catalog.py` lists only `register` |
| Low | `quicken_helper/categories/working_copy.py` | `_accept` (lines 267-275) | `recorded_at` is found by `list_versions()`, which selects every row including `canonical_xml`, on each accepted load or reload. | Add a `get(content_hash)` lookup to `CategoryVersionStore`, or have `record` return the stored record. | Work grows with history length; minor at current sizes. | Code read |
| Low | `tests/sidecar/sidecar_harness.py` | whole file | 502 logical lines; the spec Sidecar Methods section states that `sidecar_harness.py` stays under 500 lines. Not an acceptance criterion and below the 700-line advisory tier. | Move one helper group to `categories_fakes.py` or another helper module in a later change. | Spec text consistency. | Reviewer logical line count |
| Low | `.dev/active/0067-category-configuration/evidence/other/ac-verification.2026-12-05T00-41.md` | rows AC-5 to AC-10, AC-24 to AC-26, AC-35 to AC-37 | Several evidence cells cite the tests of the neighbouring criterion (for example AC-6 cites `test_entity_and_doctype_forbidden`, which verifies AC-5; AC-37 cites the busy test, which verifies AC-38). The criteria themselves are covered (feature audit maps each one independently). | Correct the row mapping in the next evidence update. | Traceability accuracy. | Comparison with spec AC text and the test list |
| Low | `quicken_helper/categories/profile_store.py` | `load` (malformed JSON) | A `profile_malformed` issue for undecodable content uses `element_path` `""`; the spec gives JSON paths only for member issues. The renderer shows an empty path. | Use `$` or `/` for the document root. | Display clarity. | Code read |
| Info | `tests/categories/test_categories_binding.py` | `test_only_binding_imports_child1_packages` | AC-40 names every module under `quicken_helper/sidecar/`; child 1's `foundation_services.py`, `handlers_settings.py`, and `context.py` already import its packages on the integration base, so the scan covers `quicken_helper/categories/` and the two sidecar modules this child adds. Recorded in the child-1 binding evidence. | None for this child. | The criterion as written cannot hold on the integration base; this child's own modules comply. | `child1-binding.2026-12-04T23-32.md` |
| Info | `quicken_helper/categories/parser.py` | `fromstring` call | `# noqa: S314 - parsing trusted local configuration file` follows the pre-authorized pattern; DOCTYPE and ENTITY are rejected and input is capped at 1 MiB before parsing. | None. | Suppression policy compliance. | Code read; `test_entity_and_doctype_forbidden`, `test_size_limit_boundary` |

---

## Detailed Review Notes

### Typed Python

- Pyright strict reports 0 errors. Public dataclasses are `frozen=True, slots=True` with `__post_init__` invariants. Protocol seams (`TextFileStore`, `CategoryVersionStore`) keep the I/O at the edges; `binding.py` is the only categories module importing child-1 packages.
- `LocalFileStore.write_bytes` writes `<name>.tmp` then `os.replace`; a failed write leaves the sibling file (same pattern as the #63 settings store). Not raised as a finding because the target is never left partial.

### Sidecar

- The six handlers share `_with_services`; `read_no_params` rejects params on the five empty-param methods; `handle_profile_set` validates before any write; `_io_reason` strips host paths from `OSError` text.
- Lazy construction holds: the handshake and shutdown build nothing (`test_handshake_and_shutdown_construct_no_category_services`), and a `DefinitionIOError` during construction leaves `SidecarState.categories` `None` so the next call retries.

### Renderer

- `settingsApiAdapter.ts` validates each result shape before use; `SettingsView` ignores results after unmount and does not retry. Reload and Save are disabled while busy. The panel has no -32002 message (see Blocker 1).

### Tests

- Boundary coverage is complete for the stated matrices; property tests are derandomized with no example database. No temporary file, real wait, or on-disk SQLite.

---

## File Size Advisory

No added or modified covered file is at or above 700 logical lines. Largest: `tests/desktop/contracts/protocol-v1.contract.test.ts` 526, `tests/sidecar/sidecar_harness.py` 502, `tests/sidecar/test_sidecar_dispatcher.py` 495, `desktop/shared/protocol/v1-methods.ts` 489, `quicken_helper/categories/profile.py` 452. `config/file-size-baseline.json` is unchanged.

---

## Verdict

One blocking finding (Blocker 1, `autonomous`, design scope). Two Medium, four Low, and two Info notes are non-blocking. Recommendation: remediate Blocker 1 (consider the Medium engine-caching note in the same cycle), then re-audit.
