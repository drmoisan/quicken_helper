# Preflight Fixes (Issue #34)

Timestamp: 2026-12-02T23-36
Plan: .dev/active/0034-data-model-defects-found-by-coverage-research/plan.2026-12-02T18-08.md
Command: preflight review (read-only checks against the tree; MCP `validate_orchestration_artifacts` plan route)
EXIT_CODE: 0
Output Summary: three trivial defects fixed in task text; three substantive defects returned to the planner (see the preflight return).

## Fixes

1. [P0-T4] | count literal | The acceptance said "seven modes"; `### Coverage Helper` defines six (`--save`, `--table`, `--totals`, `--files`, `--compare`, `--changed-lines`). Changed to "six modes".
2. [P1-T2] | missing mechanical step | `QSplit` is imported in `q_transaction.py` only for `_MISSING_SPLITS`; removing the sentinel leaves it unused, and the task check's Ruff step would fail. Added the removal of the `QSplit` import to the task text.
3. [P3-T2] | missing mechanical step | Deleting the two `emit_qif_transactions` tests and their stubs leaves `io` and the `TYPE_CHECKING` import of `Sequence` unused in `tests/controllers/test_match_excel_workflows.py`; the task's Ruff acceptance would fail. Added their removal to the task text.
