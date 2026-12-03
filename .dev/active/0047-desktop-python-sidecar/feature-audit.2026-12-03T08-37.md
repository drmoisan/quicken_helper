# Feature Audit: Desktop Python Sidecar (#47)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0047-desktop-python-sidecar`
**Base Branch:** `epic/gui-modernization-integration`
**Head Branch:** `feature/desktop-python-sidecar-47`
**Work Mode:** `full-feature`
**Audit Type:** First review

---

## Scope and Baseline

- **Base branch:** `epic/gui-modernization-integration` (merge base commit `546ad3f8868960b70dd6f9c2e13b0fa4118bde58`)
- **Head branch/commit:** `feature/desktop-python-sidecar-47` (commit `a92df6e53151910d182acc4ea72f638ea6495895`, pull request #52)
- **Merge base:** `546ad3f8868960b70dd6f9c2e13b0fa4118bde58`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-03 08:32:22 UTC at head `a92df6e53151910d182acc4ea72f638ea6495895`) and `git diff 546ad3f..a92df6e`
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0047-desktop-python-sidecar/evidence/**`
  - Additional evidence: `gh pr checks 52`, `gh pr view 52 --json headRefOid,baseRefName,state,body`, and the log of job 144118802241 of run 47067686935 (reviewer runs); reviewer read of `artifacts/python/coverage.json` of the final run; reviewer Grep of the test modules for the named tests
- **Feature folder used:** `.dev/active/0047-desktop-python-sidecar`
- **Requirements source:** `spec.md` (27 criteria, S1 to S27 in file order) and `user-story.md` (12 criteria, U1 to U12 in file order)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The six early-draft items in `issue.md` are covered by the spec criteria and are not evaluated separately.
- **Scope note:** All 39 criteria are checked in the committed head (reviewer Grep: 27 and 12 `- [x]` lines, 0 `- [ ]` lines; the branch diff of both files changes checkbox state only). Policy conditions are recorded in `policy-audit.2026-12-03T08-37.md`.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0047-desktop-python-sidecar/spec.md` — S1 to S27
- `.dev/active/0047-desktop-python-sidecar/user-story.md` — U1 to U12

### From spec.md

1. S1: each D3 request method implemented under its exact name; `system.handshake` returns the sorted list in `methods`.
2. S2: `task.progress` and `task.finished` emitted with the spec params.
3. S3: contract tree with envelope, errors, common, 16 method schemas, 2 notification schemas, and `examples/`, all Draft 2020-12.
4. S4: contract tests drive every method and notification through the dispatcher with in-memory streams and validate each message with `jsonschema`.
5. S5: every example validated; completeness test for methods, notifications, and D4 error examples.
6. S6: differential `convert.run` test against `run_conversion_pipeline` with a negative control.
7. S7: per-task order response, progress, single `task.finished`, nothing later, under `InlineExecutor`.
8. S8: `fraction` for a known total, `null` for unknown; emission on `start` and integer-percentage change only.
9. S9: mid-run and pre-start cancellation finish `cancelled` with -32006, no real waits.
10. S10: each D4 code produced by a tested path with its D4 name as `message`.
11. S11: busy gate -32007; control methods served during a task.
12. S12: handshake major mismatch -32001; minor difference accepted; malformed -32602.
13. S13: zero-based `index`; pair/unpair by index only; out of range -32602; equal-value rows.
14. S14: a successful load drops both match sessions; a following `match.*.list` returns -32002.
15. S15: `session.save` both targets through injected services; existing path with `overwrite` false -32003 before any task.
16. S16: `ExcelTransaction.txn_id` with `compare=False`, set to `group.gid` in both builders, equal and hash equal, carried in payloads.
17. S17: existing tests of three named files pass without modification of existing test functions.
18. S18: no network import in the sidecar; full in-memory session test.
19. S19: standard output carries protocol messages only; logs and `print` reach standard error.
20. S20: `python -m quicken_helper.sidecar` entry point; `runpy` test; `main()` returns 0 after shutdown and end of input.
21. S21: Tk modules and their tests unchanged; `tests/gui_viewers/` pass.
22. S22: `jsonschema` in the development group only; lock updated; `poetry check --lock` passes; no import under `quicken_helper/`.
23. S23: every new or modified production file at 85% line and 75% branch; no exclusion.
24. S24: Pyright strict 0 errors; Black and Ruff pass; no new suppression.
25. S25: `requires-python` stays `>=3.12`; no newer feature.
26. S26: new test files under `tests/sidecar/`, named `test_sidecar_<module>.py`, basenames unique.
27. S27: no temporary file, sleep, real timer or event, network connection, or subprocess in tests.

### From user-story.md

28. U1: start with `python -m quicken_helper.sidecar`; stdio JSON-RPC; no port; logs on standard error only.
29. U2: handshake `"1.0"` returns versions and sorted methods; different major -32001.
30. U3: schemas and examples per method and notification; contract tests with `jsonschema`.
31. U4: long-running methods return `task_id` at once; single `task.finished` after progress; deterministic.
32. U5: `task.cancel` ends a running or pending task `cancelled` with -32006; unknown id -32005.
33. U6: `convert.run` output identical to `run_conversion_pipeline`; differential test.
34. U7: `convert.run` and `session.save` refuse an existing path unless `overwrite`.
35. U8: zero-based `index`; pairing by index only; correct row among equal values.
36. U9: Excel rows carry `txn_id` equal to the group identifier.
37. U10: each D4 code produced by a tested path.
38. U11: Tk modules and their tests unchanged and pass.
39. U12: per-file coverage thresholds; Pyright strict 0 errors; Python 3.12 floor unchanged.

(Criterion text above is abbreviated; the evaluation below applies the full criterion text from the source file.)

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | S1 D3 methods | PASS | `Dispatcher._handlers` holds the four control methods plus `SESSION_HANDLERS` (4) and `MATCH_HANDLERS` (8) = 16; `test_handshake_lists_sorted_d3_methods`; `test_session_handler_table_names_four_methods`; `test_dispatcher_messages_validate` drives every method. | reviewer read of `dispatcher.py`; test-name Grep | Already checked |
| 2 | S2 notifications | PASS | `NotificationProgressReporter._emit` writes `task_id`, `fraction`, `message`; `finished_params` writes `task_id`, `outcome`, and `result` or `error`; schemas validated in the contract tests; `test_sidecar_tasks.py`. | reviewer read of `tasks.py` | Already checked |
| 3 | S3 contract tree | PASS | 21 schema files each declare `"$schema": "https://json-schema.org/draft/2020-12/schema"` (reviewer Grep count 21 of 21); 54 files under `examples/`; layout matches the criterion. | reviewer Grep; `ls` | Already checked |
| 4 | S4 contract tests | PASS | `test_dispatcher_messages_validate` and `test_each_d4_error_response_validates` validate written messages with `jsonschema` over in-memory streams. | test-name Grep; CI 1465 passed | Already checked |
| 5 | S5 examples and completeness | PASS | `test_every_example_validates`; `test_contract_completeness`. | test-name Grep | Already checked |
| 6 | S6 differential | PASS | `test_convert_run_matches_pipeline_text`; negative control `test_convert_run_negative_control_differs`; `evidence/regression-testing/convert-parity.2026-12-03T08-18.md`. | test-name Grep | Already checked |
| 7 | S7 per-task order | PASS | Write-then-start in `Dispatcher.dispatch_value`; done callback writes `task.finished` once; `test_finished_follows_progress_and_clears_busy_first`. | reviewer read; test-name Grep | Already checked |
| 8 | S8 progress fractions | PASS | `test_progress_fraction_known_total`, `test_progress_fraction_unknown_total_is_null`, `test_progress_fraction_clamped_to_one`, `test_progress_emits_only_on_percentage_change`. | test-name Grep | Already checked |
| 9 | S9 cancellation | PASS | `test_cancel_inside_inline_operation_finishes_cancelled`, `test_cancel_during_inline_operation_finishes_32006`, `test_cancel_pending_task_finishes_cancelled` (`QueuedExecutor`). | test-name Grep | Already checked |
| 10 | S10 D4 codes | PASS | `test_each_d4_error_response_validates` covers the twelve codes; `test_error_names_match_d4` checks the names. | test-name Grep | Already checked |
| 11 | S11 busy gate | PASS | `test_busy_rejects_long_running_and_session_methods`, `test_control_methods_served_while_busy`; `CONTROL_METHODS` in `dispatcher.py`. | reviewer read; test-name Grep | Already checked |
| 12 | S12 handshake versions | PASS | `test_handshake_major_mismatch_returns_32001`, `test_handshake_minor_difference_is_accepted`, `test_handshake_malformed_version_returns_32602`. | test-name Grep | Already checked |
| 13 | S13 index identity | PASS | `test_pair_by_index_selects_row_among_equal_values`, `test_out_of_range_index_returns_32602`. | test-name Grep | Already checked |
| 14 | S14 session invalidation | PASS | `test_successful_load_drops_match_sessions`, `test_load_drops_sessions_then_list_returns_32002`. | test-name Grep | Already checked |
| 15 | S15 save and overwrite | PASS | `handle_save` checks session, workbook, and output path before `tasks.begin`; `test_save_merged_qif_writes_through_services`, `test_save_normalized_excel_writes_through_services`, `test_existing_output_without_overwrite_returns_32003_before_task`. | reviewer read of `handlers_session.py` | Already checked |
| 16 | S16 `txn_id` | PASS | Reviewer diff: `txn_id: str = field(default="", compare=False)`, `txn.txn_id = group.gid` in both builders, `__hash__` unchanged; `test_map_group_to_excel_txn_sets_txn_id_single_row`, `..._split_rows`, `test_excel_transactions_differing_only_in_txn_id_are_equal_and_hash_equal`, `test_serialize_excel_row_carries_txn_id`. | `git diff 546ad3f..HEAD -- excel_transaction.py` | Already checked |
| 17 | S17 existing tests unchanged | PASS | `tests/controllers/` and `tests/gui_viewers/` not in the branch diff; `test_excel_transaction.py` diff has 0 removed lines; full suite 1465 passed. | `git diff --name-only`; removed-line count | Already checked |
| 18 | S18 no network; in-memory session | PASS | Import test with `DENIED_MODULES` (`socket`, `http`, `asyncio`, `urllib`, `ssl`, `tkinter`, `jsonschema`); `test_in_memory_session_handshake_load_shutdown`. | reviewer read of `test_sidecar_main.py` | Already checked |
| 19 | S19 stdout protocol only | PASS | `main` redirects `sys.stdout` to `sys.stderr`; `test_logs_reach_stderr_only`, `test_print_during_handling_reaches_stderr`. | reviewer read of `__main__.py` | Already checked |
| 20 | S20 entry point | PASS | `if __name__ == "__main__": raise SystemExit(main())`; `test_module_entry_point_runs_main` (`runpy.run_module`, exit code 0); `test_end_of_input_returns_zero_and_finishes_running_task`; `test_ping_and_shutdown_results`. | reviewer read | Already checked |
| 21 | S21 Tk unchanged | PASS | `git diff --name-only 546ad3f..HEAD -- quicken_helper/gui_viewers tests/gui_viewers` is empty; the executor's diff against `main` is also empty (`scope-check.2026-12-03T08-25.md`); `tests/gui_viewers/` pass in the 1465. | reviewer `git diff` | Already checked |
| 22 | S22 `jsonschema` dev-only | PASS | One line in `[tool.poetry.group.dev.dependencies]`; lock adds five packages; `poetry check --lock` exit 0; no import under `quicken_helper/` (reviewer Grep). | reviewer diff; Grep | Already checked |
| 23 | S23 per-file coverage | PASS | All ten files 100% line and 100% branch in `artifacts/python/coverage.json` (reviewer read); no `omit` in `[tool.coverage.run]`. | reviewer read of `coverage.json` | Already checked |
| 24 | S24 static checks | PASS | `final-qc-python-static.2026-12-03T08-24.md` (Black, Ruff, Pyright 0 errors); CI static job pass; reviewer Grep finds no suppression token. | `gh pr checks 52`; Grep | Already checked |
| 25 | S25 Python floor | PASS | `requires-python = ">=3.12"` unchanged (not in the `pyproject.toml` diff); Pyright 0 errors. | reviewer diff | Already checked |
| 26 | S26 test naming | PASS | Ten `test_sidecar_<name>.py` files under `tests/sidecar/` plus the helper `sidecar_harness.py`; basenames unique (scope check). | `git diff --stat` | Already checked |
| 27 | S27 determinism | PASS | Reviewer Grep of `tests/sidecar/` for temporary-file, sleep, thread, socket, and subprocess tokens: matches only in a docstring and in the denied-module list. | Grep | Already checked |
| 28 | U1 start and transport | PASS | Rows 18, 19, 20. | as above | Already checked |
| 29 | U2 handshake | PASS | Rows 1, 12. | as above | Already checked |
| 30 | U3 schemas and contract tests | PASS | Rows 3, 4, 5. | as above | Already checked |
| 31 | U4 task lifecycle | PASS | Rows 7, 8. | as above | Already checked |
| 32 | U5 cancellation | PASS | Row 9; `test_cancel_unknown_task_returns_32005`. | as above | Already checked |
| 33 | U6 convert parity | PASS | Row 6. | as above | Already checked |
| 34 | U7 overwrite refusal | PASS | Row 15; `convert.run` in the same parametrized test. | as above | Already checked |
| 35 | U8 index pairing | PASS | Row 13. | as above | Already checked |
| 36 | U9 `txn_id` | PASS | Row 16. | as above | Already checked |
| 37 | U10 D4 codes | PASS | Row 10. | as above | Already checked |
| 38 | U11 Tk unchanged | PASS | Rows 17, 21. | as above | Already checked |
| 39 | U12 coverage, Pyright, floor | PASS | Rows 23, 24, 25; CI step `Enforce Python coverage thresholds` 96.04% / 93.50%. | CI log | Already checked |

---

## Summary

**Overall Feature Readiness:** PASS

Every acceptance criterion in both sources is met at the reviewed head, and the policy audit `policy-audit.2026-12-03T08-37.md` records no blocking finding.

**Criteria summary:**
- **PASS:** 39 criteria (27 spec, 12 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.

**Assessment of the disclosed handling:**

- `jsonschema` development dependency: epic decision D2; stated with its reason in the PR body; not imported by production code. Acceptable.
- Test-file split during final QA (shared fakes moved into `sidecar_harness.py`): no test removed; the loop restarted and the final pass is clean. Acceptable.
- Executor `BASE` computed from `origin/main`: the reviewer repeated the checks against the PR base merge base with the same result. Acceptable (Info in the code review).

**Recommended follow-up verification steps:**

1. Commit these review records and confirm CI on the resulting head before merge.
2. Optionally address the Minor docstring item and the `TaskManager._start` registration Info item in a later change.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** may be checked off in the authoritative source files where not already checked.
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

Newly checked off by this review: none. All 27 spec criteria and all 12 user-story criteria are already checked in the committed head. This review did not edit criterion text.

### AC Status Summary

- Source: `.dev/active/0047-desktop-python-sidecar/spec.md`, `.dev/active/0047-desktop-python-sidecar/user-story.md`
- Total AC items: 39 (27 spec, 12 user story)
- Checked off (delivered): 39
- Remaining (unchecked): 0
- Items remaining: None.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0047-desktop-python-sidecar/spec.md` | 27 | 27 | 0 | Checkbox-backed; all committed. |
| `.dev/active/0047-desktop-python-sidecar/user-story.md` | 12 | 12 | 0 | Checkbox-backed; all committed. |
