# qif-account-block-round-trip (Plan)

- **Issue:** #36
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-02T19-44
- **Status:** Draft
- **Version:** 1.0
- **Work Mode:** full-bug
- **Inputs:** `spec.md` (sole acceptance-criteria source, AC-1 to AC-17), `issue.md`, `research/2026-12-03T00-50-qif-account-block-round-trip-research.md`, `evidence/baseline/test-cadence-tier.2026-12-03T00-56.md` (all in `FEATURE`)

## Required References

- Policy reading order: `.claude/skills/policy-compliance-order/SKILL.md`; rules `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/self-explanatory-code-commenting.md`, `.claude/rules/tonality.md`.
- Tool routes, the test-execution launcher (exit 75 is a queue timeout: wait for the holder and re-run; never a failure), Poetry forms in a worktree (`env -u VIRTUAL_ENV`), and command-text restrictions (no `cd` chained before a read command; multi-step work in `sh SCRATCH/<file>.sh`): `.claude/skills/execution-environment/SKILL.md`; this plan does not restate them. Evidence conventions: `.claude/skills/evidence-and-timestamp-conventions/SKILL.md`. Test cadence: `## Test Cadence (Mandatory)` of `.claude/skills/atomic-plan-contract/SKILL.md`.

## Execution Terms

- `FEATURE` is `.dev/active/0036-qif-account-block-round-trip`. `SCRATCH` resolves to `<session scratchpad>/issue-36/`; helper files are named `issue-36-<purpose>.<ext>`. The issue #34 helpers in the sibling scratch directory `issue-34` (`issue-34-coverage.py`, `issue-34-taskcheck.sh`, `issue-34-phasegate.sh`) may be copied into `SCRATCH` and adapted. Python receives Windows-form paths (`C:/...`), never `/c/...`. Artifacts record the token `SCRATCH`, never a host path.
- Runtime tiers: pytest=CURRENT (`FEATURE/evidence/baseline/test-cadence-tier.2026-12-03T00-56.md`, reason `TIER_CONFIG_MISSING`). The full suite runs only in [P0-T5] and in the final QA loop ([P4-T2]); no T4 confirmation pass or T6 CI coverage gate applies.
- Evidence: every artifact is `FEATURE/evidence/<kind>/<name>.<timestamp>.md` with the UTC write time and carries `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`; a consumer selects the lexicographically greatest `<name>.*.md`. Task checks write `FEATURE/evidence/other/task-check.P<N>-T<M>.<timestamp>.md`. Fail-before runs write `FEATURE/evidence/regression-testing/fail-before.<item>.<timestamp>.md` with `ExpectedExitCode: 1`, each failing node ID, and its exception type; pass-after runs write `FEATURE/evidence/regression-testing/pass-after.<item>.<timestamp>.md`.
- `BASE` is the output of `git merge-base origin/main HEAD`. The executor does not commit, push, or open pull requests. Scope checks pair a `BASE`-anchored `git diff --name-status` with `git status --porcelain`.
- Route: direct mode is sufficient (three production Python files, the batch-budget maximum).
- Production edits are limited to `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/data_model/q_wrapper/q_transaction.py`, and `quicken_helper/legacy/qif_writer.py`. Never edited: `tests/gui_viewers/test_merge_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `quicken_helper/gui_viewers/scaling.py`, `quicken_helper/gui_viewers/app.py`, `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/data_model/q_wrapper/q_account.py`, `tests/data_model/q_wrapper/test_qif_account.py`, `pyproject.toml`, `poetry.lock`, and everything under `.github/`.
- Code and test rules: Arrange-Act-Assert; a docstring per test, class, function, and helper; intent comments above loops and comprehensions and decision comments above non-trivial branches (`.claude/rules/self-explanatory-code-commenting.md`); in-memory text and `io.StringIO` only, with no `tmp_path`, `tempfile`, `mkdir`, real file I/O, subprocess, or network in tests; fixed dates, no clock reads. Ruff TC006 (quoted `cast` types) and B010 (no `setattr(obj, "<literal>", value)`) and Pyright strict apply to tests. No `# type: ignore`, `# noqa`, `# pyright:`, `# pragma: no cover`, coverage `omit`/`exclude` entry, private-access ignore, or new dependency is added. A new test basename is checked unique with a Glob of `tests/**/<basename>` before creation (`tests/` has no `__init__.py`); new test files stay below 500 logical lines.
- `[expect-fail]` tasks add tests that fail until the next fix task. Their task check passes when the only failures are the task's named tests, each failing with the exception named in the task, and every other selected test passes.

### Coverage Helper

`SCRATCH/issue-36-coverage.py` (created in [P0-T4], adapted from `issue-34-coverage.py`) reads `artifacts/python/coverage.json`, normalizes `\` to `/` in file keys, and offers:

- `--save <label>`: copies the report to `SCRATCH/issue-36-cov-<label>.json`.
- `--table`: one row per file under `quicken_helper/` as `<path> | <covered_lines>/<num_statements> | <covered_branches>/<num_branches>`, plus a `TOTAL` row.
- `--totals`: covered/total lines and branches, percentages to two decimals, and `PASS` or `FAIL` against 85% line and 75% branch; exits 1 on `FAIL`.
- `--files`: for each of the three modified production files, line and branch percentages and `PASS` or `FAIL` against 85% and 75%; exits 1 on any `FAIL` or missing file.
- `--compare <label> <diff file>`, with `<diff file>` the `git diff -U0 BASE` text of the three modified files:
  - Unmodified file: prints `FAIL <path>` only when its covered line count or covered branch count is below the saved value.
  - Modified file: the diff hunks give the old-to-new line map of unchanged lines. Prints `FAIL <path>:<line>` for each line covered in the saved report that still exists and is now missing, and `FAIL <path>:<from>-><to>` for each branch executed in the saved report whose two endpoints still exist and that is now missing. Lines and branches inside deleted hunks are counted as `REMOVED` and never fail. Lines come from `executed_lines` and `missing_lines`, branches from `executed_branches` and `missing_branches`; a negative branch endpoint (an exit arc) is mapped through its absolute line number and keeps its sign.
  - Exits 1 on any `FAIL`.
- `--changed-lines <diff file>`: prints `FAIL <path>:<line>` for every added line that the report lists as missing; exits 1 on any.

### Test Selections

- Rule: a task's selection is every file under `tests/` that matches a Grep for the tokens of each production file the task changes, plus each test file the task creates or edits. Integration and golden lanes are never selected.
- S-PARSE: tokens `qif_file_parser_emitter`, `QifFileParserEmitter`. S-QT: tokens `q_transaction`, `QTransaction`. S-WRITE: tokens `qif_writer`, `legacy_write`, `write_qif`.
- Task-check form (script `SCRATCH/issue-36-taskcheck.sh`): Black check, Ruff `--no-fix`, and Pyright on the task's files, then the launcher pytest run of the selection with `--cov=<dotted module of the task> --cov-branch --cov-report=term-missing`; the module figure is informational, not gate evidence.
- Phase-gate form (script `SCRATCH/issue-36-phasegate.sh`): Black check over `.`, Ruff `--no-fix`, Pyright repository-wide (the repository defines no architecture or contract stage), and the unit stage over the phase's union through the launcher; the gate records `FEATURE/evidence/qa-gates/phase-gate.P<N>.<timestamp>.md` with the union and its rule. Acceptance of every gate: each stage exits 0 in one pass; Black prints `would be left unchanged`, Ruff prints `All checks passed!`, Pyright prints `0 errors`, and no test fails.

## Stop Conditions

- `BLOCKED` is reported only before [P0-T1] (preflight defect, or a launcher or Poetry environment that cannot start).
- From [P0-T1] on, a test that fails outside its `[expect-fail]` window and cannot be fixed within the task's file set, a launcher refusal (`TEST_EXECUTION_POLICY_BLOCKED:`), a file-size denial, a Pyright error that needs a suppression, or a regression test that passes before its fix (other than the named pass-before controls) stops execution: no further box is checked, and `FEATURE/evidence/other/execution-stop.<timestamp>.md` records the failure with the four fields for the orchestrator.

## Implementation Plan (Atomic Tasks)

### Phase 0 — Baseline

- [ ] [P0-T1] Capture the Black check over `.` in `FEATURE/evidence/baseline/black-baseline.<timestamp>.md`.
  - Acceptance: records the exit code and the count of files that would be reformatted; a clean tree prints `would be left unchanged`. Drift is recorded and not fixed.
- [ ] [P0-T2] Capture Ruff `--no-fix` in `FEATURE/evidence/baseline/ruff-baseline.<timestamp>.md`.
  - Acceptance: records the exit code and finding count; a clean tree prints `All checks passed!`.
- [ ] [P0-T3] Capture Pyright in `FEATURE/evidence/baseline/pyright-baseline.<timestamp>.md`.
  - Acceptance: records the exit code and error count; a clean tree prints `0 errors`.
- [ ] [P0-T4] Create `SCRATCH/issue-36-coverage.py` per `### Coverage Helper`, plus `SCRATCH/issue-36-taskcheck.sh` and `SCRATCH/issue-36-phasegate.sh` per `### Test Selections`; record the mode list in `FEATURE/evidence/other/coverage-script.<timestamp>.md`.
  - Acceptance: the artifact lists the six modes and the two scripts; a `--help` run of the helper exits 0.
- [ ] [P0-T5] Run the `Phase 0 baseline`: the launcher pytest suite with `--cov=quicken_helper --cov-branch --cov-report=term-missing`, then `issue-36-coverage.py --save phase0`, `--totals`, `--files`, and `--table`; record `FEATURE/evidence/baseline/pytest-coverage-baseline.<timestamp>.md`.
  - Acceptance: `Output Summary:` records the passed and failed counts, both repository totals, and the re-measured line and branch figures of `quicken_helper/legacy/qif_writer.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, and `quicken_helper/data_model/q_wrapper/q_transaction.py`; the body holds the full `--table` output.

### Phase 1 — Parser Account-Block Classification

- [ ] [P1-T1] [expect-fail] Intentional update (AC-1, AC-12): restore `test_investment_security_survives_emit_and_reparse` in `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` to the account-block form: parse `_header("Brokerage", "Invst")` plus the `YACME`, `I10`, `Q3`, `O1` transaction, emit `first.emit_qif(with_account=True, with_type=True)` with a trailing newline and no prepended header, re-parse, and assert `len(reparsed) == 1`, `reparsed[0] == first`, and the security equal to the expected `QSecurity` and to `first.security`. Remove the docstring sentence about the issue #34 deviation and adjust the module docstring to say that this test parses emitted text. Reason: the reduced form avoided the parser defect. Run it and record `FEATURE/evidence/regression-testing/fail-before.parser-ac1.<timestamp>.md`.
  - Acceptance: the test fails with `AssertionError` on the re-parse count (0 transactions), matching the issue #34 record; no other test in the file changes.
- [ ] [P1-T2] [expect-fail] Create `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py` (unique basename) with:
  - `test_bank_round_trip_through_account_block` (AC-2): parse an account block `NChecking`, `TBank`, `DMain account`, `^`, `!Type:Bank`, then one transaction with `C*`, payee, memo, `L--Split--/Trip` (the category line that `QTransaction.emit_category` writes for a transaction with splits, so the re-parsed category equals the first; a `LFood/Trip` input would re-parse as `--Split--` and fail the equality after the fix), and two splits (one with a tag); assert the first parse yields one transaction; emit it with `emit_qif(with_account=True, with_type=True)`, re-parse, assert one transaction and `reparsed[0] == first`. Fails before because the first parse yields 0 transactions (`AssertionError`).
  - `test_emit_transactions_two_accounts_reparse` (AC-3): `QuickenFile` (from `quicken_helper.data_model.q_wrapper.q_file`) with two `Checking`/`!Type:Bank` and one `Card`/`!Type:CCard` `QTransaction` objects; parse `emit_transactions()`; assert the count is 3 and the account names are `Checking`, `Checking`, `Card` in order. Fails before (count 0, `AssertionError`).
  - `test_account_block_classified_as_transaction` (AC-4), parametrized over `break_into_sections`; each row asserts that `"Account"` is absent and the `"Transaction"` slice starts with `!Account`. Rows: `N,T` then `!Type:Bank` (labeled pass-before control); `N,T,D`; `N,T,D<text>`; `N,T,D,L500`; `N,T,/01/02/2024,$5.25`; `N` only; `N,T` then lower-case `!type:bank`; `N,T,D` then `!Type:CCard`, `!Type:Invst`, and `!Type:Oth A`. Every row except the control fails before (`AssertionError`), because `!Type:` is not at offset 4 or does not match case-sensitively.
  - `test_account_list_stays_account` (AC-5), parametrized; each row first asserts `"Account" in sections` (so a missing key fails with `AssertionError`, not `KeyError`), then that the `"Account"` slice starts with the block's first line. Pass-before controls: a multi-record list whose first record has `D`, `L`, `/`, `$` lines; a one-record list at end of input; a one-record list followed by `!Clear:AutoSwitch`; a one-record `N,T,D` list followed by `!Type:Cat` (offset 5); an `!Option:AutoSwitch`-led two-record list; a block `N,T` with no `^` before `!Type:Bank` (with three or more field lines `!Type:` would sit at offset 4 and the row would not pass before); and a block `N,T` at end of input with no `^` (covers the end-of-input branch). The row `N,T,^` followed by `!Type:Cat` at offset 4 fails before (classified `"Transaction"`, `AssertionError`).
  - `test_parse_full_file_with_account_list_and_register` (AC-6): `!Option:AutoSwitch`, `!Account`, two list records with `D`, `L`, and `$` lines, `!Clear:AutoSwitch`, `!Account`, `NChecking`, `TBank`, `DMain`, `^`, `!Type:Bank`, two transactions; assert both list accounts by name and both transactions with account `Checking`. Fails before (0 transactions, `AssertionError`).
  - Record `FEATURE/evidence/regression-testing/fail-before.parser.<timestamp>.md` with every failing node ID and the passing control IDs.
  - Acceptance: exactly the rows and tests named as failing fail with `AssertionError`; every labeled control passes.
- [ ] [P1-T3] Parser fix in `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`: `_is_account_list` scans from `start + 1` to the first line whose stripped text is `^`; it returns False when the next line exists and is a transaction-type header, True otherwise, and True when a line starting with `!` or the end of input comes first. Add the private helper `_is_transaction_type_header` (stripped, lower-cased line maps to `"Transaction"` in `_SECTION_NORMALIZE`) with a docstring; update the `_is_account_list` docstring and add the loop intent comment. Existing-test dispositions (unchanged, each passing): `test_break_into_sections_classifies_headers`; `test_parse_malformed_account_group_raises_value_error`, `test_parse_unparseable_account_is_skipped`, `test_parse_empty_group_body_logs_debug`, `test_parse_account_section_builds_accounts` in `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py`; `test_parse_qif_unified_protocol_reads_patched_stream` in `tests/controllers/test_qif_loader_protocol.py`; the `_header()` tests; `tests/data_model/q_wrapper/test_qif_account.py`. Record `FEATURE/evidence/regression-testing/pass-after.parser.<timestamp>.md`.
  - Acceptance: the task check over S-PARSE exits 0 with every [P1-T1] and [P1-T2] test passing; the file stays at or below 700 logical lines (AC-1 to AC-7).
- [ ] [P1-T4] [phase-gate] Run the Phase 1 gate with the unit stage over S-PARSE plus the two test files of [P1-T1] and [P1-T2]; record `FEATURE/evidence/qa-gates/phase-gate.P1.<timestamp>.md`.
  - Acceptance: the phase-gate acceptance of `### Test Selections`.

### Phase 2 — `QTransaction.is_valid`

- [ ] [P2-T1] [expect-fail] Add `test_to_dict_accepts_uncategorized_zero_amount` to `tests/data_model/q_wrapper/test_qif_transaction_regressions.py`: `QTransaction(date=date(2025, 1, 2))` (amount and category at defaults); `to_dict()` returns `category == ""` and `amount == "0"`. Record `FEATURE/evidence/regression-testing/fail-before.is-valid.<timestamp>.md`.
  - Acceptance: the test fails with `ValueError` raised by `to_dict` (AC-10 fail-before).
- [ ] [P2-T2] [expect-fail] Intentional update (AC-10, AC-12) in `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`: `test_is_valid_reports_required_fields` rows `{"amount": Decimal(0)}` and `{"category": ""}` expect `True` and the docstring states the date-only rule; `test_to_dict_rejects_invalid_transaction` builds its transaction with `make_txn(txn_date=date(1900, 1, 1))`, matches the message token `Must have a date`, and its docstring names the sentinel date. Reason: amount and category are data, not validity. Append the run to the [P2-T1] artifact.
  - Acceptance: the two rows fail with `AssertionError` and the message match fails with `AssertionError` (pattern not found); the sentinel-date row still passes.
- [ ] [P2-T3] [expect-fail] Intentional update (AC-10, AC-12) in `tests/data_model/q_wrapper/test_qif_transaction_regressions.py`: `test_is_valid_accepts_blank_category_with_splits` rows `blank-category-without-splits` and `zero-amount` expect `True`; `missing-date` stays `False`; the docstring states the date-only rule. Append the run to the [P2-T1] artifact.
  - Acceptance: the two rows fail with `AssertionError`; `blank-category-with-split` and `missing-date` pass.
- [ ] [P2-T4] Model fix in `quicken_helper/data_model/q_wrapper/q_transaction.py`: `is_valid` returns `self.date != _MISSING_DATE`; its docstring states the date-only rule; the `to_dict` `Raises:` text names the date; the `ValueError` message becomes "Invalid Transaction. Must have a date to return a dictionary". Remove the decision comment about blank categories. Record `FEATURE/evidence/regression-testing/pass-after.is-valid.<timestamp>.md`.
  - Acceptance: the task check over S-QT exits 0 with every [P2-T1] to [P2-T3] test passing (AC-10).
- [ ] [P2-T5] [phase-gate] Run the Phase 2 gate with the unit stage over S-QT; record `FEATURE/evidence/qa-gates/phase-gate.P2.<timestamp>.md`.
  - Acceptance: the phase-gate acceptance of `### Test Selections`.

### Phase 3 — Legacy Writer Dates and Tags

- [ ] [P3-T1] [expect-fail] Create `tests/legacy/test_qif_writer_dates_tags.py` (unique basename), each test writing through `qif_writer.legacy_write(None, None, io.StringIO(), record)`:
  - `test_legacy_write_normalizes_date` (AC-8), parametrized on the `D` line: `2025-01-02`, `01/02'25`, and `datetime.date(2025, 1, 2)` write `D01/02/2025` (fail before, `AssertionError`); `01/02/2025` writes `D01/02/2025` and `bad` writes `Dbad` (labeled pass-before controls).
  - `test_legacy_write_writes_tags` (AC-9), parametrized exact lines: category `Food` with tag `Trip` gives `LFood/Trip`; empty category with tag `Trip` gives `L/Trip`; a split with category `Food` and tag `Trip` gives `SFood/Trip`. Each fails before (`AssertionError`).
  - `test_legacy_write_tags_survive_reparse` (AC-9): a written record with `account` `Checking` (the parser's transaction pattern requires the `!Account` block), a transaction tag, and a split with category, tag, and `amount` (a split without `$` raises `ValueError` in the parser), parsed with `QifFileParserEmitter`, yields tag `Trip` on the transaction and on the split. Fails before (`AssertionError`).
  - `test_legacy_write_merge_shaped_excel_split` (AC-11): `QTransaction` with `QAccount(name="Checking", type="Bank")`, `QifHeader(code="!Type:Bank")`, `date(2025, 1, 2)`, amount `-5`, category `""`, and one `ExcelSplit(category="Food", amount=Decimal("-5"), memo="", tag="Trip", rationale=<non-empty text>)`; `to_dict()` is written and the text equals exactly `!Account`, `NChecking`, `TBank`, `^`, `!Type:Bank`, `D01/02/2025`, `T-5`, `SFood/Trip`, `$-5`, `^`, each newline-terminated (no `E` line, no rationale text). Fails before (`D2025-01-02` and `SFood`, `AssertionError`).
  - Capture `FEATURE/evidence/regression-testing/writer-text.before.<timestamp>.md` with the text written for the date, tag, and Merge rows, and record `FEATURE/evidence/regression-testing/fail-before.writer.<timestamp>.md`.
  - Acceptance: exactly the rows named as failing fail with `AssertionError`; the two controls pass.
- [ ] [P3-T2] [expect-fail] Intentional update (AC-8, AC-12) in `tests/legacy/test_qif_to_csv_unit.py`: `test_write_qif_basic_bank_record_in_memory` asserts `D01/02/2025` in place of `D2025-01-02`, and its comment states that dates are written as `MM/DD/YYYY`. Reason: the writer normalizes dates. Append the run to the [P3-T1] artifact.
  - Acceptance: the test fails with `AssertionError` before the fix.
- [ ] [P3-T3] Writer fix in `quicken_helper/legacy/qif_writer.py`: `legacy_write` writes the date through one private helper that parses with `to_date(value, False)` and returns `%m/%d/%Y` text, or the original text when the result is `default_date()`; `L` and `S` lines go through one private helper that returns `<cat>/<tag>`, `<cat>`, `/<tag>`, or nothing. Both helpers carry docstrings; branches carry decision comments. Existing-test dispositions (unchanged, passing): every writer test in `tests/legacy/test_qif_writer.py`, `tests/legacy/test_qif_writer_extra.py`, `tests/legacy/test_qif_writer_legacy_write.py`, and `tests/legacy/test_qif_writer_filters.py` (records already `MM/DD/YYYY`, no tag keys); `test_legacy_write_prints_flat_record` in `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py` (asserts no date line). Capture `FEATURE/evidence/regression-testing/writer-text.after.<timestamp>.md` and `FEATURE/evidence/regression-testing/pass-after.writer.<timestamp>.md`.
  - Acceptance: the task check over S-WRITE exits 0 with every [P3-T1] and [P3-T2] test passing; the file stays at or below 700 logical lines (AC-8, AC-9, AC-11).
- [ ] [P3-T4] [phase-gate] Run the Phase 3 gate with the unit stage over S-WRITE plus `tests/legacy/test_qif_writer_dates_tags.py`; record `FEATURE/evidence/qa-gates/phase-gate.P3.<timestamp>.md`.
  - Acceptance: the phase-gate acceptance of `### Test Selections`.

### Phase 4 — Final QA, Scope Checks, and Self-Review

- [ ] [P4-T1] Run the final static stages: Black check over `.`, Ruff `--no-fix`, Pyright; record `FEATURE/evidence/qa-gates/final-qc-python-static.<timestamp>.md` with each step's command, exit code, and finding count.
  - Acceptance: Black prints `would be left unchanged`, Ruff prints `All checks passed!`, Pyright prints `0 errors` (AC-16). A failure or rewrite is fixed and the loop restarts at [P4-T1].
- [ ] [P4-T2] Run the final full suite: the launcher pytest suite with `--cov=quicken_helper --cov-branch --cov-report=term-missing`, then `issue-36-coverage.py --save final`, `--totals`, and `--table`; record `FEATURE/evidence/qa-gates/final-qc-pytest.<timestamp>.md` with `Pass type: full`, `Tier: CURRENT`, `Restart reason:`, `Trigger files:`, and `Duration seconds:`.
  - Acceptance: pytest exits 0 with zero failures, including every test named in [P1-T3] (AC-7, AC-16); `--totals` prints `PASS` for both metrics (AC-15). A failure restarts the loop at [P4-T1].
- [ ] [P4-T3] Per-file coverage: save `git diff -U0 BASE` of the three production files to `SCRATCH/issue-36-modified.diff`, then run `issue-36-coverage.py --files`, `--compare phase0` with that file, and `--changed-lines` with that file; record `FEATURE/evidence/qa-gates/coverage-per-file.<timestamp>.md` with the per-file table, the compare output including every `REMOVED` line, the Phase 0 and final figures side by side, and the consumed `final-qc-pytest` artifact name.
  - Acceptance: `--files` prints `PASS` for all three files; `--compare` and `--changed-lines` print no `FAIL` line (AC-15).
- [ ] [P4-T4] Scope and hygiene checks; record `FEATURE/evidence/other/scope-check.<timestamp>.md`: `git diff --name-status BASE` and `git status --porcelain`; `git diff --name-only BASE --` over the never-edited paths of `## Execution Terms` and the unmodified test files named in [P1-T3]; per changed file, the counts of `# noqa`, `# type: ignore`, `# pragma: no cover`, `# pyright:`, `tmp_path`, `tempfile`, and `mkdir` compared with `git show BASE:<path>`; logical line counts of every touched file; a Glob of each new test basename across `tests/`.
  - Acceptance: changed files outside `FEATURE` and `.claude/agent-memory/` are exactly the three production files, the two created test files, and the four edited test files of [P1-T1], [P2-T1] to [P2-T3], and [P3-T2]; the never-edited path diff lists nothing; no token count increases; `pyproject.toml` and `poetry.lock` are unchanged; every touched production file is at or below 800 logical lines and new test files below 500; each new basename matches one path (AC-7, AC-13, AC-14, AC-16).
- [ ] [P4-T5] Record `FEATURE/evidence/other/intentional-test-updates.<timestamp>.md`: one entry per update in [P1-T1], [P2-T2], [P2-T3], and [P3-T2] with the test node ID, the old and new assertion, the behavior change it reflects, and its fail-before artifact; plus the `git diff BASE` of those four files showing no other assertion removed or weakened.
  - Acceptance: the artifact holds exactly those updates, and the diff shows no other changed assertion (AC-12).
- [ ] [P4-T6] Record `FEATURE/evidence/other/follow-ups.<timestamp>.md` for the orchestrator with one entry per item of spec `## Declined Items and Follow-ups` (item (d) declined; CSV Tag and Labels columns declined; CSV date form; dict section overwrite in `break_into_sections`; two-`/` unpacking error; `!` inside a transaction body; `QuickenFile.emit_qif` header arguments; `transfer_amount` not written by `legacy_write`; unknown account record codes), each with its decision and reason.
  - Acceptance: the artifact holds all nine entries with decision and reason as stated in the spec.
- [ ] [P4-T7] Self-review: walk the policy-audit, code-review, and feature-audit templates staged by the orchestrator under `SCRATCH/templates/` (`.dev/templates/policy_audit/` does not exist in this repository) against the diff from `BASE` plus working-tree changes; write `FEATURE/evidence/qa-gates/self-review.<timestamp>.md` with one PASS, FAIL, or N/A row per checklist item, and `FEATURE/evidence/other/ac-verification.<timestamp>.md` with one row per AC-1 to AC-16 naming its evidence artifact.
  - Acceptance: no FAIL row; a FAIL is fixed, the loop re-runs from [P4-T1], and both artifacts are rewritten. When the templates are absent, the executor stops per `## Stop Conditions`. AC-17 stays unchecked for the orchestrator.

**Runtime tier rule:** the test tasks of each suite follow the cadence that the Runtime tiers: line of the planner prompt names for that suite, and CURRENT when the line is absent, as `### Runtime Tiers` in the `atomic-plan-contract` skill states. pytest is at CURRENT, so no T4 confirmation pass or T6 CI coverage gate applies.

## Acceptance Traceability

| AC | Implementing task(s) | Check that fails when unmet |
|---|---|---|
| AC-1 | [P1-T1], [P1-T3] | `test_investment_security_survives_emit_and_reparse` |
| AC-2, AC-3 | [P1-T2], [P1-T3] | `test_bank_round_trip_through_account_block`, `test_emit_transactions_two_accounts_reparse` |
| AC-4, AC-5, AC-6 | [P1-T2], [P1-T3] | `test_account_block_classified_as_transaction`, `test_account_list_stays_account`, `test_parse_full_file_with_account_list_and_register` |
| AC-7 | [P1-T3] dispositions | [P4-T2] full suite; [P4-T4] unmodified-path diff |
| AC-8 | [P3-T1], [P3-T2], [P3-T3] | `test_legacy_write_normalizes_date`; `test_write_qif_basic_bank_record_in_memory` |
| AC-9 | [P3-T1], [P3-T3] | `test_legacy_write_writes_tags`, `test_legacy_write_tags_survive_reparse` |
| AC-10 | [P2-T1] to [P2-T4] | `test_to_dict_accepts_uncategorized_zero_amount`; updated `is_valid` and `to_dict` tests |
| AC-11 | [P3-T1], [P3-T3] | `test_legacy_write_merge_shaped_excel_split` |
| AC-12 | [P1-T1], [P2-T2], [P2-T3], [P3-T2] | [P4-T5] record and diff |
| AC-13, AC-14 | scope rules | [P4-T4] |
| AC-15 | every fix task | [P4-T2] `--totals`; [P4-T3] `--files`, `--compare`, `--changed-lines` |
| AC-16 | every task check and gate | [P4-T1], [P4-T2], [P4-T4] line counts |
| AC-17 | none (CI-dependent) | orchestrator-verified `CI` run on the pull request head |

## Size Justification

- The plan has 25 canonical tasks, above the 20-task guideline (it stays below 250 lines), because the caller requires, for each of the three defects, a regression-test task with fail-before evidence before its fix task, each intentional update to an existing test as a separate named task (four tasks), a mandatory `[phase-gate]` task closing each of the three implementation phases, a five-task Phase 0 (three static baselines, the helpers, and the `Phase 0 baseline`), and a seven-task final phase (static, full suite, per-file coverage, scope, AC-12 record, follow-ups record, self-review). The regression tasks carry their full row matrices because each row's fail-before or pass-before status is an asserted value of the spec.

## Pre-Mortem

- Review checklists: every changed existing test is a named task with its reason and recorded in [P4-T5]; [P1-T3] and [P3-T3] list the existing tests left unchanged; docstrings, the `to_dict` `Raises:` text, and the error message are updated with the rule; [P4-T7] walks the three templates and maps AC-1 to AC-16 to evidence.
- Coverage: each new branch (record ends at `^` with and without a following transaction header, header or end of input before `^`, unparseable date fallback, tag with and without category, split tag) has a named row; per-file figures for the three files come from the single [P4-T2] run and are compared with the `Phase 0 baseline` in [P4-T3], where `--compare` fails only for a line or branch covered at Phase 0 that still exists and is no longer covered; the branches removed from `is_valid` are reported as `REMOVED`; no production file is excluded.
- Mirror parity: not applicable; no file under `.claude/`, `.agents/`, `.codex/`, `.github/`, or a bundle changes, and no fact of the execution-environment brief changes, so no brief-update task is needed.
- File size: `qif_writer.py` and `qif_file_parser_emitter.py` start between 500 and 700 logical lines; each fix adds one small helper and is held at or below 700 by [P1-T3] and [P3-T3]; new tests go in two new files below 500 lines; [P4-T4] counts every touched file.
- Test isolation: one `pytest -n auto` run through the launcher per gate, re-run only after a fix; writer tests use `io.StringIO`, parser tests use in-memory text; no module state is replaced; new basenames are checked unique.
- CI-only behavior: CI runs tests on Windows and static checks on Linux; tests compare strings built with `\n` and read no files, so line-ending translation cannot apply; dates are fixed values; the green `CI` run (AC-17) is orchestrator-verified.
- Evidence: every artifact is under `FEATURE/evidence/<kind>/` with the four fields and UTC write-time stamps; each fail-before run is under `regression-testing` with `ExpectedExitCode: 1`, and pass-before rows are labeled controls; the writer text before and after the fix is recorded; scratch paths are recorded as `SCRATCH`.

## Test Plan

- Regression: parser (Phase 1), `is_valid` (Phase 2), writer dates, tags, and the Merge shape (Phase 3), each with fail-before and pass-after artifacts.
- Integration: none local; integration and golden lanes run in CI only.
- Coverage evidence: `FEATURE/evidence/baseline/pytest-coverage-baseline.<timestamp>.md`, `FEATURE/evidence/qa-gates/final-qc-pytest.<timestamp>.md`, `FEATURE/evidence/qa-gates/coverage-per-file.<timestamp>.md`.

## Open Questions / Notes

- AC-1 and AC-2 assert full `QTransaction` equality after a round trip; a mismatch caused by a field outside the account-block classification (for example the emitted date form) stops execution per `## Stop Conditions` with the differing field recorded.
