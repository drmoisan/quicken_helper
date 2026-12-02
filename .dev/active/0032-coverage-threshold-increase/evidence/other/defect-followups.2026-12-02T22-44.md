# Defect Follow-ups

Timestamp: 2026-12-02T22-44
Command: none (consolidation of the `defect-note.*.md` artifacts, the task checks, and the spec `## Known Defects (Follow-ups)` and `## Follow-ups` for the orchestrator)
EXIT_CODE: 0
Output Summary: one entry each for F1, F2, F3, F4, F5, F6, F11, D1, and D2, plus the agent memory files that restate 64% and 44%. No test asserts a defective result; no production file was changed. Recommended action for each F entry: a follow-up bug entry.

## Defects

### F1 — `QTransaction` emitter writes spurious split lines for a transaction without explicit splits

- Cause: `emit_category` and `emit_qif` test the truthiness of the shared `_MISSING_SPLITS` sentinel.
- Cited by: `defect-note.P1-T1.2026-12-02T21-55.md`, `defect-note.P4-T1.2026-12-02T22-25.md`.
- Test files that avoid the path (every `QTransaction` passes explicit `splits`): `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`, `tests/controllers/test_match_excel_workflows.py`, `tests/controllers/test_match_session_internals.py`, `tests/controllers/test_io_service_errors.py`.

### F2 — `QTransaction.to_dict` raises `NotImplementedError` for a non-default account

- Cause: `QAccount.to_dict` raises by design; `splits` is also serialized with `str(list)`.
- Cited by: `defect-note.P1-T1.2026-12-02T21-55.md`; noted in `task-check.P4-T3.2026-12-02T22-26.md`.
- Test files that avoid the path (default account only; no assertion on the serialized `splits` value): `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`, `tests/controllers/test_io_service_errors.py`.

### F3 — investment security fields from the QIF parser are dropped

- Cause: `qif_file_parser_emitter.py` stores them under `_security`, and `from_dict` drops them.
- Cited by: `defect-note.P2-T3.2026-12-02T22-05.md`.
- Test file that avoids the path (no `!Type:Invst` transaction with security codes is parsed): `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py`.

### F4 — `match_excel.emit_qif_transactions` writes nothing for `QTransaction`

- Cause: `emit_qif(out)` binds `out` to `with_account`, and the returned text is discarded.
- Cited by: `defect-note.P4-T1.2026-12-02T22-25.md`.
- Test file that avoids the path (stub emitters only): `tests/controllers/test_match_excel_workflows.py`.

### F5 — non-deterministic payee order in `excel_transaction.extract_string_field_from_rows`

- Cause: the function joins a `set`, so the order of more than one distinct value depends on the string hash seed.
- Cited by: `defect-note.P2-T1.2026-12-02T22-03.md`.
- Test file that avoids the path (one distinct value only): `tests/data_model/excel/test_excel_transaction.py`.

### F6 — `core_util.from_dict` with a dataclass target and a non-mapping source raises `AttributeError`

- Cause: the `TypeError` message is formatted with `src.keys()`, which a non-mapping source lacks (research finding; not in the spec list).
- Cited by: `defect-note.P3-T1.2026-12-02T22-08.md`.
- Test file that avoids the path (mapping sources only): `tests/utilities/test_core_util_convert_value.py`.

### F11 — `tests/gui_viewers/test_app.py` reaches the real Windows DPI call

- Cause: `test_app_init_builds_tabs` reaches `detect_system_font_scale()`.
- Cited by: plan task [P6-T4] and `task-check.P6-T4.2026-12-02T22-37.md` (no separate defect note; no new test is in the path).
- Test file that avoids the path: `tests/gui_viewers/test_gui_viewers_package.py`, which replaces `quicken_helper.gui_viewers.app` in `sys.modules` with a stub module. `tests/gui_viewers/test_app.py` was not edited.

## Decisions

### D1 — delete `quicken_helper/gui_viewers/utils.py`

The module is imported by no production module. Not changed in this feature; it remains in the coverage denominator at 14/112 lines and 0/46 branches in `final-qc-pytest.2026-12-02T22-40.md`.

### D2 — existing `# pragma: no cover` in `quicken_helper/gui_viewers/category_popout.py`

The pragma at line 12 (the `mex = None` import fallback) predates this feature. Not changed in this feature; no new pragma was added (see `coverage-comparison.2026-12-02T22-41.md`).

## Other observations (not in the spec list)

- F8 (research): `helpers.apply_multi_payee_filters.run_filter` re-evaluates `mod.filter_by_payee(...)` per element; no test counts filter calls (`task-check.P6-T1.2026-12-02T22-34.md`).
- F9 (research): `ExcelTransaction` dataclass-generated `__eq__`; no test asserts equality (`defect-note.P2-T1.2026-12-02T22-03.md`).
- `qif_file_parser_emitter._normalize_group` empty-header warning branches are unreachable through `parse` (`defect-note.P2-T3.2026-12-02T22-05.md`).
- `match_session.nonmatch_reason` formats `payee_sim` with `:.2f`, so a text `payee_sim` feature on the best candidate would raise `ValueError`; `compare_txn` always produces a float (`task-check.P4-T2.2026-12-02T22-25.md`).
- `transaction_compare._norm` empty-input return (line 30) has no public path (`task-check.P4-T4.2026-12-02T22-28.md`).

## Agent memory files that restate 64% and 44%

These become stale after the threshold raise and are updated by their owning agents:

- `.claude/agent-memory/feature-review/project_legacy_modified_file_findings.md` (line 8: modified-file threshold "64% line / 44% branch").
- `.claude/agent-memory/task-researcher/MEMORY.md` (line 3: index entry citing the "64%/44% floors").
- `.claude/agent-memory/task-researcher/project_coverage_branch_margin.md` (lines 3 and 8: description and body citing the 64%/44% floors and the issue #28 totals).
