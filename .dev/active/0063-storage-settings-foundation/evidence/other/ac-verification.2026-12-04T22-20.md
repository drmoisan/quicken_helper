# ac-verification

Timestamp: 2026-12-04T22-20
Command: AC walk of spec.md and user-story.md against the plan's Acceptance Traceability table and the evidence under FEATURE/evidence/
EXIT_CODE: 0
Output Summary:
- 45 rows (AC1 to AC31, US1 to US14). 42 verified with local evidence; AC23, AC29 (CI part), and US13 (CI part) are pending integration CI and stay unchecked.
- Every test named below ran in final-qc-pytest.2026-12-04T22-15 (1906 passed, 0 failed) or final-qc-jest.2026-12-04T22-16 (590 passed, 0 failed).

| ID | Status | Evidence |
|---|---|---|
| AC1 | Verified | task-check.P1-T1.2026-12-04T12-29 (`poetry check --lock`, import check, Grep for alembic and pydantic); final-qc-python-static.2026-12-04T22-15 |
| AC2 | Verified | tests/storage/test_storage_types.py; task-check.P3-T1.2026-12-04T12-52 |
| AC3 | Verified | tests/storage/test_storage_types.py; task-check.P3-T1.2026-12-04T12-52 |
| AC4 | Verified | tests/storage/test_storage_engines.py, test_storage_database.py; task-check.P3-T2.2026-12-04T12-56, task-check.P3-T4.2026-12-04T13-01 |
| AC5 | Verified | tests/storage/test_storage_upsert.py; task-check.P3-T3.2026-12-04T12-57 |
| AC6 | Verified | tests/storage/test_storage_migrations.py; task-check.P3-T4.2026-12-04T13-01 |
| AC7 | Verified | tests/storage/test_storage_migrations.py; task-check.P3-T4.2026-12-04T13-01 |
| AC8 | Verified | tests/storage/test_storage_migrations.py; task-check.P3-T4.2026-12-04T13-01 |
| AC9 | Verified | tests/storage/test_storage_catalog.py and README heading Grep; task-check.P3-T5.2026-12-04T13-14 |
| AC10 | Verified | tests/storage/test_storage_selection.py; task-check.P4-T1.2026-12-04T21-38 |
| AC11 | Verified | tests/storage/test_storage_selection.py; task-check.P4-T1.2026-12-04T21-38 |
| AC12 | Verified | tests/storage/test_storage_selection.py; task-check.P4-T1.2026-12-04T21-38 |
| AC13 | Verified | tests/storage/test_storage_selection_identity.py; task-check.P4-T2.2026-12-04T21-39 |
| AC14 | Verified | tests/deploy/postgres/test_postgres_compose_file.py; task-check.P4-T3.2026-12-04T21-40 |
| AC15 | Verified | tests/storage/test_storage_postgres_container.py; task-check.P4-T3.2026-12-04T21-40 |
| AC16 | Verified | tests/storage/test_storage_postgres_container.py; task-check.P4-T3.2026-12-04T21-40 |
| AC17 | Verified | tests/settings/test_settings_paths.py, test_settings_model.py; task-check.P2-T1.2026-12-04T12-36 |
| AC18 | Verified | tests/settings/test_settings_validation.py, test_settings_field_checks.py, test_settings_store.py; task-check.P2-T2.2026-12-04T12-39, task-check.P2-T3.2026-12-04T12-42 |
| AC19 | Verified | tests/settings/test_settings_store.py; task-check.P2-T3.2026-12-04T12-42 |
| AC20 | Verified | tests/credentials/test_credential_store.py, test_keyring_credential_store.py; task-check.P2-T4.2026-12-04T12-44 |
| AC21 | Verified | tests/credentials/test_credential_policy.py; task-check.P2-T4.2026-12-04T12-44 |
| AC22 | Verified | task-check.P7-T2.2026-12-04T22-03 (pin check, actionlint exit 0, needs counts 7 and 8, no POSTGRES_PASSWORD); task-check.P7-T3.2026-12-04T22-04 (CLAUDE.md and guide Greps) |
| AC23 | Local part verified; CI part pending integration CI (unchecked) | task-check.P7-T1.2026-12-04T22-02 (static checks, integration marker, skip reason); deviation-integration-lane.2026-12-04T22-02; the `Postgres integration (Linux)` job run is pending integration CI |
| AC24 | Verified | task-check.P7-T4.2026-12-04T22-04 (E2 Grep, one hunk inside E2) |
| AC25 | Verified | tests/sidecar/test_sidecar_contract.py and tests/desktop/contracts/protocol-v1.contract.test.ts; task-check.P5-T3.2026-12-04T21-54 |
| AC26 | Verified | tests/sidecar/test_sidecar_settings_handlers.py (including -32007 busy and `storage_error_to_rpc`); task-check.P5-T1.2026-12-04T21-42, task-check.P5-T3.2026-12-04T21-54 |
| AC27 | Verified | tests/sidecar/test_sidecar_foundation_services.py; task-check.P5-T1.2026-12-04T21-42 |
| AC28 | Verified | tests/scripts/privacy/test_privacy_sources.py (unquote cases, hypothesis round trip, quoted headers); task-check.P6-T2.2026-12-04T22-00 |
| AC29 | Local part verified; CI part pending integration CI (unchecked) | `test_reader_passes_exact_git_arguments`, `test_default_runner_success` (task-check.P6-T1.2026-12-04T21-57); privacy-tree-scan.2026-12-04T22-18; the `Privacy scan` CI job on the branch is pending integration CI |
| AC30 | Verified | final-qc-python-static.2026-12-04T22-15, final-qc-pytest.2026-12-04T22-15, final-qc-typescript-static.2026-12-04T22-16, final-qc-jest.2026-12-04T22-16, coverage-per-file.2026-12-04T22-16, scope-check.2026-12-04T22-17 |
| AC31 | Verified | task-check.P7-T5.2026-12-04T22-06 (first line, text Greps, tree scan); privacy-tree-scan.2026-12-04T22-18 |
| US1 | Verified | AC10 and AC17 evidence (default SQLite, ready, no prompt) |
| US2 | Verified (SQLite run locally; Postgres type compiled locally, Postgres round trip in the integration test that runs in CI) | AC2, AC3 evidence; tests/storage/test_storage_postgres_integration.py exact decimal round trip (task-check.P7-T1.2026-12-04T22-02) |
| US3 | Verified | AC11 evidence |
| US4 | Verified | AC13 evidence |
| US5 | Verified | AC14 to AC16 evidence |
| US6 | Verified | AC15 and AC26 tests; scope-check.2026-12-04T22-17 (suppression and determinism Greps); privacy-tree-scan.2026-12-04T22-18 (PRV007=0) |
| US7 | Verified | AC17 and AC18 evidence |
| US8 | Verified | AC19 evidence |
| US9 | Verified | AC21 evidence |
| US10 | Verified | AC25 to AC27 evidence |
| US11 | Verified | AC6 to AC9 evidence |
| US12 | Verified | AC28 and AC29 local evidence |
| US13 | Local part verified; Linux CI part pending integration CI (unchecked) | Unit lane uses in-memory SQLite and fakes (scope-check.2026-12-04T22-17); the Linux CI job run is pending integration CI |
| US14 | Verified | task-check.P7-T3.2026-12-04T22-04, task-check.P7-T4.2026-12-04T22-04 |
