# Preflight Fixes, Round Two (Issue #34)

Timestamp: 2026-12-02T23-40
Plan: .dev/active/0034-data-model-defects-found-by-coverage-research/plan.2026-12-02T18-08.md
Command: preflight review of the revised plan (read-only checks against the tree and `artifacts/python/coverage.json`; MCP `validate_orchestration_artifacts` plan route)
EXIT_CODE: 0
Output Summary: the three round-one defects are resolved; one trivial clarification fixed in place; no substantive defect remains.

## Fixes

1. `### Coverage Helper` `--compare` | unstated data source and exit-arc handling | `coverage.json` carries `executed_lines`, `missing_lines`, `executed_branches`, and `missing_branches` per file, and the current report holds 42 branch arcs with a negative (exit) endpoint. Added the field names and the rule that a negative endpoint is mapped through its absolute line number and keeps its sign.
