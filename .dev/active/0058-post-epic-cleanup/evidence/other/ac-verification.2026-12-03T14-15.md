# AC Verification

Timestamp: 2026-12-03T14-15
Command: review of the evidence named in each row against `spec.md` AC1 to AC26
EXIT_CODE: 0
Output Summary: 23 PASS; AC19, AC20, and AC26 pending the orchestrator's `ci-run` artifact.

| AC | Status | Evidence |
|---|---|---|
| AC1 | PASS | `evidence/regression-testing/transfer-overwrite-fail-before.2026-12-03T13-52.md` (fails before); both tests pass after [P1-T3] (`task-check.P1-T3.2026-12-03T13-54.md`). |
| AC2 | PASS | `tests/controllers/test_transfer_guard.py`; `task-check.P1-T2.2026-12-03T13-52.md`. |
| AC3 | PASS | `tests/controllers/test_match_excel_transfers.py`; `task-check.P1-T3.2026-12-03T13-54.md`. |
| AC4 | PASS | `test_apply_changes_non_transfer_pair_as_before`, `test_apply_does_not_count_transfer_without_excel_splits`; `task-check.P1-T3.2026-12-03T13-54.md`. |
| AC5 | PASS | `tests/controllers/test_category_match_session_transfers.py`; `task-check.P1-T4.2026-12-03T13-55.md`. |
| AC6 | PASS | `tests/sidecar/test_sidecar_handlers_session.py`, `test_save_merged_reports_nonzero_transfer_count`; `task-check.P2-T1.2026-12-03T13-56.md`, `task-check.P2-T3.2026-12-03T14-00.md`. |
| AC7 | PASS | Schema and example files; Python and TypeScript contract tests; `task-check.P2-T2.2026-12-03T13-59.md`, `task-check.P2-T3.2026-12-03T14-00.md`. |
| AC8 | PASS | `test_protocol_version_stays_1_0`; never-edited diff empty (`qa-gates/scope-check.2026-12-03T14-13.md`). |
| AC9 | PASS | `tests/desktop/renderer/merge/rowFormat.test.ts`, `TransactionMatchView.transfers.test.tsx`; `task-check.P2-T4.2026-12-03T14-01.md`, `task-check.P2-T5.2026-12-03T14-02.md`. |
| AC10 | PASS | `test_legacy_write_keeps_digit_only_date_text`; `task-check.P3-T1.2026-12-03T14-03.md`. |
| AC11 | PASS | `tests/utilities/test_csv_profiles.py`; Pyright 0 errors; `except Exception` Grep 0; `task-check.P3-T2.2026-12-03T14-04.md`. |
| AC12 | PASS | spec `## Out of Scope`; `evidence/other/follow-ups.2026-12-03T14-13.md`; never-edited diff empty (`scope-check.2026-12-03T14-13.md`). |
| AC13 | PASS | `tests/controllers/test_pipeline_step.py`; `task-check.P3-T3.2026-12-03T14-06.md`. |
| AC14 | PASS | Docstring rows in `qa-gates/self-review.2026-12-03T14-15.md`. |
| AC15 | PASS | `task-check.P4-T1.2026-12-03T14-08.md`. |
| AC16 | PASS | `qa-gates/threshold-step-check.2026-12-03T14-09.md`; `task-check.P4-T2.2026-12-03T14-09.md`. |
| AC17 | PASS | `task-check.P4-T3.2026-12-03T14-09.md`. |
| AC18 | PASS | `evidence/other/dependency-review-precheck.2026-12-03T14-10.md` (HTTP 404, defer branch); `task-check.P4-T4.2026-12-03T14-10.md`. |
| AC19 | PENDING (CI) | Orchestrator `ci-run` artifact for the pull-request run (`Workflow lint`). |
| AC20 | PENDING (CI) | Orchestrator `ci-run` artifact for the pull-request run (every `CI` check, `CI Required Gate`). |
| AC21 | PASS | `qa-gates/coverage-per-file.2026-12-03T14-13.md`; `final-qc-pytest.2026-12-03T14-11.md`; `final-qc-jest.2026-12-03T14-12.md`. |
| AC22 | PASS | Line counts in `qa-gates/scope-check.2026-12-03T14-13.md` (max 641). |
| AC23 | PASS | Determinism Grep 0 matches (`scope-check.2026-12-03T14-13.md`). |
| AC24 | PASS | Duplicate basenames 0 (`scope-check.2026-12-03T14-13.md`). |
| AC25 | PASS | `final-qc-python-static.2026-12-03T14-11.md`, `final-qc-pytest.2026-12-03T14-11.md`, `final-qc-typescript-static.2026-12-03T14-12.md`, `final-qc-jest.2026-12-03T14-12.md`. |
| AC26 | PENDING (CI) | Orchestrator `ci-run` artifact for the pull-request run (`quality-checks7 / Code Quality & Tests (3.13)`). |
