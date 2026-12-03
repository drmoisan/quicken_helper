# Acceptance Criteria Verification (Issue #36, [P4-T7])

Timestamp: 2026-12-03T01-39
Command: evidence review of `FEATURE/evidence/` against `spec.md` `## Acceptance Criteria`
EXIT_CODE: 0
Output Summary: AC-1 to AC-16 PASS, each with the evidence artifact named below; checked off in `spec.md`. AC-17 (CI-dependent) is pending CI and stays unchecked for the orchestrator.

- Source: `spec.md` (work mode `full-bug`).

| AC | Status | Evidence artifact(s) |
|---|---|---|
| AC-1 | PASS | `evidence/regression-testing/fail-before.parser-ac1.2026-12-03T01-13.md`; `evidence/regression-testing/pass-after.parser.2026-12-03T01-27.md` |
| AC-2 | PASS | `evidence/regression-testing/fail-before.parser.2026-12-03T01-26.md`; `evidence/regression-testing/pass-after.parser.2026-12-03T01-27.md` |
| AC-3 | PASS | `evidence/regression-testing/fail-before.parser.2026-12-03T01-26.md`; `evidence/regression-testing/pass-after.parser.2026-12-03T01-27.md` |
| AC-4 | PASS | `evidence/regression-testing/fail-before.parser.2026-12-03T01-26.md` (9 rows fail, control passes); `evidence/regression-testing/pass-after.parser.2026-12-03T01-27.md` |
| AC-5 | PASS | `evidence/regression-testing/fail-before.parser.2026-12-03T01-26.md` (offset-4 row fails, 7 controls pass); `evidence/regression-testing/pass-after.parser.2026-12-03T01-27.md` |
| AC-6 | PASS | `evidence/regression-testing/fail-before.parser.2026-12-03T01-26.md`; `evidence/regression-testing/pass-after.parser.2026-12-03T01-27.md` |
| AC-7 | PASS | `evidence/qa-gates/final-qc-pytest.2026-12-03T01-35.md` (889 passed, including the named unchanged tests); `evidence/other/scope-check.2026-12-03T01-37.md` (unmodified-path diff empty; `q_account.py` unchanged) |
| AC-8 | PASS | `evidence/regression-testing/fail-before.writer.2026-12-03T01-32.md`; `evidence/regression-testing/pass-after.writer.2026-12-03T01-34.md`; `evidence/regression-testing/writer-text.before.2026-12-03T01-32.md`; `evidence/regression-testing/writer-text.after.2026-12-03T01-34.md` |
| AC-9 | PASS | `evidence/regression-testing/fail-before.writer.2026-12-03T01-32.md`; `evidence/regression-testing/pass-after.writer.2026-12-03T01-34.md` |
| AC-10 | PASS | `evidence/regression-testing/fail-before.is-valid.2026-12-03T01-28.md`; `evidence/regression-testing/pass-after.is-valid.2026-12-03T01-30.md`; docstrings reviewed in `evidence/qa-gates/self-review.2026-12-03T01-39.md` |
| AC-11 | PASS | `evidence/regression-testing/fail-before.writer.2026-12-03T01-32.md`; `evidence/regression-testing/pass-after.writer.2026-12-03T01-34.md`; `evidence/regression-testing/writer-text.after.2026-12-03T01-34.md` (merge record) |
| AC-12 | PASS | `evidence/other/intentional-test-updates.2026-12-03T01-38.md` |
| AC-13 | PASS | `evidence/other/scope-check.2026-12-03T01-37.md` |
| AC-14 | PASS | `evidence/other/scope-check.2026-12-03T01-37.md` (token counts unchanged; `pyproject.toml` and `poetry.lock` unchanged) |
| AC-15 | PASS | `evidence/qa-gates/coverage-per-file.2026-12-03T01-36.md`; `evidence/qa-gates/final-qc-pytest.2026-12-03T01-35.md`; baseline `evidence/baseline/pytest-coverage-baseline.2026-12-03T01-12.md` |
| AC-16 | PASS | `evidence/qa-gates/final-qc-python-static.2026-12-03T01-35.md`; `evidence/qa-gates/final-qc-pytest.2026-12-03T01-35.md`; line counts in `evidence/other/scope-check.2026-12-03T01-37.md` |
| AC-17 | PENDING CI | Orchestrator-verified `CI` run on the pull-request head |
