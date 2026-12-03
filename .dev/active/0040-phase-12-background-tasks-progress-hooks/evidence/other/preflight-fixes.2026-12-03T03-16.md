# Preflight Fixes — Issue #40

Timestamp: 2026-12-03T03-16
Plan: .dev/active/0040-phase-12-background-tasks-progress-hooks/plan.2026-12-02T21-52.md
Command: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan) after the fixes
EXIT_CODE: 0
Output Summary: seven trivial defects fixed in task text and preamble; no task added, removed, or reordered; the installed MCP validator reports the plan valid. The repository has no `scripts/dev_tools/validate_orchestration_artifacts.py`, so the branch-current CLI route is unavailable; the plan has 171 lines and a `## Size Justification` section for its 28 tasks.

## Fixes

1. `## Execution Terms` (code and test rules), commenting rule on edited legacy code: named the existing functions that the plan edits and that lack a docstring (`QifFileParserEmitter.__init__`, `QifFileParserEmitter.parse_transactions`, `DataSession.load_qif`, `DataSession.load_excel`) and the docstrings that must document the new parameters (`parse_qif_unified_protocol`, `load_transactions_with_stats`, `load_excel_rows`, `MatchSession.auto_match`), plus intent comments for the existing comprehensions in `parse_transactions`, each added in the editing task. Reason: `.claude/rules/self-explanatory-code-commenting.md` applies to touched code, and [P6-T6] would otherwise record FAIL rows and restart final QA.
2. `## Execution Terms` (Ruff rules), citation correction: `TC001` and `TC003` are in the `ignore` list of `[tool.ruff.lint]` in `pyproject.toml`; the text no longer states that typing-only first-party imports must move under `if TYPE_CHECKING:`.
3. [P3-T2], validator-blind defect: the patched `parse_qif_unified_protocol` stub accepts `**_kwargs: object`. Without it, after [P3-T4] forwards `progress` and `cancellation`, the stub raises `TypeError`, the broad handler converts it, and `test_load_transactions_with_stats_reraises_operation_cancelled` keeps failing with `DID NOT RAISE`, which makes the [P3-T4] acceptance unsatisfiable. The asserted behavior is unchanged.
4. [P3-T4], validator-blind defect: the patched `open_for_read` returns a new stream per call (the file is read twice), and the QIF text holds an `!Account` block before `!Type:Bank` and at least one entry. `_PATTERN` in `QifFileParserEmitter.parse` matches only account-headed registers, and with zero entries no cancellation check or `advance` runs, so the cancelled-token and reporter-error tests could not fail as named. The asserted behavior is unchanged.
5. [P5-T1], wording correction of the fixture: each bank/Excel pair has its own amount. With one shared amount, bank 0 has three candidates, the second `compare_txn` call raises before any link, and the registry holds no pair rather than `(0, 0)` as the task states. The asserted value `[(2, 2)]` and the expected `AssertionError` are unchanged.
6. [P5-T2], ambiguity correction: the private helper selects an Excel index not linked in the local registry and never consults `self._links`. Once `self._links.clear()` is removed, `self._links` still holds the prior pairs, and consulting it would change the success-path result that spec `### Cancellation and session state` keeps.
7. `## Pre-Mortem` (File size), count correction: physical counts measured with `wc -l` are 634 (`qif_file_parser_emitter.py`), 511 (`match_excel.py`), and 464 (`match_session.py`), not 635, 512, and 465.
