# data-model-defects - Plan

- **Issue:** #34
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-02T18-08
- **Status:** Draft
- **Version:** 1.0
- **Work Mode:** full-bug
- **Inputs:** `spec.md` (sole acceptance-criteria source), `issue.md`, `research/2026-12-02T23-15-data-model-defects-research.md`, `evidence/baseline/test-cadence-tier.2026-12-02T23-23.md` (all in `FEATURE`)

## Required References

- Policy reading order: `.claude/skills/policy-compliance-order/SKILL.md`; rules `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/self-explanatory-code-commenting.md`, `.claude/rules/tonality.md`.
- Tool routes, the test-execution launcher (exit 75 is a queue timeout that is re-run, never a failure), Poetry forms in a worktree, and command-text restrictions (no `cd` chained before a read command; multi-step work in `sh SCRATCH/<file>.sh`): `.claude/skills/execution-environment/SKILL.md`; this plan does not restate them. Evidence conventions: `.claude/skills/evidence-and-timestamp-conventions/SKILL.md`. Test cadence: `## Test Cadence (Mandatory)` of `.claude/skills/atomic-plan-contract/SKILL.md`.

## Execution Terms

- `FEATURE` is `.dev/active/0034-data-model-defects-found-by-coverage-research`. `SCRATCH` resolves to `<session scratchpad>/issue-34/`; helper files are named `issue-34-<purpose>.<ext>`. Artifacts record the token `SCRATCH`, never a host path.
- Runtime tiers: pytest=CURRENT (`FEATURE/evidence/baseline/test-cadence-tier.2026-12-02T23-23.md`, reason `TIER_CONFIG_MISSING`). The full suite runs only in [P0-T5] and in the final QA loop ([P5-T2]). Task checks run the task's selection; phase gates run the union of the phase's selections. No T4 confirmation pass or T6 CI coverage gate applies.
- Evidence: every artifact is `FEATURE/evidence/<kind>/<name>.<timestamp>.md` with the UTC write time and carries `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`. A consumer selects the lexicographically greatest `<name>.*.md`. Task checks write `FEATURE/evidence/other/task-check.P<N>-T<M>.<timestamp>.md`. Fail-before runs write `FEATURE/evidence/regression-testing/fail-before.<item>.<timestamp>.md` with `ExpectedExitCode: 1`, the failing test node IDs, and the exception type of each failure; a dossier is `FEATURE/evidence/regression-testing/fail-before-exception.<item>.<timestamp>.md`.
- `EVIDENCE_LOCATION_OVERRIDE_REJECTED: FEATURE/evidence/coverage/ replaced with FEATURE/evidence/qa-gates/` (spec AC-23 names a non-canonical kind; per-file coverage evidence is written under `qa-gates`).
- `BASE` is the output of `git merge-base origin/main HEAD`. The executor does not commit, push, or open pull requests; the deletion in [P4-T3] is staged by `git rm`. Scope checks pair a `BASE`-anchored `git diff --name-status` with `git status --porcelain`.
- Route: the orchestrator runs this plan on the `large` route (8 edited Python production files exceed the direct-mode batch budget; research `## Research Question 5`).
- Production edits are limited to the eight files of spec `#### Files/modules to change` plus the deletion of `quicken_helper/gui_viewers/utils.py`. Never edited: `tests/gui_viewers/test_merge_tab.py`, `quicken_helper/gui_viewers/scaling.py`, `quicken_helper/gui_viewers/app.py`, `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `quicken_helper/legacy/qif_writer.py`, `quicken_helper/controllers/io_service.py`, `quicken_helper/gui_viewers/csv_profiles.py`, `quicken_helper/data_model/q_wrapper/q_file.py`, `config/file-size-baseline.json`, `pyproject.toml`, `poetry.lock`.
- Code and test rules: Arrange-Act-Assert; a docstring per test, class, function, and helper; intent comments above loops and comprehensions and decision comments above non-trivial branches (`.claude/rules/self-explanatory-code-commenting.md`); every module-global replacement through `monkeypatch` at the import location used by the unit; no `tmp_path`, `tempfile`, `mkdir`, real file I/O, subprocess, network, display, or OS API in tests; writer output through `io.StringIO`. Ruff TC006 (quoted `cast` types) and B010 (no `setattr(obj, "<literal>", value)`) and Pyright strict apply to tests. No `# type: ignore`, `# noqa`, `# pyright:`, `# pragma: no cover`, coverage `omit`/`exclude` entry, or new dependency is added. New test basenames are checked unique with a Glob of `tests/**/<basename>` before creation (`tests/` has no `__init__.py`); every touched file stays at or below 500 logical lines where it starts below 500.
- `[expect-fail]` tasks add tests that fail until the next task. Their task check passes when the only failures are the task's named tests, each failing with the exception named in the task, and every other selected test passes.

### Coverage Helper

`SCRATCH/issue-34-coverage.py` (created in [P0-T4]) reads `artifacts/python/coverage.json`, normalizes `\` to `/` in file keys, and offers:

- `--save <label>`: copies the report to `SCRATCH/issue-34-cov-<label>.json`.
- `--table`: one row per file under `quicken_helper/` as `<path> | <covered_lines>/<num_statements> | <covered_branches>/<num_branches>`, plus a `TOTAL` row.
- `--totals`: covered/total lines and branches with percentages to two decimals from those counts, and `PASS` or `FAIL` against 85% line and 75% branch; exits 1 on `FAIL`.
- `--files`: for each of the eight modified production files, line and branch percentages and `PASS` or `FAIL` against 85% and 75%; exits 1 on any `FAIL` or missing file.
- `--compare <label> <diff file>`: per file against the saved report, with `<diff file>` the `git diff -U0 BASE` text of the eight modified files. Rules:
  - Unmodified file: prints `FAIL` only when its covered line count or covered branch count is below the saved value; an increase or an equal count passes.
  - Modified file: the diff hunks give the old-to-new line map of unchanged lines. Prints `FAIL <path>:<line>` for each line covered in the saved report whose line still exists (maps to a new line) and is now missing, and `FAIL <path>:<from>-><to>` for each branch executed in the saved report whose two endpoints both still exist and that is now missing. Lines and branches inside deleted hunks are counted as `REMOVED` and never fail. Lines come from `executed_lines` and `missing_lines`, branches from `executed_branches` and `missing_branches`; a negative branch endpoint (an exit arc) is mapped through its absolute line number and keeps its sign.
  - Named expected outcomes (printed, never `FAIL`): a modified file whose line or branch percentage is below the saved value with no `FAIL` line prints `EXPECTED <item> <path>` with the item from the map `match_excel.py` F4, `category_popout.py` D2, `core_util.py` F7, `q_transaction.py` F1/F2/N1/N2, `q_account.py` F2, `qif_file_parser_emitter.py` F3, `excel_transaction.py` F5, `helpers.py` F8; `quicken_helper/gui_viewers/scaling.py` with a lower covered count prints `EXPECTED F11` (spec `## Risks & Mitigations`); `quicken_helper/gui_viewers/utils.py` absent prints `DELETED`.
  - Exits 1 on any `FAIL`.
- `--changed-lines <diff file>`: reads `git diff -U0 BASE` text for the modified files and prints `FAIL <path>:<line>` for every added line that the report lists as missing; exits 1 on any.

### Test Selections

- Rule: a task's selection is every file under `tests/` that matches a Grep for the dotted module name or the module basename of each production file the task changes, plus each test file the task creates or edits. Integration and golden lanes are never selected.
- S-QT (q_transaction, q_account): Grep tokens `q_transaction`, `q_account`, `QTransaction`, `QAccount`, plus `tests/data_model/q_wrapper/test_qif_transaction_regressions.py` and `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py`.
- S-PARSE: Grep tokens `qif_file_parser_emitter`, `QifFileParserEmitter`.
- S-MEX: Grep token `match_excel`. S-XT: Grep token `excel_transaction`. S-CORE: Grep tokens `core_util`, `from_dict`, `convert_value`.
- S-HELP: Grep token `gui_viewers.helpers` and `tests/gui_viewers/test_helpers.py`. S-APP: `tests/gui_viewers/test_app.py`. S-UTILS: Grep token `gui_viewers.utils` plus `tests/test_import_side_effects.py`. S-POP: Grep token `category_popout`.
- Task-check form: Black check, Ruff `--no-fix`, and Pyright on the task's files, then the launcher pytest run of the selection with `--cov=<dotted module of the task> --cov-branch --cov-report=term-missing`; the module figure is informational, not gate evidence.

## Stop Conditions

- `BLOCKED` is reported only before [P0-T1] (preflight defect, or a launcher or Poetry environment that cannot start).
- From [P0-T1] on, a test that fails outside its `[expect-fail]` window and cannot be fixed within the task's file set, a launcher refusal (`TEST_EXECUTION_POLICY_BLOCKED:`), a file-size denial, a Pyright error that needs a suppression, or a refuted finding (a regression test that passes before its fix, other than F5) stops execution: no further box is checked, and `FEATURE/evidence/other/execution-stop.<timestamp>.md` records the failure with the four fields for the orchestrator.
- AC-9 round-trip exception: when the F3 round trip fails for a reason outside F3 (for example the emitted date form), the executor records `FEATURE/evidence/other/deviation.F3-round-trip.<timestamp>.md`, leaves AC-9 unchecked, and continues.

## Implementation Plan (Atomic Tasks)

### Phase 0 — Baseline

- [ ] [P0-T1] Capture the Black check over `.` in `FEATURE/evidence/baseline/black-baseline.<timestamp>.md`.
  - Acceptance: records the exit code and the count of files that would be reformatted; a clean tree prints `would be left unchanged`. Drift is recorded and not fixed.
- [ ] [P0-T2] Capture Ruff `--no-fix` in `FEATURE/evidence/baseline/ruff-baseline.<timestamp>.md`.
  - Acceptance: records the exit code and finding count; a clean tree prints `All checks passed!`.
- [ ] [P0-T3] Capture Pyright in `FEATURE/evidence/baseline/pyright-baseline.<timestamp>.md`.
  - Acceptance: records the exit code and error count; a clean tree prints `0 errors`.
- [ ] [P0-T4] Create `SCRATCH/issue-34-coverage.py` per `### Coverage Helper` and record its mode list in `FEATURE/evidence/other/coverage-script.<timestamp>.md`.
  - Acceptance: the artifact lists the six modes; the script compiles (a `--help` run exits 0).
- [ ] [P0-T5] Run the `Phase 0 baseline`: the launcher pytest suite with `--cov=quicken_helper --cov-branch --cov-report=term-missing`, then `issue-34-coverage.py --save phase0`, `--totals`, `--files`, and `--table`; record `FEATURE/evidence/baseline/pytest-coverage-baseline.<timestamp>.md`.
  - Acceptance: `Output Summary:` records the passed and failed counts, both repository totals, and the per-file figures of the nine in-scope files (research expectation: `core_util.py` 132/151 lines, `utils.py` 14/112); the body holds the full `--table` output.

### Phase 1 — Data-Model Emission and Serialization (F1, N1, N2, F2, N3)

- [ ] [P1-T1] [expect-fail] F1 regression tests. Create `tests/data_model/q_wrapper/test_qif_transaction_regressions.py` with `test_emit_qif_without_splits_writes_category_line` (`QTransaction(date=date(2025, 1, 2), amount=Decimal("-1"), category="Food")`: the emitted lines contain `LFood`, no `L--Split--`, and no line starting with `S`, `E`, or `$`; `emit_category()` returns `LFood`, and `LFood/Trip` with `tag="Trip"`) and `test_default_instances_do_not_share_splits` (identity and `== []` only; no mutation). Add `test_apply_excel_splits_keeps_category_for_excel_without_splits` to `tests/controllers/test_match_excel_workflows.py` (bank `QTransaction(category="Food", splits=[])` matched to a `build_transaction_no_splits(...)` result; after `apply_excel_splits(session, clear_top_category=True)` the bank category is `Food` and `splits_exist()` is False). Run the three tests and record `FEATURE/evidence/regression-testing/fail-before.F1.<timestamp>.md`.
  - Acceptance: all three tests fail with `AssertionError` on the current tree, and the artifact names each node ID (AC-1, AC-2, AC-3 fail-before).
- [ ] [P1-T2] F1 fix in `quicken_helper/data_model/q_wrapper/q_transaction.py`: remove `_MISSING_SPLITS`; the `splits` field uses a typed module-level factory returning a new empty `list[ISplit]` (the `_empty_tags` pattern of `q_file.py`); `splits_exist` returns `bool(self.splits)`; `emit_category` and `emit_qif` test `self.splits_exist()`. `to_dict` is updated only to drop the `_MISSING_SPLITS` reference (its shape changes in [P1-T8]); the `QSplit` import, used only by `_MISSING_SPLITS`, is removed. Update the `make_txn` docstring, the module docstring F1 sentence, and the `test_splits_exist_distinguishes_explicit_splits` docstring of `tests/data_model/q_wrapper/test_qif_transaction_ordering.py` to describe the per-instance default (assertions unchanged). Existing-test dispositions: `test_splits_exist_distinguishes_explicit_splits` unchanged (still `(False, False, True)`); `test_apply_excel_splits_assigns_splits_and_clears_category` unchanged (explicit splits); `tests/data_model/q_wrapper/test_qif_transaction.py` `L--Split--` assertions unchanged (explicit splits).
  - Acceptance: the task check over S-QT and S-MEX exits 0 with the three [P1-T1] tests passing; a Grep for `_MISSING_SPLITS` under `quicken_helper/` and `tests/` returns no match (AC-1, AC-2, AC-3).
- [ ] [P1-T3] [expect-fail] N1 regression test. Add `test_emit_qif_writes_cleared_status_value` to `tests/data_model/q_wrapper/test_qif_transaction_regressions.py`, parametrized: `CLEARED` emits a `C*` line, `RECONCILED` a `CR` line, `NOT_CLEARED` and `UNKNOWN` no line starting with `C`; no emitted line contains `EnumClearedStatus`. Record `FEATURE/evidence/regression-testing/fail-before.N1.<timestamp>.md`.
  - Acceptance: the `CLEARED` and `RECONCILED` cases fail with `AssertionError`; the other two pass (AC-13 fail-before).
- [ ] [P1-T4] N1 fix in `quicken_helper/data_model/q_wrapper/q_transaction.py`: `QTransaction.emit_qif` writes `self.cleared.value` on the `C` line. In `tests/data_model/q_wrapper/test_qif_transaction.py`, replace the cleared-status avoidance comment in the full-emission test with an assertion that the emitted lines contain `C*` (its `_mk_txn` default is `CLEARED`).
  - Acceptance: the task check over S-QT exits 0; the [P1-T3] cases and the updated test pass (AC-13).
- [ ] [P1-T5] [expect-fail] N2 regression test. Add `test_is_valid_accepts_blank_category_with_splits` to `tests/data_model/q_wrapper/test_qif_transaction_regressions.py`: a dated, non-zero transaction with `category=""` and one `QSplit` is valid; parametrized negatives stay invalid (blank category without splits, missing date, zero amount). Record `FEATURE/evidence/regression-testing/fail-before.N2.<timestamp>.md`.
  - Acceptance: the positive case fails with `AssertionError`; the negatives pass (AC-14 fail-before).
- [ ] [P1-T6] N2 fix in `quicken_helper/data_model/q_wrapper/q_transaction.py`: `QTransaction.is_valid` returns `date != _MISSING_DATE and amount != 0 and (category != "" or splits_exist())`, with a decision comment naming the merge-flow reason. Existing-test dispositions: `test_is_valid_reports_required_fields` and `test_to_dict_rejects_invalid_transaction` unchanged (blank category with explicit empty splits stays invalid).
  - Acceptance: the task check over S-QT exits 0 with the [P1-T5] test and both named existing tests passing (AC-14).
- [ ] [P1-T7] [expect-fail] F2 regression tests. Create `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py` with: `test_to_dict_returns_flat_record_for_named_account` (the AC-4 transaction; the result equals the AC-4 dictionary exactly, with no `action_chk`, `splits`, or `security` key and no dict value); `test_to_dict_serializes_splits_as_mappings` (AC-5 splits case); `test_to_dict_cleared_forms` (parametrized: `RECONCILED` gives `R`, `NOT_CLEARED` and `UNKNOWN` omit the key); `test_to_dict_security_keys_only_when_security_exists` (a `QSecurity(name="ACME", price=Decimal("10"), quantity=Decimal("3"))` gives `security`, `price`, `quantity` text and no `commission` or `transfer_amount`; the default security gives none of the five keys); `test_to_dict_split_transaction_with_blank_category` (AC-14 `to_dict` does not raise); `test_legacy_write_prints_flat_record` (the record of a cleared bank transaction with account `Checking` and one split `QSplit("Food", Decimal("-5"))` passed to `qif_writer.legacy_write(None, None, io.StringIO(), record)`; the written lines include `!Account`, `NChecking`, `TBank`, `^`, `!Type:Bank`, `C*`, `SFood`, `$-5`, and no line contains `{`, `[`, or `EnumClearedStatus`). In `tests/data_model/q_wrapper/test_qif_value_object_ordering.py`, replace `test_qaccount_to_dict_raises_not_implemented` with `test_qaccount_to_dict_serializes_fields` (name, type, description always; `limit`, `balance_amount`, `balance_date` ISO text only when non-default) and update the module docstring sentence on the raise. Record `FEATURE/evidence/regression-testing/fail-before.F2.<timestamp>.md`.
  - Acceptance: the `UNKNOWN` case of `test_to_dict_cleared_forms` passes before the fix (`UNKNOWN` equals `_MISSING_CLEARED`, so the key is already omitted), and `test_to_dict_split_transaction_with_blank_category` passes after [P1-T6]; every other new test and case fails with `NotImplementedError` or `AssertionError`, each recorded by node ID with its exception type (AC-4, AC-5, AC-6, AC-7 fail-before).
- [ ] [P1-T8] F2 and N3 fix. In `quicken_helper/data_model/q_wrapper/q_transaction.py`, rewrite `to_dict` to the spec `#### Inputs/outputs and formats` table (`account` name, `type` header code without the `!Type:` prefix, `cleared` value only for `CLEARED` and `RECONCILED`, `checknum` in place of `action_chk`, security name and non-zero security values only when `security_exists()`, `splits` as a list of `split.to_dict()` only when `splits_exist()`); remove the `_addif` overloads and imports that become unused. In `quicken_helper/data_model/q_wrapper/q_account.py`, implement `QAccount.to_dict` per spec. Update `test_to_dict_with_default_account_serializes_fields` (`type` becomes `Bank`, `checknum` replaces `action_chk`, `cleared` becomes `*`, `security` becomes `ACME` with `price` `2`) and the module docstring F2 sentence of `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`; update the F2 docstring sentences of `tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py` and `tests/controllers/test_io_service_errors.py` (assertions unchanged). Unchanged: `test_enum_cleared_status.py` `test_to_dict_returns_type_and_value` and `test_to_dict_serializes_value_objects` (enum and header methods unchanged).
  - Acceptance: the task check over S-QT exits 0 with every [P1-T7] test passing; a Grep for `NotImplementedError` in `q_account.py` returns no match (AC-4 to AC-7, AC-15).
- [ ] [P1-T9] [phase-gate] Run the Phase 1 gate: Black check, Ruff `--no-fix`, Pyright repository-wide (no architecture or contract stage is defined), and the unit stage over the union of S-QT and S-MEX; record `FEATURE/evidence/qa-gates/phase-gate.P1.<timestamp>.md` with the union and its rule.
  - Acceptance: every stage exits 0 in one pass; Black prints `would be left unchanged`; Ruff prints `All checks passed!`; Pyright prints `0 errors`; no test fails.

### Phase 2 — Parser (F3)

- [ ] [P2-T1] [expect-fail] F3 regression tests in `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py`: replace the characterization assertion and its comment in `test_parse_investment_transaction_accepts_security_fields` with `txn.security == QSecurity(name="ACME", price=Decimal("10"), quantity=Decimal("3"), commission=Decimal("1"))` and `txn.security_exists() is True`; add `test_investment_security_survives_emit_and_reparse` (parse the `YACME`, `I10`, `Q3`, `O1` transaction, `emit_qif(with_account=True, with_type=True)`, parse again; the re-parsed `security` equals `QSecurity(name="ACME", price=Decimal("10"), quantity=Decimal("3"), commission=Decimal("1"))`, equals the first parse's `security`, and `security_exists()` is True after the re-parse) and `test_parse_malformed_security_value_raises` (`Iabc` reaches the "Error constructing ISecurity" branch; the test asserts `ValueError` matching `Error constructing ISecurity`, the type that branch raises). Record `FEATURE/evidence/regression-testing/fail-before.F3.<timestamp>.md`.
  - Acceptance: the replaced test and the round-trip test fail with `AssertionError`, and the malformed-value test fails because nothing is raised (AC-8, AC-9 fail-before).
- [ ] [P2-T2] F3 fix in `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`: `_FIELD_MAP["SecurityTransaction"]` maps `Y` to `name`; `_parse_transaction_entry` stores `from_dict(QSecurity, security_data)` under `rec["security"]` and keeps the message text "Error constructing ISecurity"; imports that become unused are removed. Update the F3 sentence of the module docstring of `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py`.
  - Acceptance: the task check over S-PARSE exits 0 with the three [P2-T1] tests passing (or the round trip handled per `## Stop Conditions`); a Grep for `_security"` in the parser returns no match (AC-8, AC-9).
- [ ] [P2-T3] [phase-gate] Run the Phase 2 gate in the [P1-T9] form with the unit stage over S-PARSE; record `FEATURE/evidence/qa-gates/phase-gate.P2.<timestamp>.md`.
  - Acceptance: every stage exits 0 in one pass; no test fails.

### Phase 3 — Controller and Utility Items (F4, F5, F6, F7)

- [ ] [P3-T1] [expect-fail] F4 regression test: add `test_emit_qif_transactions_is_removed` (`not hasattr(match_excel, "emit_qif_transactions")`) to `tests/controllers/test_match_excel_workflows.py`; record `FEATURE/evidence/regression-testing/fail-before.F4.<timestamp>.md`.
  - Acceptance: the test fails with `AssertionError` (AC-10 fail-before).
- [ ] [P3-T2] F4 fix: remove `emit_qif_transactions` and the imports it alone used from `quicken_helper/controllers/match_excel.py`; delete `test_emit_qif_transactions_dispatch`, `test_emit_qif_transactions_rejects_object_without_emitter`, the stubs `OutEmitter`, `TextEmitter`, `SilentObject`, the F4 docstring sentence, and the imports used only by them (`io`, and `Sequence` in the `TYPE_CHECKING` block) from `tests/controllers/test_match_excel_workflows.py`.
  - Acceptance: the task check over S-MEX exits 0; Grep for `emit_qif_transactions` under `quicken_helper/` returns no match and under `tests/` matches only `test_emit_qif_transactions_is_removed`; Ruff prints `All checks passed!` (AC-10).
- [ ] [P3-T3] [expect-fail] F5 regression test: add `test_extract_string_field_from_rows_keeps_first_seen_order` (payees `Zeta`, `Alpha`, `Mid`, `Alpha` give `Zeta | Alpha | Mid`) to `tests/data_model/excel/test_excel_transaction.py`. Run it; when it fails, record `FEATURE/evidence/regression-testing/fail-before.F5.<timestamp>.md`; when it passes by hash-seed order, record `FEATURE/evidence/regression-testing/fail-before-exception.F5.<timestamp>.md` with `WhyFailingRunImpossible:` and the passing run.
  - Acceptance: one of the two artifacts exists with the four fields (AC-11 fail-before).
- [ ] [P3-T4] F5 fix: `extract_string_field_from_rows` in `quicken_helper/data_model/excel/excel_transaction.py` collects distinct stripped non-empty values in first-seen order; update the F5 docstring sentence of `tests/data_model/excel/test_excel_transaction.py`. Existing tests with one distinct value unchanged.
  - Acceptance: the task check over S-XT exits 0 with the [P3-T3] test passing (AC-11).
- [ ] [P3-T5] [expect-fail] F6 regression tests in `tests/utilities/test_core_util_convert_value.py`: `test_from_dict_rejects_non_mapping_source` (`from_dict(QSplit, ["Food"])` raises `TypeError` matching `string-keyed mapping` and naming `list`) and `test_from_dict_names_first_non_string_key` (a mapping whose first key is a string and a later key is an int names that int key). Record `FEATURE/evidence/regression-testing/fail-before.F6.<timestamp>.md`.
  - Acceptance: the first test fails with `AttributeError`, the second with `AssertionError` (AC-12 fail-before).
- [ ] [P3-T6] F6 fix and F7 deletion in `quicken_helper/utilities/core_util.py`: `from_dict` branches on `isinstance(src, Mapping)`, keeps the prefix `from_dict expects string-keyed mapping for <class>`, and names `type(src).__name__` or the first non-string key; delete the unreachable `dict[K, V]` step of `convert_value`, the function `_coerce_mapping_like`, and the imports used only by them. Update the F6 docstring sentence of `tests/utilities/test_core_util_convert_value.py`; `test_from_dict_rejects_non_string_keys` unchanged (its match text is preserved). The task check records the per-file JSON figures of `quicken_helper.utilities.core_util`.
  - Acceptance: the task check over S-CORE exits 0 with both [P3-T5] tests passing; `core_util.py` is at or above 85% line and 75% branch in that run; Grep for `_coerce_mapping_like` under `quicken_helper/` and `tests/` returns no match (AC-12, AC-16).
- [ ] [P3-T7] [phase-gate] Run the Phase 3 gate in the [P1-T9] form with the unit stage over S-MEX, S-XT, and S-CORE; record `FEATURE/evidence/qa-gates/phase-gate.P3.<timestamp>.md`.
  - Acceptance: every stage exits 0 in one pass; no test fails.

### Phase 4 — GUI-Adjacent Cleanup and Test Isolation (F8, F11, D1, D2)

- [ ] [P4-T1] F8: in `quicken_helper/gui_viewers/helpers.py`, `apply_multi_payee_filters.run_filter` calls `mod.filter_by_payee` once per query, stores the result, and keeps the membership comprehension over the stored result so the returned elements and order are unchanged. Add `test_apply_multi_payee_filters_calls_filter_once_per_query` to `tests/gui_viewers/test_helpers.py` (`helpers.mod` replaced through `monkeypatch` with a call-counting stub) and update the F8 docstring sentence.
  - Acceptance: the task check over S-HELP exits 0; the new test asserts one call per query; `test_apply_multi_payee_filters_any_and_all` passes unchanged (AC-17).
- [ ] [P4-T2] F11: in `tests/gui_viewers/test_app.py`, `test_app_init_builds_tabs` replaces `detect_system_font_scale` on the `app_mod` module through `monkeypatch` with a stub returning `1.0`; no production file changes.
  - Acceptance: the task check over S-APP exits 0; `git diff --name-only BASE -- quicken_helper/gui_viewers/app.py quicken_helper/gui_viewers/scaling.py` lists nothing and `git status --porcelain` names neither file (AC-18).
- [ ] [P4-T3] D1: delete `quicken_helper/gui_viewers/utils.py` with `git rm`.
  - Acceptance: the task check over S-UTILS exits 0 with `tests/test_import_side_effects.py` unchanged and passing; Grep for `gui_viewers.utils`, `from .utils`, and `from . import utils` under `quicken_helper/` and `tests/` returns no match; `git status --porcelain` shows the file as deleted (AC-19).
- [ ] [P4-T4] D2: in `quicken_helper/gui_viewers/category_popout.py`, import `match_excel` as `mex` directly (no `try/except`, no pragma) and remove the `mex is None` guard; delete `test_compute_category_sets_without_excel_module` from `tests/gui_viewers/test_category_popout.py`. The `monkeypatch.setattr(cp, "mex", ...)` tests are unchanged.
  - Acceptance: the task check over S-POP exits 0; Grep for `pragma: no cover` under `quicken_helper/` returns no match (AC-20).
- [ ] [P4-T5] [phase-gate] Run the Phase 4 gate in the [P1-T9] form with the unit stage over S-HELP, S-APP, S-UTILS, and S-POP; record `FEATURE/evidence/qa-gates/phase-gate.P4.<timestamp>.md`.
  - Acceptance: every stage exits 0 in one pass; no test fails.

### Phase 5 — Final QA, Scope Checks, and Self-Review

- [ ] [P5-T1] Run the final static stages: Black check over `.`, Ruff `--no-fix`, Pyright; record `FEATURE/evidence/qa-gates/final-qc-python-static.<timestamp>.md` with each step's command, exit code, and finding count.
  - Acceptance: Black prints `would be left unchanged`, Ruff prints `All checks passed!`, Pyright prints `0 errors` (AC-25). A failure or rewrite is fixed and the loop restarts at [P5-T1].
- [ ] [P5-T2] Run the final full suite: the launcher pytest suite with `--cov=quicken_helper --cov-branch --cov-report=term-missing`, then `issue-34-coverage.py --save final`, `--totals`, and `--table`; record `FEATURE/evidence/qa-gates/final-qc-pytest.<timestamp>.md` with `Pass type: full`, `Tier: CURRENT`, `Restart reason:`, `Trigger files:`, and `Duration seconds:`.
  - Acceptance: pytest exits 0 with zero failures (AC-22); `--totals` prints `PASS` for both metrics (AC-24). A failure restarts the loop at [P5-T1].
- [ ] [P5-T3] Per-file coverage check: save `git diff -U0 BASE` of the eight modified files to `SCRATCH/issue-34-modified.diff`, then run `issue-34-coverage.py --files`, `--compare phase0` with that diff file, and `--changed-lines` with that diff file; record `FEATURE/evidence/qa-gates/coverage-per-file.<timestamp>.md` with the per-file table, the compare output including every `EXPECTED`, `REMOVED`, and `DELETED` line, and the consumed `final-qc-pytest` artifact name.
  - Acceptance: `--files` prints `PASS` for all eight files; `--compare` prints no `FAIL` line, and each percentage decrease appears only as a named `EXPECTED` outcome (for example `EXPECTED F4` for `match_excel.py` and `EXPECTED D2` for `category_popout.py`, whose covered branches are deleted), `EXPECTED F11` for `scaling.py`, or `DELETED` for `utils.py`; `--changed-lines` prints no `FAIL` line (AC-23).
- [ ] [P5-T4] Scope and hygiene checks; record `FEATURE/evidence/qa-gates/scope-check.<timestamp>.md`: `git diff --name-status BASE` and `git status --porcelain`; `git diff --name-only BASE --` over the never-edited paths of `## Execution Terms`; Grep under `tests/` for `known defect`, `_MISSING_SPLITS`, and `emit_qif_transactions`; Grep of `q_account.py` and the two docstring files of [P1-T8] for `NotImplementedError`; per changed file, the counts of `# noqa`, `# type: ignore`, `# pragma: no cover`, `# pyright:`, `tmp_path`, `tempfile`, and `mkdir` compared with `git show BASE:<path>`; logical line counts of every touched file; a Glob of each new test basename across `tests/`.
  - Acceptance: changed files outside `FEATURE` and `.claude/agent-memory/` are exactly the eight production files, the deleted `utils.py`, and the test files named in Phases 1 to 4; the never-edited path diff lists nothing; `known defect` and `_MISSING_SPLITS` return no match under `tests/`; `NotImplementedError` returns no match in those files; no token count increases; every touched file is at or below 800 lines and new files below 500; each new basename matches one path (AC-19, AC-21, AC-22).
- [ ] [P5-T5] Record `FEATURE/evidence/other/follow-ups.<timestamp>.md` for the orchestrator with one entry each for F9-eq (declined), N4 (declined; follow-up), zero-amount `is_valid` rejection (declined; follow-up), and the `$` in `!Type:Invst` parser limit (not changed; noted), each with the spec reason, plus the agent memory files that cite `quicken_helper/gui_viewers/utils.py` (for their owning agents).
  - Acceptance: the artifact holds the four entries with decision and reason as stated in spec `## Declined Items and Follow-ups`.
- [ ] [P5-T6] Self-review: walk the policy-audit, code-review, and feature-audit templates staged by the orchestrator under `SCRATCH/templates/` (`.dev/templates/policy_audit/` does not exist in this repository) against the diff from `BASE` plus working-tree changes, and write `FEATURE/evidence/qa-gates/self-review.<timestamp>.md` with one PASS, FAIL, or N/A row per checklist item and one row per AC-1 to AC-25 naming its evidence artifact.
  - Acceptance: no FAIL row; a FAIL is fixed, the loop re-runs from [P5-T1], and the self-review is rewritten. When the templates are absent, the executor stops per `## Stop Conditions`. AC-26 stays unchecked for the orchestrator.

**Runtime tier rule:** the test tasks of each suite follow the cadence that the Runtime tiers: line of the planner prompt names for that suite, and CURRENT when the line is absent, as `### Runtime Tiers` in the `atomic-plan-contract` skill states. pytest is at CURRENT, so no T4 confirmation pass or T6 CI coverage gate applies.

## Acceptance Traceability

| AC | Implementing task(s) | Check that fails when unmet |
|---|---|---|
| AC-1, AC-2, AC-3 | [P1-T1], [P1-T2] | F1 regression tests; `_MISSING_SPLITS` Grep |
| AC-4 to AC-7, AC-15 | [P1-T7], [P1-T8] | `test_qif_transaction_to_dict.py`, `test_qaccount_to_dict_serializes_fields`, updated ordering test |
| AC-8, AC-9 | [P2-T1], [P2-T2] | parser tests; `_security"` Grep; deviation record for AC-9 |
| AC-10 | [P3-T1], [P3-T2] | `test_emit_qif_transactions_is_removed`; Grep; Ruff |
| AC-11 | [P3-T3], [P3-T4] | first-seen order test |
| AC-12, AC-16 | [P3-T5], [P3-T6] | F6 tests; `_coerce_mapping_like` Grep; per-file `core_util.py` figures |
| AC-13 | [P1-T3], [P1-T4] | cleared-status tests; `C*` assertion |
| AC-14 | [P1-T5], [P1-T6] | `test_is_valid_accepts_blank_category_with_splits` |
| AC-17 to AC-20 | [P4-T1] to [P4-T4] | call-count test; `BASE` diff; import Grep; pragma Grep |
| AC-21 | docstring edits in [P1-T2], [P1-T7], [P1-T8], [P2-T2], [P3-T2], [P3-T4], [P3-T6], [P4-T1] | [P5-T4] Grep |
| AC-22 | scope rules | [P5-T2] full suite; [P5-T4] diffs and token counts |
| AC-23, AC-24 | every fix task | [P5-T3] `--files`, `--compare`, `--changed-lines`; [P5-T2] `--totals` |
| AC-25 | every task check and gate | [P5-T1] |
| AC-26 | none (CI-dependent) | orchestrator-verified `CI` run on the pull request head at S9 |

## Size Justification

- The plan has 35 tasks because the caller requires, for each of the eight defects F1 to F6, N1, and N2, a separate regression-test task with fail-before evidence followed by its fix task (16 tasks), four implementation phases each closing with a mandatory `[phase-gate]` task, a five-task Phase 0 (three static baselines, the coverage helper, and the `Phase 0 baseline`), four single-item cleanup tasks (F8, F11, D1, D2), and a six-task final phase (static, full suite, per-file coverage, scope checks, follow-ups record, self-review). Merging tasks would combine distinct fail-before and fix outcomes into one acceptance condition.

## Pre-Mortem

- Review checklists: each task names the existing tests it changes with their disposition; [P5-T4] checks suppressions, temporary-file tokens, sizes, basenames, and stale `known defect` text; [P5-T6] walks the three templates and maps AC-1 to AC-25 to evidence.
- Coverage: every modified production file is gated per file at 85% line and 75% branch in [P5-T3] from the single [P5-T2] run, with `--compare` against the `Phase 0 baseline` (a modified file fails only when a line or branch covered at Phase 0 still exists and is no longer covered; an unmodified file fails only on a decrease; percentage changes caused by deleting covered code are reported as named `EXPECTED` outcomes) and `--changed-lines` for added lines; `core_util.py`, the smallest margin, is measured at its own task check in [P3-T6], where the F7 deletion and F6 tests land together; no production file is excluded.
- Mirror parity: not applicable; no mirrored or bundled harness file is changed and no fact of the execution-environment brief changes, so no brief-update task is needed.
- File size: the largest touched production file is `qif_file_parser_emitter.py` (585 lines) and no edit grows it by more than a few lines; test files receiving tests are below 400 lines; `tests/gui_viewers/test_merge_tab.py` (baseline 1201) is not edited, and [P5-T4] diffs it from `BASE`.
- Test isolation: one `pytest -n auto` run through the launcher per gate, re-run only after a fix; the F1 test asserts identity only and never mutates a default list; `helpers.mod`, `app_mod.detect_system_font_scale`, and `cp.mex` are replaced through `monkeypatch`; writer tests use `io.StringIO`; new basenames are unique.
- CI-only behavior: CI runs tests on Windows and static checks on Linux with Pyright pinned to Windows; the F5 test asserts row order, which no longer depends on the per-process hash seed; F11 removes the host DPI call, and the resulting `scaling.py` coverage change is reported as `EXPECTED F11` rather than hidden; the green `CI` run (AC-26) is orchestrator-verified.
- Evidence: every artifact is under `FEATURE/evidence/<kind>/` with the four fields and UTC write-time stamps; each fail-before run is under `regression-testing` with `ExpectedExitCode: 1`; F5 may use a fail-before exception dossier; the spec's `evidence/coverage/` path is replaced by `qa-gates` and recorded; scratch paths are recorded as `SCRATCH`.

## Test Plan

- Regression: F1, N1, N2, F2 in Phase 1; F3 in Phase 2; F4, F5, F6 in Phase 3, each with a fail-before artifact before its fix.
- Unit: F8 call count, `QAccount.to_dict`, `to_dict` key omission, security and cleared forms, F3 malformed value, F6 later non-string key.
- Integration: none local; integration and golden lanes run in CI only.
- Coverage evidence: `FEATURE/evidence/baseline/pytest-coverage-baseline.<timestamp>.md`, `FEATURE/evidence/qa-gates/final-qc-pytest.<timestamp>.md`, `FEATURE/evidence/qa-gates/coverage-per-file.<timestamp>.md`.

## Open Questions / Notes

- Spec AC-23 names `evidence/coverage/`, which is not a canonical evidence kind; this plan writes the per-file coverage evidence under `evidence/qa-gates/`.
- The `$` line inside `!Type:Invst` is still read as `transfer_amount`; the F3 round-trip test does not depend on that line.
