# Preflight Fixes

Timestamp: 2026-12-03T06-29
Plan: .dev/active/0047-desktop-python-sidecar/plan.2026-12-03T01-04.md
Validator: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan) ok before and after the fixes.

## Fixes

1. `### Helpers and Test Selections` (lock comparer) | unsatisfiable literal whose correction keeps the meaning | The comparer now reports name-to-version differences only. Reason: `poetry.lock` records `typing-extensions` with `groups = ["lint"]`; `referencing` (a `jsonschema` dependency) requires it, so `poetry add --group dev jsonschema` adds `dev` to its `groups`, and a whole-entry comparison would print `CHANGED` and fail the [P1-T1] acceptance "ADDED lines only" although no locked version changes. The stop condition already names version changes.
2. [P4-T3] determinism Grep | literal-formatting defect | Tokens `socket` and `subprocess` replaced by `import socket`, `socket.`, `import subprocess`, `subprocess.`. Reason: [P3-T2] creates `test_sidecar_modules_import_no_network_or_gui_module`, whose denied-module list names `socket` as a string, so the bare token would match and fail the [P4-T3] acceptance although no test opens a socket.
3. [P4-T1] acceptance label | citation correction | `(S22, S24, S25)` changed to `(S22, S24)`; S25 (`requires-python`) is checked by [P4-T3], which already cites it.
4. [P1-T2] task text | clarification of an existing plan rule | The task now states that `ExcelTransaction` (which has no class docstring) and the two edited builders receive docstrings meeting `.claude/rules/self-explanatory-code-commenting.md`, as `## Execution Terms` already requires for code the plan writes; without it the [P4-T4] self-review would report the touched class and functions.
