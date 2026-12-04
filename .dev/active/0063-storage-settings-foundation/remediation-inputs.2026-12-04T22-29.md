# Remediation Inputs: storage-settings-foundation (#63)

Review-Verdict: REMEDIATION_REQUIRED
Remediation-Path: full
Remediation-Mode: proportionate

- Base: `origin/epic/all-in-one-helper-integration` (merge base `2f4e93851d24e9ead17eea0030fea584895494ed`)
- Reviewed head: `ee63acd6d5bf489ec08ec2e76add0ed12ed2e670`
- Review artifacts:
  - `.dev/active/0063-storage-settings-foundation/policy-audit.2026-12-04T22-29.md`
  - `.dev/active/0063-storage-settings-foundation/code-review.2026-12-04T22-29.md`
  - `.dev/active/0063-storage-settings-foundation/feature-audit.2026-12-04T22-29.md`

Finding 1 is autonomous and needs a code change with design scope, so the full remediation path applies. Finding 2 waits for the integration pull request's CI run and needs no code change.

## Blocking Findings

### Finding 1: invalid-settings-file-rewritten-and-engine-switched

- Severity: Blocker
- Files: `quicken_helper/storage/selection.py` (`StorageSelector._probe`, `_check_identity`), `quicken_helper/settings/store.py` (`SettingsStore.current`, `update`), tests under `tests/storage/`
- Description: when the settings file is invalid, `SettingsStore.current()` returns `DEFAULT_SETTINGS`, so the selector opens the default SQLite file regardless of the engine the file names, reports `ready`, and identity adoption calls `SettingsStore.update({"storage": {"database_id": ...}})`, which writes the defaults over the invalid file. Reviewer reproduction with `tests/storage/selection_fakes.make_selector` and the document `{"storage": {"engine": "postgres", "postgres": {"port": 70000}}}`: `load()` source `invalid_file` (error `storage.postgres.port`); `status()` engine `sqlite`, state `ready`; one `sqlite` factory call; the file afterwards holds `"engine": "sqlite"` and `"port": 55432`. This contradicts spec `### Settings` (an invalid file is not overwritten until the next successful update; research names the next successful `settings.update`), US7 (the file is left unchanged), and the story statement that storage never silently splits across two engines. No test covers the selector with an `invalid_file` source.
- Resolution: expose the source of the last load from `SettingsStore` (for example a `source()` accessor or returning the snapshot), and make `StorageSelector._probe` return `unavailable` with the non-secret detail `settings file is invalid`, without an engine call and without any settings write, while the source is `invalid_file`. Add selector tests for an invalid file naming `postgres` and naming `sqlite` that assert the state, the absence of engine factory calls, and an unchanged file; add a sidecar-level test that `storage.status` reports the state. Re-check US7 after the fix.
Remediability: autonomous
Remediability-Evidence: The selector and settings store are branch code; the fix and its tests can be written and verified on the branch with the existing in-memory fakes, with no external service, owner decision, or CI run.
Finding-Scope: design

### Finding 2: modified-workflow-needs-green-run (CI-dependent criteria AC23, AC29, US2, US13)

- Severity: Blocker
- Files: `.github/workflows/ci.yml` (job `postgres-integration`; `needs` of `full-run-marker` and `ci-required-gate`), `tests/storage/test_storage_postgres_integration.py`, `scripts/privacy/sources.py`
- Description: the branch modifies the workflow and no run of workflow `CI` exists for the head (`gh run list --branch feature/storage-settings-foundation-63-r1`: empty; no pull request). The epic runs children with `child_ci: integration_only`, so the first run is on the integration pull request. AC23 (integration module passes in `Postgres integration (Linux)`), AC29 (the `Privacy scan` job passes), US2 (Postgres round trip), and US13 (Linux CI job) depend on that run. Local halves pass (`task-check.P7-T1.2026-12-04T22-02.md`, `task-check.P7-T2.2026-12-04T22-03.md`, `privacy-tree-scan.2026-12-04T22-18.md`).
- Resolution: after finding 1 is fixed, run workflow `CI` on the integration pull request (or a `workflow_dispatch` run on this branch) and confirm `Postgres integration (Linux)`, `Privacy scan`, `Workflow lint`, `quality-checks7 / Code Quality & Tests (3.13)`, and `CI Required Gate`; then check off AC23, AC29, US2, and US13.
Remediability: awaiting_ci
Remediability-Evidence: The awaited workflow is `CI` (`.github/workflows/ci.yml`), including the new job `Postgres integration (Linux)` and the `Privacy scan` job, on the integration pull request head; under the epic's integration-only CI mode no run exists for this child, and no branch change can substitute for the result.
Finding-Scope: contained

## Non-Blocking Notes (not remediation items)

- `FoundationServices.update_settings` writes the settings file before the retailer password policy deletes vaulted passwords; a vault failure leaves the password stored and is answered with -32603 (Medium; consider fixing in the same cycle).
- `LocalSettingsFileSystem.write_text_atomic` leaves `settings.json.tmp` after a failed write (Low).
- `StorageSelector._check_identity` docstring repeats `Args:` (Low).
- `--default-prefix` in `DIFF_OPTIONS` requires Git 2.41 or later; document the minimum (Low).
- `tests/scripts/privacy/test_privacy_cli.py` is 730 logical lines (Warning, advisory tier).
