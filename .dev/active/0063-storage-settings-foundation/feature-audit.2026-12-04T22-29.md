# Feature Audit: Storage, Settings, and Credential Foundation (#63)

---

**Audit Date:** 2026-12-04
**Feature Folder:** `.dev/active/0063-storage-settings-foundation`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/storage-settings-foundation-63-r1`
**Work Mode:** `full-feature`
**Audit Type:** Initial audit (epic child, `child_ci: integration_only`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` (resolved `2f4e93851d24e9ead17eea0030fea584895494ed`)
- **Head branch/commit:** `feature/storage-settings-foundation-63-r1` (commit `ee63acd6d5bf489ec08ec2e76add0ed12ed2e670`; no pull request and no workflow run at review time)
- **Merge base:** `2f4e93851d24e9ead17eea0030fea584895494ed`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-04 22:23:24 UTC at the reviewed head) and `git diff 2f4e938..ee63acd` (141 paths)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0063-storage-settings-foundation/evidence/**` (Phase 0 baselines; task checks P1-T1 to P7-T5; phase gates P1-P7; final-QC records at 22:15 and 22:16; `coverage-per-file.2026-12-04T22-16.md`; `scope-check.2026-12-04T22-17.md`; `privacy-tree-scan.2026-12-04T22-18.md`; `self-review.2026-12-04T22-20.md`; `ac-verification.2026-12-04T22-20.md`; two deviation records; `follow-ups.2026-12-04T22-19.md`)
  - Additional evidence: reviewer reads of the production code and diffs, `artifacts/python/coverage.json`, `artifacts/typescript/coverage/coverage-summary.json`, and a reviewer reproduction of the selector with an invalid settings file (see `policy-audit.2026-12-04T22-29.md` section 8)
- **Feature folder used:** `.dev/active/0063-storage-settings-foundation`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (AC1-AC31) and `user-story.md` `## Acceptance Criteria` (US1-US14)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The `spec.md` Definition of Done and test-plan checklists are not AC sections and are not counted.
- **Scope note:** AC23, AC29 (Privacy scan part), US13, and the Postgres half of US2 depend on the CI run of the integration pull request (`child_ci: integration_only`). Per `### CI-Dependent Criteria` of the `acceptance-criteria-tracking` skill they stay unchecked and are recorded as UNVERIFIED (pending-CI).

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
| 1 | AC1 dependencies | PASS | `pyproject.toml` adds `sqlalchemy ^2.1`, `psycopg ^3.3 [binary]`, `keyring ^25.7` in `[tool.poetry.dependencies]`; no `alembic` or `pydantic`; `poetry check --lock` exit 0. | `git diff 2f4e938..HEAD -- pyproject.toml`; `final-qc-python-static.2026-12-04T22-15.md` | Already checked |
| 2 | AC2 decimal round trip | PASS | `test_storage_types.py`; `types.py` binds text on SQLite and `Numeric(p, s)` elsewhere. | code read; final-QC pytest | Already checked |
| 3 | AC3 decimal rejection | PASS | `test_exact_decimal_rejects_invalid_values`, type rejection tests; `Inexact` and `InvalidOperation` traps. | code read | Already checked |
| 4 | AC4 database and engines | PASS | `test_storage_database.py`, `test_storage_engines.py`. | `task-check.P3-T2`, `task-check.P3-T4` | Already checked |
| 5 | AC5 upsert | PASS | `test_storage_upsert.py`; `upsert.py` 27/27, 14/14. | final-QC pytest | Already checked |
| 6 | AC6 registry errors | PASS | `test_storage_migrations.py`. | final-QC pytest | Already checked |
| 7 | AC7 runner ordering | PASS | `test_storage_migrations.py`. | final-QC pytest | Already checked |
| 8 | AC8 atomic failure, schema ahead | PASS | `test_storage_migrations.py`. | final-QC pytest | Already checked |
| 9 | AC9 catalog and README | PASS | `test_storage_catalog.py`; `quicken_helper/storage/README.md`. | `task-check.P3-T5` | Already checked |
| 10 | AC10 SQLite default | PASS | `test_storage_selection.py`. Scoped to `storage.engine = "sqlite"`; the invalid-file defect is evaluated under US7. | final-QC pytest | Already checked |
| 11 | AC11 PostgreSQL unavailable | PASS | `test_storage_selection.py`; `_probe` never calls `sqlite` while the setting is `postgres`. | code read | Already checked |
| 12 | AC12 credential failure | PASS | `test_storage_selection.py`. | final-QC pytest | Already checked |
| 13 | AC13 identity | PASS | `test_storage_selection_identity.py`. | final-QC pytest | Already checked |
| 14 | AC14 compose file | PASS | `deploy/postgres/compose.yaml` matches the shape; `test_postgres_compose_file.py`. | file read | Already checked |
| 15 | AC15 helper `up` | PASS | `test_storage_postgres_container.py`; password only in the env mapping. | code read | Already checked |
| 16 | AC16 helper errors | PASS | `test_storage_postgres_container.py`; `main` returns 1 and 2. | code read | Already checked |
| 17 | AC17 data directory and defaults | PASS | `test_settings_paths.py`, `test_settings_model.py`. | `task-check.P2-T1` | Already checked |
| 18 | AC18 load behavior | PASS | `test_load_invalid_file_reports_errors_and_keeps_file` and related tests; `load()` itself writes nothing. | code read | Already checked; the later overwrite by the selector is a separate path (US7) |
| 19 | AC19 update behavior | PASS | `test_update_*`, `test_local_file_system_writes_temp_file_then_replaces`. | code read | Already checked |
| 20 | AC20 credential stores | PASS | `test_credential_store.py`, `test_keyring_credential_store.py`. | final-QC pytest | Already checked |
| 21 | AC21 retailer policy | PASS | `test_credential_policy.py`. | final-QC pytest | Already checked; vault-failure ordering is a Medium code-review note |
| 22 | AC22 CI job and `CLAUDE.md` | PASS | Job `postgres-integration` on `ubuntu-latest`, `postgres:16`, trust auth, no password literal, `pytest -m integration tests/storage`, in both `needs` lists; `CLAUDE.md` sections updated. | `git diff 2f4e938..HEAD -- .github/workflows/ci.yml CLAUDE.md` | Already checked |
| 23 | AC23 integration module and CI pass | UNVERIFIED | Module is integration-marked and skips with a reason when the URL is unset (code read). No CI run exists. | `gh run list --branch feature/storage-settings-foundation-63-r1` (empty) | pending-CI (awaiting_ci) |
| 24 | AC24 epic E2 | PASS | E2 states SQLite when Postgres is not configured and `unavailable` without fallback for an unreachable Postgres. | `git diff 2f4e938..HEAD -- .dev/epics/all-in-one-helper/epic.md` | Already checked |
| 25 | AC25 protocol | PASS | Three method schemas, six examples, `protocol_version` 1.0; contract tests on both sides pass. | final-QC pytest and Jest | Already checked |
| 26 | AC26 handlers | PASS | `test_sidecar_settings_handlers.py` (-32602, -32003, -32007, no secret); `test_storage_error_to_rpc_returns_invalid_state_storage`. | test inventory | Already checked |
| 27 | AC27 lazy services | PASS | `test_nothing_built_until_first_call`, `test_update_settings_invalidates_selector_on_storage_change`, `test_update_settings_applies_retailer_password_policy`. | test inventory | Already checked |
| 28 | AC28 diff unquoting | PASS | `test_privacy_sources.py` with the `hypothesis` round trip; `sources.py` 100% / 100%. | diff read | Already checked |
| 29 | AC29 pinned arguments and Privacy scan CI | UNVERIFIED | Pinned argument tuples present and tested locally; local tree scan clean. The `Privacy scan` CI job has not run. | `privacy-tree-scan.2026-12-04T22-18.md` | pending-CI (awaiting_ci); local half PASS |
| 30 | AC30 unit-test constraints, toolchain, coverage | PASS | Final-QC records exit 0; every changed production file above 85% / 75% (lowest 97.37% line, 95.00% branch). | reviewer read of `coverage.json` | Already checked |
| 31 | AC31 LICENSE | PASS | MIT text, first line `MIT License`, copyright line as specified; tree scan clean. | `task-check.P7-T5` | Already checked |
| 32 | US1 first start | PASS | No settings file gives defaults, SQLite in the data directory, `ready`, no prompt (AC10, AC17). | final-QC pytest | Already checked |
| 33 | US2 exact Decimal on SQLite and Postgres | UNVERIFIED | SQLite round trip and rejection verified (AC2, AC3). The Postgres round trip is exercised only by the integration test, which has not run. | `deviation-integration-lane.2026-12-04T22-02.md` | pending-CI; unchecked by this review (was checked at the head) |
| 34 | US3 unreachable Postgres | PASS | AC11 evidence; refresh returns to `ready` with a working engine (selector tests). | final-QC pytest | Already checked |
| 35 | US4 identity mismatch | PASS | AC13 evidence. | final-QC pytest | Already checked |
| 36 | US5 container helper | PASS | AC14-AC16 evidence. | final-QC pytest | Already checked |
| 37 | US6 no secret exposure | PASS | AC15, AC26 tests; scope-check Greps; privacy tree scan PRV007=0. | evidence read | Already checked |
| 38 | US7 settings validated, invalid file left unchanged | FAIL | Load leaves the file unchanged (AC18), but the first storage probe after an invalid load overwrites the file with defaults through identity adoption and opens SQLite even when the file names `postgres` (reviewer reproduction). | reviewer script `probe_invalid63.py` | Blocking finding 1; unchecked by this review (was checked at the head) |
| 39 | US8 partial, validated, atomic updates | PASS | AC19 evidence. | final-QC pytest | Already checked |
| 40 | US9 retailer passwords opt-in | PASS | AC21, AC27 evidence. A vault failure during deletion leaves the password (Medium note, not a criterion failure under normal operation). | test inventory | Already checked |
| 41 | US10 sidecar methods | PASS | AC25-AC27 evidence. | final-QC pytest and Jest | Already checked |
| 42 | US11 downstream migrations | PASS | AC6-AC9 evidence. | final-QC pytest | Already checked |
| 43 | US12 privacy scanner paths and pins | PASS | AC28 and the local half of AC29. | diff read | Already checked |
| 44 | US13 Postgres in Linux CI; unit lane constraints | UNVERIFIED | Unit lane constraints verified (scope-check); the Linux CI job has not run. | `gh run list` (empty) | pending-CI (awaiting_ci) |
| 45 | US14 epic E2 and `CLAUDE.md` | PASS | AC22, AC24 evidence. | diffs | Already checked |

---

## Summary

**Overall Feature Readiness:** FAIL (one failed criterion with a code defect; four criteria pending CI)

**Criteria summary:**
- **PASS:** 40 criteria (29 spec, 11 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 4 criteria (AC23, AC29, US2, US13; pending-CI)
- **FAIL:** 1 criterion (US7)

**Top gaps preventing PASS:**

1. US7: an invalid settings file is overwritten and the engine switches to SQLite on the first storage probe (blocking, autonomous, design scope).
2. AC23, AC29, US2, US13: the `Postgres integration (Linux)` and `Privacy scan` CI jobs have not run (blocking, awaiting_ci).

**Assessment of the disclosed handling:**

- Integration lane not run locally (`deviation-integration-lane.2026-12-04T22-02.md`): consistent with the test-execution policy; the CI run remains required.
- Final-QA restarts (`deviation-final-qa-restart.2026-12-04T22-14.md`): the `validation.py` split and the test environment fix are behavior-neutral and covered.
- Follow-up on missing-field defaults: owner confirmation requested; not a criterion.

**Recommended follow-up verification steps:**

1. After remediation, re-run the selector and settings test selections and confirm a test for the `invalid_file` source with engine `postgres`.
2. On the integration pull request, confirm `Postgres integration (Linux)`, `Privacy scan`, and `CI Required Gate`, then check off AC23, AC29, US2, and US13.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files; all 40 were already checked at the committed head, so this review checked off no new item.
- This review changed two items in `user-story.md` from checked to unchecked because they are not delivered and verified: US2 (Postgres half pending CI) and US7 (FAIL, blocking finding 1). The criterion text is unchanged.
- AC23, AC29, and US13 were already unchecked and stay unchecked (pending-CI).

### AC Status Summary

- Source: `.dev/active/0063-storage-settings-foundation/spec.md`, `.dev/active/0063-storage-settings-foundation/user-story.md`
- Total AC items: 45 (31 spec, 14 user story)
- Checked off (delivered): 40 (29 spec, 11 user story)
- Remaining (unchecked): 5 (2 spec, 3 user story)
- Items remaining: AC23 (integration module passes in the `postgres-integration` CI job); AC29 (pinned arguments and the `Privacy scan` CI job passes on the branch); US2 (exact `Decimal` on SQLite and on Postgres); US7 (invalid settings file reported while the defaults are used and the file is left unchanged); US13 (Postgres behavior verified in a Linux CI job)

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0063-storage-settings-foundation/spec.md` | 31 | 29 | 2 | AC23, AC29 pending-CI. |
| `.dev/active/0063-storage-settings-foundation/user-story.md` | 14 | 11 | 3 | US2, US13 pending-CI; US7 FAIL (unchecked by this review). |
