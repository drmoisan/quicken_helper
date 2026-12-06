# Feature Audit: Storage, Settings, and Credential Foundation (#63)

---

**Audit Date:** 2026-12-04
**Feature Folder:** `.dev/active/0063-storage-settings-foundation`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/storage-settings-foundation-63-r1`
**Work Mode:** `full-feature`
**Audit Type:** Re-audit after remediation cycle 1 (epic child, fast mode, `child_ci: integration_only`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` (resolved `2f4e93851d24e9ead17eea0030fea584895494ed`)
- **Head branch/commit:** `feature/storage-settings-foundation-63-r1` (commit `e620a83d1254d513a9d149564884c8ccf069c54c`; no pull request and no workflow run at review time)
- **Merge base:** `2f4e93851d24e9ead17eea0030fea584895494ed`
- **Evidence sources:**
  - Primary: `git diff 2f4e938..e620a83` (169 paths) and the cycle-1 delta `git diff ee63acd..e620a83` read in full. `artifacts/pr_context.summary.txt` (generated 2026-12-04 22:23:24 UTC) records head `ee63acd` and is stale for this head; no collector is available in the repository, so the git diff replaces it.
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt` (same stale head; used only for the unchanged `2f4e938..ee63acd` portion)
  - Feature evidence: cycle-0 records (Phase 0 baselines, task checks, phase gates, final-QC records at 22:15 and 22:16, `coverage-per-file.2026-12-04T22-16.md`, `privacy-tree-scan.2026-12-04T22-18.md`) and cycle-1 records (`remediation-plan.2026-12-04T22-29.md`, `evidence/other/preflight-fixes.2026-12-04T22-39.md`, `evidence/remediation-baseline/*.2026-12-04T22-40.md` and `22-41.md`, task checks P1-T1 to P1-T4, `evidence/qa-gates/remediation-gate.2026-12-04T22-45.md`, `scope-check.2026-12-04T22-46.md`, `self-review.2026-12-04T22-47.md`, `evidence/other/ac-verification.2026-12-04T22-47.md`)
  - Additional evidence: reviewer runs at the head of Black, Ruff, Pyright, and a launcher pytest selection over `tests/settings/test_settings_store.py`, `tests/storage/test_storage_selection_invalid_settings.py`, `tests/storage/test_storage_selection.py`, `tests/storage/test_storage_selection_identity.py`, `tests/sidecar/test_sidecar_foundation_services.py`, `tests/sidecar/test_sidecar_settings_handlers.py` (85 passed)
- **Feature folder used:** `.dev/active/0063-storage-settings-foundation`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (AC1-AC31) and `user-story.md` `## Acceptance Criteria` (US1-US14)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The `spec.md` Definition of Done and test-plan checklists are not AC sections and are not counted.
- **Scope note:** AC23, AC29 (`Privacy scan` part), US13, and the Postgres half of US2 depend on the CI run of the integration pull request (`child_ci: integration_only`). Per `### CI-Dependent Criteria` of the `acceptance-criteria-tracking` skill they stay unchecked and are recorded as UNVERIFIED (pending integration CI). Under the child CI opt-out of `.claude/skills/orchestrate/SKILL.md` they do not block the child; the policy audit `## Other Workflow Rules` gives the reasoning for not recording them as a blocking `awaiting_ci` finding.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0063-storage-settings-foundation/spec.md` — AC1 to AC31
- `.dev/active/0063-storage-settings-foundation/user-story.md` — US1 to US14

### From spec.md

1. AC1: dependencies declared, lock consistent, no `alembic` or `pydantic`.
2. AC2: `ExactDecimal` round trip, SQLite text, PostgreSQL `NUMERIC(p, s)`.
3. AC3: `ExactDecimal` type and value rejection, nothing written.
4. AC4: `Database.transaction()`, shared memory database, `foreign_keys`, PostgreSQL URL and hidden password.
5. AC5: `upsert` insert, update, no-op, `ON CONFLICT`.
6. AC6: registry duplicate, gap, order errors.
7. AC7: runner ordering, migration rows with injected clock, idempotence.
8. AC8: failed migration atomicity; `SchemaAheadError`.
9. AC9: core catalog, explicit providers, README pattern.
10. AC10: SQLite default selection, migration, `ready`.
11. AC11: PostgreSQL failure gives `unavailable`, no SQLite request, single re-probe.
12. AC12: missing password or vault failure gives `unavailable`.
13. AC13: identity write, mismatch, adoption after `null`.
14. AC14: compose file shape.
15. AC15: container helper `up` with fake runner.
16. AC16: container helper errors and exit codes.
17. AC17: data-directory precedence and defaults.
18. AC18: `SettingsStore.load` sources and errors, file unchanged.
19. AC19: `SettingsStore.update` merge, validation, atomic write.
20. AC20: credential stores and keys.
21. AC21: retailer password policy.
22. AC22: CI job definition and `CLAUDE.md`.
23. AC23: integration test module behavior and CI pass.
24. AC24: epic E2 text.
25. AC25: handshake methods, schemas, examples, contract tests.
26. AC26: handler result shapes and error codes.
27. AC27: lazy foundation services, invalidation, policy.
28. AC28: `parse_diff` unquoting with property test.
29. AC29: pinned git arguments and `Privacy scan` CI pass.
30. AC30: unit-test constraints, toolchains, coverage thresholds.
31. AC31: `LICENSE` and clean tree scan.

### From user-story.md

1. US1 to US14 as listed in the source file.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC1 dependencies | PASS | `pyproject.toml` adds `sqlalchemy`, `psycopg[binary]`, `keyring`; no `alembic` or `pydantic`; `poetry check --lock` exit 0. | `remediation-gate.2026-12-04T22-45.md` | Already checked |
| 2 | AC2 decimal round trip | PASS | `test_storage_types.py`; unchanged in cycle 1. | final-QC pytest | Already checked |
| 3 | AC3 decimal rejection | PASS | `test_storage_types.py`; unchanged. | final-QC pytest | Already checked |
| 4 | AC4 database and engines | PASS | `test_storage_database.py`, `test_storage_engines.py`. | final-QC pytest | Already checked |
| 5 | AC5 upsert | PASS | `test_storage_upsert.py`. | final-QC pytest | Already checked |
| 6 | AC6 registry errors | PASS | `test_storage_migrations.py`. | final-QC pytest | Already checked |
| 7 | AC7 runner ordering | PASS | `test_storage_migrations.py`. | final-QC pytest | Already checked |
| 8 | AC8 atomic failure, schema ahead | PASS | `test_storage_migrations.py`. | final-QC pytest | Already checked |
| 9 | AC9 catalog and README | PASS | `test_storage_catalog.py`; `quicken_helper/storage/README.md`. | `task-check.P3-T5` | Already checked |
| 10 | AC10 SQLite default | PASS | `test_storage_selection.py`; the cycle-1 guard applies only to `invalid_file`, and the valid-file and missing-file paths are unchanged. | reviewer pytest selection (85 passed) | Already checked |
| 11 | AC11 PostgreSQL unavailable | PASS | `test_storage_selection.py`; the guard also prevents a `sqlite` call for an invalid file naming `postgres`. | reviewer pytest selection | Already checked |
| 12 | AC12 credential failure | PASS | `test_storage_selection.py`. | reviewer pytest selection | Already checked |
| 13 | AC13 identity | PASS | `test_storage_selection_identity.py`. | reviewer pytest selection | Already checked |
| 14 | AC14 compose file | PASS | `deploy/postgres/compose.yaml`; `test_postgres_compose_file.py`. | file read | Already checked |
| 15 | AC15 helper `up` | PASS | `test_storage_postgres_container.py`. | remediation-gate union | Already checked |
| 16 | AC16 helper errors | PASS | `test_storage_postgres_container.py`. | remediation-gate union | Already checked |
| 17 | AC17 data directory and defaults | PASS | `test_settings_paths.py`, `test_settings_model.py`. | final-QC pytest | Already checked |
| 18 | AC18 load behavior | PASS | `test_load_invalid_file_reports_errors_and_keeps_file`; `test_source_reports_source_of_last_load` (three sources). | reviewer pytest selection | Already checked |
| 19 | AC19 update behavior | PASS | `test_update_*`; `test_source_unchanged_after_failed_update` keeps the invalid file intact after a failed write. | reviewer pytest selection | Already checked |
| 20 | AC20 credential stores | PASS | `test_credential_store.py`, `test_keyring_credential_store.py`. | final-QC pytest | Already checked |
| 21 | AC21 retailer policy | PASS | `test_credential_policy.py`. | final-QC pytest | Already checked; vault-failure ordering remains a Medium code-review note |
| 22 | AC22 CI job and `CLAUDE.md` | PASS | Job `postgres-integration` definition and `needs` entries; `CLAUDE.md` sections. Unchanged in cycle 1. | `git diff 2f4e938..HEAD -- .github/workflows/ci.yml CLAUDE.md` | Already checked |
| 23 | AC23 integration module and CI pass | UNVERIFIED | Module is integration-marked and skips with a reason when the URL is unset. No CI run exists for the child head by design. | `gh run list --branch feature/storage-settings-foundation-63-r1` (empty) | pending integration CI (non-blocking) |
| 24 | AC24 epic E2 | PASS | E2 text. | diff read | Already checked |
| 25 | AC25 protocol | PASS | Three method schemas, six examples, `protocol_version` 1.0; contract tests pass. Cycle 1 adds no method or schema change. | final-QC pytest and Jest | Already checked |
| 26 | AC26 handlers | PASS | `test_sidecar_settings_handlers.py`; `test_storage_status_reports_invalid_settings_file_through_handler` adds the invalid-file result shape. | reviewer pytest selection | Already checked |
| 27 | AC27 lazy services | PASS | `test_nothing_built_until_first_call`, `test_update_settings_invalidates_selector_on_storage_change`, `test_update_settings_after_invalid_file_invalidates_selector`, `test_update_settings_applies_retailer_password_policy`. | reviewer pytest selection | Already checked |
| 28 | AC28 diff unquoting | PASS | `test_privacy_sources.py` with the `hypothesis` round trip. | final-QC pytest | Already checked |
| 29 | AC29 pinned arguments and Privacy scan CI | UNVERIFIED | Pinned argument tuples tested locally; local tree scan clean. The `Privacy scan` CI job has not run. | `privacy-tree-scan.2026-12-04T22-18.md` | pending integration CI (non-blocking); local half PASS |
| 30 | AC30 unit-test constraints, toolchain, coverage | PASS | Cycle-1 tests use in-memory fakes, no temporary files (`scope-check.2026-12-04T22-46.md`); Black, Ruff, Pyright clean at the head (reviewer run); cycle-1 files 100% / 100%, 100% / 100%, 97.44% / 100%; every other changed production file at or above 99.12% / 95.00%. | reviewer runs; `remediation-gate.2026-12-04T22-45.md` | Already checked |
| 31 | AC31 LICENSE | PASS | MIT text and copyright line; tree scan clean. | `task-check.P7-T5` | Already checked |
| 32 | US1 first start | PASS | No settings file gives source `defaults`, not `invalid_file`, so the guard does not apply; SQLite in the data directory reports `ready` (AC10, AC17). | reviewer pytest selection | Already checked |
| 33 | US2 exact Decimal on SQLite and Postgres | UNVERIFIED | SQLite round trip and rejection verified (AC2, AC3). The Postgres round trip runs only in the integration job. | `deviation-integration-lane.2026-12-04T22-02.md` | pending integration CI (non-blocking) |
| 34 | US3 unreachable Postgres | PASS | AC11 evidence; refresh returns to `ready`. | reviewer pytest selection | Already checked |
| 35 | US4 identity mismatch | PASS | AC13 evidence. | reviewer pytest selection | Already checked |
| 36 | US5 container helper | PASS | AC14-AC16 evidence. | remediation-gate union | Already checked |
| 37 | US6 no secret exposure | PASS | AC15, AC26 tests; the new detail `settings file is invalid` holds no value from the file. | evidence read | Already checked |
| 38 | US7 settings validated, invalid file left unchanged | PASS | Cycle-0 FAIL resolved: for invalid files naming `postgres` and `sqlite`, the selector reports `unavailable` with detail `settings file is invalid`, makes no engine factory call, writes nothing, and the file text is unchanged; `database()` raises; `storage.status` through the handler reports the same; the file is replaced only by an explicit successful update. | `test_invalid_settings_file_reports_unavailable_without_engine`, `test_invalid_settings_file_database_raises_without_engine`, `test_storage_status_reports_invalid_settings_file_through_handler`, `test_load_invalid_file_reports_errors_and_keeps_file`; reviewer pytest selection | Checked off by the cycle-1 executor (`ac-verification.2026-12-04T22-47.md`); confirmed PASS by this review |
| 39 | US8 partial, validated, atomic updates | PASS | AC19 evidence. | reviewer pytest selection | Already checked |
| 40 | US9 retailer passwords opt-in | PASS | AC21, AC27 evidence. Vault-failure ordering and the invalid-file reconciliation case are code-review notes (Medium, Low), not criterion failures under normal operation. | test inventory | Already checked |
| 41 | US10 sidecar methods | PASS | AC25-AC27 evidence. | final-QC pytest and Jest | Already checked |
| 42 | US11 downstream migrations | PASS | AC6-AC9 evidence. | final-QC pytest | Already checked |
| 43 | US12 privacy scanner paths and pins | PASS | AC28 and the local half of AC29. | diff read | Already checked |
| 44 | US13 Postgres in Linux CI; unit lane constraints | UNVERIFIED | Unit lane constraints verified; the Linux CI job has not run. | `gh run list` (empty) | pending integration CI (non-blocking) |
| 45 | US14 epic E2 and `CLAUDE.md` | PASS | AC22, AC24 evidence. | diffs | Already checked |

---

## Summary

**Overall Feature Readiness:** PASS for the child (no failed criterion; four criteria pending the integration pull request's CI run)

**Criteria summary:**
- **PASS:** 41 criteria (29 spec, 12 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 4 criteria (AC23, AC29, US2, US13; pending integration CI, non-blocking under `child_ci: integration_only`)
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None blocking. AC23, AC29, US2, and US13 wait for `Postgres integration (Linux)` and `Privacy scan` on the integration pull request.

**Assessment of the disclosed handling:**

- Cycle-1 preflight fixes (`preflight-fixes.2026-12-04T22-39.md`): anchor and wording corrections; the design check maps every element of Finding 1 to a test.
- Remediation gate used the union of the cycle's task selections with per-file coverage; the repository-wide figure is read from the `ee63acd` final-QC run; a full final-QC pass at `e620a83` is running in parallel (delegation) and is recommended as the evidence for `local_qc_gate`.
- Spec edits in cycle 1 change design text only (`### Settings`, the `invalidate()` contract, the `store.py` API, the state table); no acceptance criterion text changed.

**Recommended follow-up verification steps:**

1. Commit the full final-QC evidence at `e620a83` before the local-QC gate record.
2. On the integration pull request, confirm `Postgres integration (Linux)`, `Privacy scan`, and `CI Required Gate`, then check off AC23, AC29, US2, and US13.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files. All 41 were already checked at the reviewed head (US7 was checked by the cycle-1 executor and is confirmed PASS here), so this review checked off no new item and made no edit to `spec.md` or `user-story.md`.
- AC23, AC29, US2, and US13 stay unchecked (pending integration CI).

### AC Status Summary

- Source: `.dev/active/0063-storage-settings-foundation/spec.md`, `.dev/active/0063-storage-settings-foundation/user-story.md`
- Total AC items: 45 (31 spec, 14 user story)
- Checked off (delivered): 41 (29 spec, 12 user story)
- Remaining (unchecked): 4 (2 spec, 2 user story)
- Items remaining: AC23 (integration module passes in the `postgres-integration` CI job); AC29 (pinned arguments and the `Privacy scan` CI job passes on the branch); US2 (exact `Decimal` on SQLite and on Postgres); US13 (Postgres behavior verified in a Linux CI job)

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0063-storage-settings-foundation/spec.md` | 31 | 29 | 2 | AC23, AC29 pending integration CI. |
| `.dev/active/0063-storage-settings-foundation/user-story.md` | 14 | 12 | 2 | US2, US13 pending integration CI; US7 PASS (cycle-0 FAIL resolved). |
