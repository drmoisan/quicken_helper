# Defect Note P4-T1

Timestamp: 2026-12-02T22-25
Command: none (review of the test design against the spec `## Known Defects (Follow-ups)`)
EXIT_CODE: 0
Output Summary: `match_excel` workflow tests avoid the path of F4; no test asserts a defective result.

- Test file: `tests/controllers/test_match_excel_workflows.py`.
- F4 (`emit_qif_transactions` calls `emit_qif(out)`, which for `QTransaction` binds `out` to `with_account` and discards the returned text, so nothing is written): skipped path is any call with a `QTransaction`. `test_emit_qif_transactions_dispatch` and `test_emit_qif_transactions_rejects_object_without_emitter` use stub objects (`OutEmitter`, `TextEmitter`, `SilentObject`) only.
- F1: every `QTransaction` built in the file passes explicit `splits`.
