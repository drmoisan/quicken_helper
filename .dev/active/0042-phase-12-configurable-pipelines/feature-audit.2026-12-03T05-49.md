# Feature Audit: Phase 12.3 Typed Pipeline and Default Conversion Pipeline (#42)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0042-phase-12-configurable-pipelines`
**Base Branch:** `origin/main`
**Head Branch:** `feature/phase-12-configurable-pipelines-42`
**Work Mode:** `full-feature`
**Audit Type:** First review

---

## Scope and Baseline

- **Base branch:** `origin/main` (commit `5d3556497d5d8f0f99818ed6a211a2f968269ecc`)
- **Head branch/commit:** `feature/phase-12-configurable-pipelines-42` (commit `7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9`, pull request #43)
- **Merge base:** `5d3556497d5d8f0f99818ed6a211a2f968269ecc`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-03 05:43:12 UTC at head `7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9`) and `git diff 5d35564..7094e27`
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0042-phase-12-configurable-pipelines/evidence/**`
  - Additional evidence: `gh run view 47044802103 --json headSha,conclusion,jobs` and the run log, `gh pr view 43 --json headRefOid,baseRefName,body`, `gh repo view --json defaultBranchRef` (reviewer runs); reviewer read of `artifacts/python/coverage.json` of the final run
- **Feature folder used:** `.dev/active/0042-phase-12-configurable-pipelines`
- **Requirements source:** `spec.md` (AC-1 to AC-34) and `user-story.md` (18 criteria)
- **Work mode resolution note:** `issue.md` and `spec.md` state `full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The draft in `issue.md` is superseded where spec `## Scope Revisions` differs (data-model steps, match and convert steps, declarative configuration, golden comparisons, Tk wiring).
- **Scope note:** At the committed head, AC-1 to AC-29 and AC-32 to AC-34 are checked in `spec.md` and 16 of 18 user-story items are checked; AC-30, AC-31, and the last two user-story items are checked only in the working tree. Policy conditions are recorded in `policy-audit.2026-12-03T05-49.md`.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0042-phase-12-configurable-pipelines/spec.md` — AC-1 to AC-34
- `.dev/active/0042-phase-12-configurable-pipelines/user-story.md` — Sidecar developer (7 criteria) and Conversion-flow maintainer (11 criteria)

### From spec.md

1. AC-1: `pipeline.py` defines the twelve names with the specified signatures; error hierarchy under `ValueError`; imports only the standard library and `utilities.progress`.
2. AC-2: empty step and pipeline names raise `ValueError`; steps copied at construction.
3. AC-3: each construction rule raises its error type with `step_name` and `repr` for each listed input.
4. AC-4: rule order for inputs violating several rules.
5. AC-5: `step_registry` order and duplicate rejection.
6. AC-6: exhaustive source and sink placement with `itertools.permutations`.
7. AC-7: exhaustive ordered selections; left fold; start, one advance per step, one finish.
8. AC-8: cancellation before step `k`; unwrapped; `k` advances, one finish; step-raised cancellation unwrapped.
9. AC-9: step failure wrapped in `PipelineStepError` with `step_name`, `repr`, `__cause__` identity; one finish.
10. AC-10: `advance` error not wrapped, one finish; `start` error propagates, no step, no finish.
11. AC-11: token identity per step, `None` without token; repeated runs equal.
12. AC-12: `ConversionRequest` allowed values, invalid values, defaults.
13. AC-13: loader QFX/OFX and QIF branches, encoding and token forwarding, parse error.
14. AC-14: writer dispatch for each condition including ignored `explode_splits`.
15. AC-15: filter steps equal helpers, with and without options; input unchanged.
16. AC-16: default pipeline names, roles, name constant; reversed filters produce the same records.
17. AC-17: `run_conversion_pipeline` with injected loader and writer; parse errors continue; supplied pipeline used.
18. AC-18: cancellation inside the default QIF load; unwrapped; writer not called.
19. AC-19: `TaskRunner` outcomes succeeded, cancelled, failed with `PipelineStepError` for `write`.
20. AC-20: parity of each matrix case against the real `ConvertTab.run_conversion`; node IDs recorded.
21. AC-21: `headless_tk.py` additive; three dependent modules pass unchanged.
22. AC-22: module and `Pipeline.run` docstrings state purity, I/O location, no caller, duplication, and run semantics.
23. AC-23: no sleep, thread, wall-clock read, thread-pool submit, or temporary file in tests; seams only.
24. AC-24: no import-time I/O, logging configuration, executor, thread, token, or pipeline; import test passes.
25. AC-25: diff limited to the two new modules plus permitted test, dependency, and ignore changes; no suppression or exclusion.
26. AC-26: each new production file at or above 85% line and 75% branch.
27. AC-27: repository totals at or above thresholds and Phase 0.
28. AC-28: Black, Ruff, Pyright one clean pass; full suite exit 0.
29. AC-29: each new file and `headless_tk.py` below 500 logical lines.
30. AC-30: PR body statements and excluded items.
31. AC-31: workflow `CI` success on the PR head, including `CI Required Gate`.
32. AC-32: `hypothesis` in the dev group; lock regenerated; no other constraint or locked version changed.
33. AC-33: property tests for composition, construction validation, request validation, pure steps, with properties in docstrings.
34. AC-34: `derandomize=True`, `database=None`, `deadline=None` on every `@given`; no Hypothesis storage configuration; `/.hypothesis/` ignored; no `.hypothesis` path in `git status`.

### From user-story.md

35. SD-1: typed request rejects invalid option values (AC-12).
36. SD-2: `run_conversion_pipeline` returns the final context; injected loader, writer, pipeline (AC-16, AC-17).
37. SD-3: one progress unit per step; `finish` once per `start` on each exit path (AC-7 to AC-10).
38. SD-4: cancellation before any step or during QIF load unwrapped; no write (AC-8, AC-18).
39. SD-5: step failure raises `PipelineStepError` naming the step with cause (AC-9).
40. SD-6: `TaskRunner` outcomes (AC-19).
41. SD-7: `pipeline.py` dependencies; no import-time I/O or objects (AC-1, AC-24).
42. CM-1: invalid step lists raise specific errors in rule order (AC-2 to AC-6).
43. CM-2: exhaustive ordering tests and property tests (AC-6, AC-7, AC-33).
44. CM-3: deterministic property tests; cache ignored (AC-34).
45. CM-4: `hypothesis` dev-only; lock consistent (AC-32).
46. CM-5: steps, loader, and writer tested without files (AC-13 to AC-15, AC-23).
47. CM-6: output identical to `ConvertTab.run_conversion` for each matrix case (AC-20, AC-21).
48. CM-7: code documents purity, I/O, no caller, duplication (AC-22).
49. CM-8: no production, Tk, runtime-dependency, or CI change beyond the permitted ones (AC-25, AC-32).
50. CM-9: coverage, totals, and file sizes (AC-26, AC-27, AC-29).
51. CM-10: toolchain clean and CI success (AC-28, AC-31).
52. CM-11: PR body statements (AC-30).

(Criterion text above omits each item's `Verification:` clause for brevity; the evaluation below applies the full verification clause from the source file.)

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-1 module API | PASS | `pipeline.py` defines all twelve names with the spec signatures; `test_configuration_errors_derive_from_value_error`, `test_pipeline_step_error_is_not_configuration_error`; imports at lines 40-52 are `__future__`, `collections.abc`, `dataclasses`, `typing`, and `quicken_helper.utilities.progress`; Pyright 0 errors. | reviewer file read; CI static job | Already checked |
| 2 | AC-2 empty names, copy | PASS | `test_pipeline_step_rejects_empty_name`, `test_pipeline_rejects_empty_name`, `test_pipeline_copies_steps_at_construction` (insert and clear after construction). | reviewer file read | Already checked |
| 3 | AC-3 rule table | PASS | `test_construction_rule_violation`: 11 inputs (unknown, repeated, empty, no source, no sink, both missing, second source, second sink, source not first, sink not last, both misplaced) through `Pipeline` and `build_pipeline` (21 cases), asserting exact type, `step_name`, and `repr` in the message. | reviewer file read | Already checked |
| 4 | AC-4 rule order | PASS | `test_rule_order_unknown_before_duplicate`, `test_rule_order_duplicate_before_missing_sink`, `test_rule_order_missing_before_order`. | reviewer file read | Already checked |
| 5 | AC-5 registry | PASS | `test_step_registry_preserves_input_order` (order and identity), `test_step_registry_rejects_duplicate_names` (first repeated `t1`). | reviewer file read | Already checked |
| 6 | AC-6 exhaustive placement | PASS | `test_every_source_sink_placement` over `itertools.permutations(("src", "sink", "t1", "t2"))` (24 cases); success exactly when `src` first and `sink` last; otherwise `StepOrderError` with the rule-4 offender. | reviewer file read | Already checked |
| 7 | AC-7 exhaustive ordering | PASS | `test_run_applies_every_ordered_selection` over all ordered selections of `t1`, `t2`, `t3` (16); result equals `functools.reduce` and `(*INITIAL, *names)`; events `start(n, label)`, step and `advance(1)` per step, one `finish`. | reviewer file read | Already checked |
| 8 | AC-8 cancellation | PASS | `test_run_cancelled_before_step_k` for `k` 0 to 3 (exact type, `k` advances, one finish, no later step event); `test_run_step_raising_cancellation_is_not_wrapped` (identity). | reviewer file read | Already checked |
| 9 | AC-9 step failure | PASS | `test_run_wraps_step_error`: `step_name == "t1"`, `repr("t1")` in message, `__cause__ is error`, no later step, one finish. | reviewer file read | Already checked |
| 10 | AC-10 reporter errors | PASS | `test_run_advance_error_is_not_wrapped` (identity, one finish); `test_run_start_error_runs_nothing` (events `[start]` only); also `test_run_finish_error_is_not_wrapped` and `test_run_does_not_wrap_base_exception`. | reviewer file read | Already checked |
| 11 | AC-11 token and repeat | PASS | `test_run_forwards_token_identity` (four `is` checks), `test_run_passes_none_without_token`, `test_run_twice_returns_equal_results`. | reviewer file read | Already checked |
| 12 | AC-12 request | PASS | `test_request_accepts_allowed_value` (13 values), `test_request_rejects_value_outside_set` (field and `repr`), `test_request_defaults`. | reviewer file read | Already checked |
| 13 | AC-13 loader | PASS | `test_loader_parses_qfx_and_ofx_suffixes` (`bank.qfx`, `BANK.OFX`; result equals `parse_qfx`; stats as specified); `test_loader_reads_qif_records` (records equal string-keyed `to_dict` copies, the `convert_tab._txn_to_dict` branch for these objects); `test_loader_forwards_encoding_and_token` (`latin-1`, token identity); `test_loader_parse_error_returns_empty_list_and_stats_error`. | reviewer file read; comparison with `convert_tab.py` lines 24-34, 285-332 | Already checked |
| 14 | AC-14 writer dispatch | PASS | `test_writer_dispatch` over ten cases including `explode_splits` with QIF output and with each named profile; all four writers replaced so exactly one call is recorded with the `ConvertTab` arguments. | reviewer file read | Already checked |
| 15 | AC-15 filter steps | PASS | `test_filter_date_range_step_matches_helper` and `test_filter_payees_step_matches_helper` (with options and empty), each comparing with a deep copy taken before the call; `test_filter_steps_pass_request_options_unchanged`. | reviewer file read | Already checked |
| 16 | AC-16 default pipeline | PASS | `test_default_pipeline_shape` (names, constant, `"conversion"`, roles); `test_reordered_filters_produce_same_records` (identity-equal records, non-trivial filtering). | reviewer file read | Already checked |
| 17 | AC-17 run with injections | PASS | `test_run_returns_filtered_records_and_stats`, `test_run_continues_after_parse_errors`, `test_run_uses_supplied_pipeline`; also `test_run_without_pipeline_uses_default_loader_and_writer`. | reviewer file read | Already checked |
| 18 | AC-18 load cancellation | PASS | `test_load_cancellation_propagates_from_parser`: `MemoryText.read` cancels the token, the default loader's parser raises, exact type `OperationCancelledError`, writer not called, events `start`, `finish`. | reviewer file read | Already checked |
| 19 | AC-19 `TaskRunner` | PASS | `test_task_runner_succeeds` (value is the final context), `test_task_runner_cancelled_before_run` (no read, no write), `test_task_runner_failed_writer_reports_step_error` (`PipelineStepError`, `step_name == "write"`, `__cause__` identity); `InlineExecutor` only. | reviewer file read | Already checked |
| 20 | AC-20 parity | PASS | `test_convert_tab_and_pipeline_write_equal_text` with the eleven spec IDs; runs the real `ConvertTab.run_conversion` headlessly and `run_conversion_pipeline` on the same in-memory input; asserts equal, non-empty text; node IDs and passes in `evidence/qa-gates/parity-node-ids.2026-12-03T05-34.md`; four negative controls in `evidence/regression-testing/parity-discrimination.2026-12-03T05-34.md`. No reference-composition fallback. | reviewer file read; CI 1177 passed | Already checked |
| 21 | AC-21 helper additive | PASS | Reviewer diff of `headless_tk.py`: members added, no member removed; 58 passed before and after for the three modules (`evidence/qa-gates/headless-helper-control.2026-12-03T05-31.md`); the three modules are not in the branch diff. | `git diff 5d35564..7094e27 -- tests/gui_viewers/headless_tk.py` | Already checked |
| 22 | AC-22 documentation | PASS | Both module docstrings state purity of non-boundary steps, I/O only in the injected loader and writer, no production caller, and the duplicated `ConvertTab` sequence; `Pipeline.run` states progress, cancellation, and wrapping. Every class and function has a docstring; loops and comprehensions have intent comments. Three docstrings are shorter than the commenting rule's full form (code review, Minor). | reviewer file read | Already checked |
| 23 | AC-23 determinism | PASS | Reviewer added-line scan of `tests/` for `sleep`, `threading`, wall-clock reads, `tmp_path`, `tmpdir`, `tempfile`: no match; every `submit` targets `InlineExecutor`; every read and write goes through a monkeypatched seam. | Grep | Already checked |
| 24 | AC-24 import side effects | PASS | Module-level statements of both modules contain no I/O, logging configuration, executor, thread, token, or pipeline construction; `tests/test_import_side_effects.py` passes in the final run and CI. | reviewer file read | Already checked |
| 25 | AC-25 diff scope | PASS | `git diff --name-status 5d35564..7094e27`: production changes are the two added modules; nothing under `quicken_helper/gui_viewers/` or `.github/`; `tests/gui_viewers/test_merge_tab.py` not changed; `pyproject.toml`, `poetry.lock`, and `.gitignore` limited as specified; no suppression or exclusion token added. | `git diff --name-status`; Grep | Already checked |
| 26 | AC-26 per-file coverage | PASS | `pipeline.py` 95/95 lines, 26/26 branches; `conversion_pipeline.py` 94/94 lines, 16/16 branches (`coverage-per-file.2026-12-03T05-38.md`; reviewer read of `coverage.json`). No contingency module. | reviewer read of `artifacts/python/coverage.json` | Already checked |
| 27 | AC-27 totals | PASS | 95.36% line (4422/4637), 92.85% branch (1285/1384), above Phase 0 (94.51%, 91.58%) and the thresholds; same figures in the CI step `Enforce Python coverage thresholds`. | reviewer read of `coverage.json`; CI log | Already checked |
| 28 | AC-28 toolchain | PASS | `final-qc-python-static.2026-12-03T05-36.md` (Black 174 unchanged, Ruff passed, Pyright 0 errors) and `final-qc-pytest.2026-12-03T05-37.md` (exit 0, 1177 passed); CI static and test jobs success. | `gh run view 47044802103 --json jobs` | Already checked |
| 29 | AC-29 file sizes | PASS | Reviewer logical line counts: `pipeline.py` 496, `conversion_pipeline.py` 395, new test files 202 to 499, `headless_tk.py` 327; all below 500. | reviewer line count | Already checked. Three files within four lines of the bound (code review, Info). |
| 30 | AC-30 PR body | PASS | Live PR body (matches `evidence/other/pr-body.2026-12-03T05-46.md`) states that the Tk interface is unchanged and does not call the pipeline, that the pipeline has no production caller until the sidecar exists, that the sequence is duplicated in `ConvertTab.run_conversion` until the Tk interface is retired, that `hypothesis` is a development dependency with no runtime dependency change, and that a configuration format and a merge-flow pipeline are not delivered. | `gh pr view 43 --json body` | Checked in the working tree only; commit required |
| 31 | AC-31 CI green | PASS | Run 47044802103, `headSha` `7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9`, conclusion `success`; five jobs `success` including `CI Required Gate`; evidence `evidence/qa-gates/ci-run.2026-12-03T05-46.md` (untracked). | `gh run view 47044802103 --json headSha,conclusion,jobs`; `gh pr view 43 --json headRefOid` | Checked in the working tree only; commit required |
| 32 | AC-32 dependency | PASS | `pyproject.toml` adds `hypothesis = "^6.170.27"` to the dev group only; `poetry.lock` adds `hypothesis` 6.170.27 and `sortedcontainers` 2.4.0 (both `groups = ["dev"]`) and changes only `content-hash`; no existing locked version changes; `poetry check --lock` exit 0; owner authorization recorded in `evidence/other/owner-authorization-hypothesis.2026-12-03T04-29.md`. | reviewer diff of both files | Already checked |
| 33 | AC-33 property tests | PASS | Nine `@given` tests covering composition, construction validation (oracle and `build_pipeline` unknown names), registry unique and repeated names, request validation, filter equality, identity, unchanged input, empty options, and filter order independence; each docstring states its property; node IDs recorded in `final-qc-pytest.2026-12-03T05-37.md`. | reviewer file read | Already checked |
| 34 | AC-34 Hypothesis settings and cache | PASS | Every `@given` test has `@settings(derandomize=True, database=None, deadline=None)`; no storage, profile, or environment configuration (Grep); `.gitignore` line 22 `/.hypothesis/`; reviewer `git check-ignore -v .hypothesis/constants` names that line and `git status --porcelain` lists no `.hypothesis` path. | Grep; `git check-ignore`; `git status --porcelain` | Already checked |
| 35 | SD-1 request validation | PASS | Row 12. | as above | Already checked |
| 36 | SD-2 run entry point | PASS | Rows 16, 17. | as above | Already checked |
| 37 | SD-3 progress pairing | PASS | Rows 7 to 10. | as above | Already checked |
| 38 | SD-4 cancellation | PASS | Rows 8, 18. | as above | Already checked |
| 39 | SD-5 step failure | PASS | Row 9. | as above | Already checked |
| 40 | SD-6 `TaskRunner` | PASS | Row 19. | as above | Already checked |
| 41 | SD-7 dependencies and import | PASS | Rows 1, 24. | as above | Already checked |
| 42 | CM-1 construction errors | PASS | Rows 2 to 6. | as above | Already checked |
| 43 | CM-2 exhaustive and property tests | PASS | Rows 6, 7, 33. | as above | Already checked |
| 44 | CM-3 deterministic property tests | PASS | Row 34. | as above | Already checked |
| 45 | CM-4 dev dependency | PASS | Row 32. | as above | Already checked |
| 46 | CM-5 isolated step tests | PASS | Rows 13 to 15, 23. | as above | Already checked |
| 47 | CM-6 parity | PASS | Rows 20, 21. | as above | Already checked |
| 48 | CM-7 code documentation | PASS | Row 22. | as above | Already checked |
| 49 | CM-8 change limits | PASS | Rows 25, 32. | as above | Already checked |
| 50 | CM-9 coverage and size | PASS | Rows 26, 27, 29. | as above | Already checked |
| 51 | CM-10 toolchain and CI | PASS | Rows 28, 31. | as above | Checked in the working tree only; commit required |
| 52 | CM-11 PR body | PASS | Row 30. | as above | Checked in the working tree only; commit required |

---

## Summary

**Overall Feature Readiness:** PASS

Every acceptance criterion in both sources is met at the reviewed head, and the policy audit `policy-audit.2026-12-03T05-49.md` records no blocking finding.

**Criteria summary:**
- **PASS:** 52 criteria (34 spec, 18 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.

**Assessment of the disclosed handling:**

- Scope revisions: each revision in spec `## Scope Revisions` is reflected at the head (dictionary-record context, four conversion steps only, no configuration format, construction-time errors, differential test against the real Tk flow, no Tk wiring, property tests with `hypothesis`). Acceptable.
- No production caller and duplicated sequence: by design (spec `## Overview`, `## Constraints & Risks`); stated in both module docstrings and the PR body; the parity test with four negative controls detects divergence. Acceptable.
- `gui_viewers.helpers` import: decision D2; no toolkit is loaded; relocation is follow-up 5. Acceptable.
- `hypothesis` dependency: owner-authorized, development group only; the lock diff adds only `hypothesis` and `sortedcontainers`. Acceptable.
- `headless_tk.py`: additive members; dependent modules pass unchanged. Acceptable.
- Sixth test file: recorded under the plan's test-file size contingency. Acceptable.

**Recommended follow-up verification steps:**

1. Commit `evidence/qa-gates/ci-run.2026-12-03T05-46.md`, `evidence/other/pr-body.2026-12-03T05-46.md`, the working-tree check-offs in `spec.md` and `user-story.md`, and these review records, and confirm CI on the resulting head before merge.
2. Optionally add `deadline=None` to the PR body sentence on property-test settings.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** may be checked off in the authoritative source files where not already checked.
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

Newly checked off by this review: none. AC-1 to AC-29, AC-32 to AC-34, and 16 of the 18 user-story items are checked in the committed head. AC-30, AC-31, and the remaining two user-story items are already checked in the working tree (AC-31 is the CI-dependent check-off made by the orchestrator run after the CI green gate); this review verified CI and the PR body independently and confirms them. The check-offs must be committed. This review did not edit criterion text.

### AC Status Summary

- Source: `.dev/active/0042-phase-12-configurable-pipelines/spec.md`, `.dev/active/0042-phase-12-configurable-pipelines/user-story.md`
- Total AC items: 52 (34 spec, 18 user story)
- Checked off (delivered): 52 (four in the working tree only)
- Remaining (unchecked): 0
- Items remaining: None.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0042-phase-12-configurable-pipelines/spec.md` | 34 | 34 | 0 | Checkbox-backed. AC-30 and AC-31 check-offs uncommitted. |
| `.dev/active/0042-phase-12-configurable-pipelines/user-story.md` | 18 | 18 | 0 | Checkbox-backed. Two check-offs uncommitted. |
