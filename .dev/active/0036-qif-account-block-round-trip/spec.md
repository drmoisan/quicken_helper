# qif-account-block-round-trip (Spec)

- **Issue:** #36
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-03
- **Status:** Draft
- **Version:** 0.2
- **Work Mode:** full-bug (acceptance criteria source: this file only)
- **Research:** `.dev/active/0036-qif-account-block-round-trip/research/2026-12-03T00-50-qif-account-block-round-trip-research.md` (authoritative for causes, fix designs, the tests that change, constraints, and follow-ups)

## Context

- Summary: text emitted by `QTransaction.emit_qif(with_account=True, with_type=True)` and by `QuickenFile.emit_transactions` is not read back by `QifFileParserEmitter.parse`; the re-parse returns no transaction. `QAccount.qif_entry(with_header=True)` writes a `D<description>` line in every account block, and `QifFileParserEmitter._is_account_list` tests only the line at offset `start + 4` for `!Type:`. Any single account block that is not exactly `N`, `T`, `^` is therefore classified as an account list, and the transactions that follow it are skipped. The issue #34 probe recorded a re-parse count of 0 (`.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/other/deviation.F3-round-trip.2026-12-03T00-02.md`).
- Related observations from issue #34 and the review of pull request #35, confirmed by the research and fixed in this change:
  - The legacy QIF writer (`legacy_write`) prints the `date` value verbatim, so records produced by `QTransaction.to_dict` are written as `D2025-01-02` (ISO), while QFX input is written as `D01/02/2025`.
  - `legacy_write` ignores the `tag` key on the transaction and on each split, so Convert and Merge output drops tags.
  - `QTransaction.is_valid` rejects a transaction with a zero amount or with no category and no splits; `to_dict` then raises `ValueError`, so one such transaction fails a whole Convert run or Merge save.
  - No test sends a Merge-shaped transaction carrying `ExcelSplit` splits through `legacy_write`.
- Observed environment: in-memory parse and emit through the repository's own model and parser; no external file is required to reproduce.
- Impact: any workflow that re-reads QIF text emitted by the model loses every transaction. Convert and Merge write ISO dates and drop tags in written QIF files, and fail on one zero-amount or uncategorized transaction.
- First observed: 2026-12-03, during issue #34.

## Repro & Evidence

Repro (primary defect):

1. Parse `!Account\nNBrokerage\nTInvst\n^\n!Type:Invst\nD01/02/2024\nT-30\nYACME\nI10\nQ3\nO1\n^\n` with `QifFileParserEmitter`.
2. Emit the parsed transaction with `emit_qif(with_account=True, with_type=True)`. The output contains `!Account / NBrokerage / TInvst / D / ^ / !Type:Invst / ...`.
3. Parse the emitted text. Observed: zero transactions. Expected: one transaction equal to the first.

Expected:

- A file emitted with an account block and a type header parses back into the same transactions.
- Each related observation is either confirmed with a failing test and fixed, or declined with a reason.

Evidence produced by this change is written only to these folders of `.dev/active/0036-qif-account-block-round-trip/`:

- `evidence/baseline/` — `Phase 0 baseline` toolchain and coverage results, including the re-measured per-file figures of `quicken_helper/legacy/qif_writer.py`.
- `evidence/regression-testing/` — fail-before and pass-after runs of each new regression test, and the before and after writer text for the date and tag fixes.
- `evidence/qa-gates/` — final QA toolchain results and per-file coverage.
- `evidence/other/` — scope check, the record of intentional test updates, AC verification, and CI results.

## Scope & Non-Goals

- In scope (three production files):
  - `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` — structural account-block classification in `_is_account_list`. The emitter (`QAccount.qif_entry`) is unchanged.
  - `quicken_helper/legacy/qif_writer.py` — date normalization to `%m/%d/%Y` in `legacy_write`, with unparseable text written unchanged; the `tag` key written as `L<cat>/<tag>` and `S<cat>/<tag>`.
  - `quicken_helper/data_model/q_wrapper/q_transaction.py` — `is_valid` requires a non-sentinel date only; docstrings and the `to_dict` error message updated to match.
- In scope (tests): the restored `with_account=True, with_type=True` round trip; a bank round trip; account lists still classified as lists; account blocks with optional lines; a two-account whole-file emit and re-parse; a realistic full file; the writer date and tag matrices; the Merge-shaped `ExcelSplit` record through `legacy_write`; the `is_valid` and `to_dict` tests; and the intentional updates to existing tests listed under `## Test Strategy`.
- Out of scope / non-goals: item (d), the `$` line in `!Type:Invst`; the CSV Tag and Labels columns; the CSV date form; the further observations listed under `## Declined Items and Follow-ups`.
- Explicitly excluded files (not edited): `tests/gui_viewers/test_merge_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `scaling.py`, `app.py`, `convert_tab.py`, and `quicken_helper/data_model/q_wrapper/q_account.py`.

## Root Cause Analysis

- Confirmed root cause (primary): `_is_account_list` returns `not (start + 4 < len(lines) and lines[start + 4].startswith("!Type:"))`. It assumes every single account block has exactly two field lines. With the `D` line that `QAccount.qif_entry` always writes, `!Type:` is at `start + 5`, so the block is classified `"Account"`. `break_into_sections` then yields a `"Transaction"` slice that starts at `!Type:` and holds no `!Account` line, and the transaction pattern `^(!Account[^\^]+\^\r?\n!Type:[^\r\n]+\r?\n)([^!]*)` finds no group. The pattern itself accepts any number of account lines; only the classification depends on the line count.
- Secondary consequences (verified by reading): a block with one field line (`N`, `^`, `!Type:Bank`) is also misclassified; for two-account emission both `!Account` blocks are classified `"Account"`, and because `break_into_sections` builds a dict, no transaction from either account is parsed; a one-record account list followed by `!Type:Cat` at offset 4 is classified `"Transaction"`.
- Root causes of the related observations (verified by reading):
  - Dates: `QTransaction.to_dict` writes `date.isoformat()`, and `legacy_write` writes `D{d}` with no conversion.
  - Tags: `legacy_write` writes `L{cat}` and `S{sc}` and never reads `tag`.
  - Validity: `is_valid` requires a non-zero amount and a category unless splits exist; `to_dict` is the only production caller and raises `ValueError` when it returns False.
- Affected components: `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` (`_is_account_list`, `_classify_header_type`, `break_into_sections`), `quicken_helper/legacy/qif_writer.py` (`legacy_write`), `quicken_helper/data_model/q_wrapper/q_transaction.py` (`is_valid`, `to_dict`).

## Proposed Fix

### Design summary (what changes where):

- Parser: `_is_account_list` scans from `start + 1` to the first line whose stripped text is `^`. When the next line exists and is a transaction-type header, the block is a single account block (returns False, classified `"Transaction"`); otherwise it is an account list. When a line starting with `!` or the end of input is reached before any `^`, the method returns True (account list), matching the current fallback for short input. A transaction-type header is a line whose stripped, lower-cased text maps to `"Transaction"` in the existing `_SECTION_NORMALIZE` map (`!type:bank`, `cash`, `ccard`, `invst`, `oth a`, `oth l`); this test is extracted into a private helper with a docstring.
- Writer: `legacy_write` parses the record's date with the already-imported `to_date(value, False)`. When the result is a real date, it writes `D` followed by `%m/%d/%Y`; when the result is the `default_date()` sentinel, it writes the original text unchanged. `L` is written as `L{cat}/{tag}` when the tag is non-empty, `L{cat}` when only the category is non-empty, and not at all otherwise; `S` lines follow the same rule with each split's `tag`.
- Model: `is_valid` returns `self.date != _MISSING_DATE`. The `is_valid` docstring, the `to_dict` `Raises:` text, and the `ValueError` message name the date as the only requirement.

### Boundaries and invariants to preserve:

- Real account lists (multi-record, one-record at end of input, followed by `!Clear:AutoSwitch`, `!Option:AutoSwitch`-led) stay classified `"Account"`.
- The `!Option:AutoSwitch` path is unchanged: `_classify_header_type` already advances to the `!Account` line before calling `_is_account_list`.
- `QAccount.qif_entry` output and `tests/data_model/q_wrapper/test_qif_account.py` are unchanged.
- The `to_dict` contract (ISO `date` text) is unchanged; the CSV writers are untouched.
- A transaction with the sentinel date still fails `is_valid`, and `to_dict` still raises `ValueError` for it.

### Dependencies or blocked work:

- None. `to_date` and `default_date` are already imported in `qif_writer.py`.

### Implementation strategy (what changes, not sequencing):

#### Files/modules to change:

- `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`
- `quicken_helper/legacy/qif_writer.py`
- `quicken_helper/data_model/q_wrapper/q_transaction.py`

#### Functions/classes/CLI commands impacted:

- `QifFileParserEmitter._is_account_list` and one new private helper (for example `_is_transaction_type_header`).
- `legacy_write` (date, `L`, and `S` lines), with at most one private helper per concern.
- `QTransaction.is_valid` and `QTransaction.to_dict` (message and docstring only).

#### Data flow and validation changes:

- Sections: a single account block with any number of field lines before `^` followed by a transaction-type header becomes part of the `"Transaction"` section.
- Written QIF: dates are `MM/DD/YYYY`; tags appear after `/` on `L` and `S` lines.
- Validation: zero-amount and uncategorized transactions pass `is_valid` and reach the writers.

#### Error handling and logging updates:

- No new exception type and no new log call. The `to_dict` `ValueError` message changes to name the date only.

#### Rollback/feature-flag considerations (if applicable):

- No feature flag. Rollback is a revert of the pull request.

### Technical specifications (interfaces/contracts):

#### Inputs/outputs and formats:

- Parser input: QIF text; an account record holds lines `N`, `D`, `T`, `L`, `/`, `$` (the codes `_FIELD_MAP["Account"]` accepts) and ends with `^`.
- Writer output: `D<MM/DD/YYYY>` for parseable dates, `D<original text>` otherwise; `L<cat>/<tag>`, `L<cat>`, `L/<tag>`; `S<cat>/<tag>`, `S<cat>`, `S/<tag>`.

#### Required configuration keys and defaults:

- None.

#### Backward-compatibility expectations:

- Public signatures are unchanged.
- Files the repository parser already read parse as before, except that a single account block with other than two field lines is now read as a transaction block, and a one-record account list followed by `!Type:Cat` or another non-transaction `!Type:` header at offset 4 is now read as an account list.
- Quicken import compatibility [general knowledge, not verified in repository]: Quicken exports `M/D'YY` and commonly accepts `MM/DD/YYYY` on import; ISO `YYYY-MM-DD` is not a documented QIF date form. Acceptance of `L/<tag>` with an empty category by Quicken is not verified in the repository; the repository parser accepts it (verified by reading).
- QIF format description [general knowledge, not verified in repository]: Quicken exports write single account blocks that may include `D`, `L`, `/`, and `$` lines before `^`, followed by `!Type:<register type>`.

#### Performance constraints (latency/throughput/memory):

- The scan in `_is_account_list` is linear in the length of one account record; no measurable change is expected and no performance criterion is set.

## Assumptions, Constraints, Dependencies

- Assumptions: the research findings marked "verified: read" hold on the branch head; statements marked "general knowledge, not verified in repository" are not acceptance conditions.
- Constraints:
  - No new dependency.
  - No coverage exclusion, `# pragma: no cover`, `# noqa`, `# type: ignore`, or other suppression.
  - No temporary files in tests; writer tests use `io.StringIO` with `legacy_write` or the existing opener seam in `tests/legacy/test_qif_writer_legacy_write.py`; parser tests use in-memory text.
  - No edit to `tests/gui_viewers/test_merge_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `scaling.py`, `app.py`, or `convert_tab.py`.
  - Coverage thresholds from `CLAUDE.md`: 85% line and 75% branch, per modified production file and for repository totals; changed lines must not lose coverage.
  - File size: `qif_writer.py` (587 logical lines) and `qif_file_parser_emitter.py` (585) are above the 500-line guidance tier; additions stay small, with a target below the 700-line advisory tier and a hard limit of 800.
- External dependencies: none.

## Data / API / Config Impact

- User-facing or API changes: see `## Output Changes Visible to Users`.
- Data or migration considerations: none; no stored data format changes.
- Logging/telemetry updates: none.
- Compatibility notes: no CLI flag or configuration schema changes.

## Output Changes Visible to Users

- Dates in written QIF files: Convert from QIF input and Merge save now write `D01/02/2025` (`MM/DD/YYYY`) instead of `D2025-01-02`. Convert from QFX input already wrote `MM/DD/YYYY`, so both paths now write one form. A date the writer cannot parse is written unchanged.
- Tags in written QIF files: a transaction tag is written as `L<category>/<tag>` (or `L/<tag>` with no category), and a split tag as `S<category>/<tag>`. Previously tags were omitted.
- Transactions that previously failed validation are now written: a zero-amount transaction is written with `T0` and an uncategorized transaction without an `L` line, instead of failing the whole Convert run or Merge save (and, for Merge save, leaving a partially written file).
- Re-reading QIF text emitted by the model, and Quicken-style single account blocks with optional lines, now yields the transactions that follow the block.

Regression risk:

- Convert flow: QIF input is parsed by the changed classification, so a file whose account block was previously classified as a list (with its transactions skipped) now yields transactions. Written output changes in date form and tags as listed above. CSV output is unchanged. Mitigation: classification controls for real account lists, the realistic full-file test, and the unchanged existing parser tests listed under `## Test Strategy`.
- Merge flow: Merge save writes `QTransaction` objects through `to_dict` and `legacy_write`; date form and split tags change, and transactions with zero amount or no category no longer abort the save. Mitigation: the Merge-shaped `ExcelSplit` exact-text test; no GUI file changes.

## Test Strategy

- Regression tests to add (each fails before its fix and passes after, with fail-before evidence under `evidence/regression-testing/`):
  - Restored `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py::test_investment_security_survives_emit_and_reparse` in the `with_account=True, with_type=True` form; the docstring sentence about the issue #34 deviation is removed.
  - Bank round trip with a non-empty account description, cleared status, payee, memo, tag, and splits.
  - `QuickenFile.emit_transactions` with transactions in two accounts, re-parsed.
  - Parametrized classification rows for account blocks with optional lines, and controls for real account lists.
  - A realistic full file with an `!Option:AutoSwitch` account list and one register block.
  - Parametrized `legacy_write` date rows and tag rows, with a write-then-parse tag check.
  - The Merge-shaped `ExcelSplit` exact-text test.
  - `is_valid` and `to_dict` tests for zero-amount and uncategorized transactions.
  - New parser tests may go in a new `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py` to keep test files below 500 lines.
- Intentional updates to existing tests (each recorded with its reason in `evidence/other/`):
  - `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py::test_investment_security_survives_emit_and_reparse` — restored to the account-block form.
  - `tests/legacy/test_qif_to_csv_unit.py` line 157 — `D2025-01-02` becomes `D01/02/2025`; the comment is updated.
  - `tests/data_model/q_wrapper/test_qif_transaction_ordering.py::test_is_valid_reports_required_fields` — rows `{"amount": Decimal(0)}` and `{"category": ""}` expect `True`; docstring updated.
  - `tests/data_model/q_wrapper/test_qif_transaction_ordering.py::test_to_dict_rejects_invalid_transaction` — the invalid transaction is built with the sentinel date.
  - `tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_is_valid_accepts_blank_category_with_splits` — rows `blank-category-without-splits` and `zero-amount` expect `True`; docstring updated.
- Existing tests that must pass without modification: `test_qif_file_parser_emitter_sections.py::test_break_into_sections_classifies_headers`; in `test_qif_file_parser_emitter_edges.py`, `test_parse_malformed_account_group_raises_value_error`, `test_parse_unparseable_account_is_skipped`, `test_parse_empty_group_body_logs_debug`, and `test_parse_account_section_builds_accounts`; `tests/controllers/test_qif_loader_protocol.py::test_parse_qif_unified_protocol_reads_patched_stream`; the `_header()` tests in `test_qif_file_parser_emitter_transactions.py`; `tests/data_model/q_wrapper/test_qif_account.py`.
- Edge cases: block with no `^` before the next header; end of input before `^`; lower-case `!type:bank`; non-transaction `!Type:Cat` at offset 4; unparseable date text; tag without category; split tag.
- Structure: `pytest.mark.parametrize` for the classification and date matrices; Arrange-Act-Assert; exact-text assertions for writer output; fixed dates, no clock reads.
- Coverage: every new branch (record ends at `^` with and without a following transaction header, header or end of input before `^`, unparseable date fallback, tag with and without category, split tag) is exercised. Per-file figures for the three files come from the JSON report of the final QA run and are compared with this feature's `Phase 0 baseline`.
- Toolchain commands: `poetry run black --check .`; `poetry run ruff check --no-fix`; `poetry run pyright`; `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing` (with `env -u VIRTUAL_ENV` in an agent worktree). The full suite runs only at the `Phase 0 baseline` and in the final QA loop; task checks run their test selection.
- Manual validation: none required. Import by Quicken itself is not verifiable in CI and is not an acceptance condition.

## Acceptance Criteria

- [x] AC-1: The restored test `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py::test_investment_security_survives_emit_and_reparse` parses an `Invst` transaction, emits it with `emit_qif(with_account=True, with_type=True)`, re-parses the output, and asserts exactly one transaction, `reparsed[0] == first`, and an equal security. It fails before the parser fix (re-parse count 0) and passes after. Verification: fail-before and pass-after runs recorded in `evidence/regression-testing/`.
- [x] AC-2: A bank round-trip test with a non-empty account description, cleared status, payee, memo, tag, and splits, emitted with `emit_qif(with_account=True, with_type=True)` and re-parsed, asserts exactly one transaction and `reparsed[0] == first`. It fails before the parser fix and passes after. Verification: fail-before and pass-after runs in `evidence/regression-testing/`.
- [x] AC-3: A test emits transactions in two accounts with `QuickenFile.emit_transactions`, re-parses the text, and asserts that the parsed count equals the input count and that each parsed transaction carries its own account. It fails before the parser fix and passes after. Verification: fail-before and pass-after runs in `evidence/regression-testing/`.
- [x] AC-4: A parametrized `break_into_sections` test classifies the `!Account` block as `"Transaction"` for each of these account-line rows before `^` and the following header: `N,T` (control); `N,T,D`; `N,T,D<text>`; `N,T,D,L500`; `N,T,/01/02/2024,$5.25`; `N` only; lower-case `!type:bank`; types `CCard`, `Invst`, and `Oth A`. Every row except the `N,T` control fails before the parser fix; all rows pass after. Verification: fail-before and pass-after runs in `evidence/regression-testing/`.
- [x] AC-5: A parametrized test classifies each of these blocks as `"Account"`: a multi-record list whose first record has `D`, `L`, `/`, and `$` lines; a one-record list at end of input; a one-record list followed by `!Clear:AutoSwitch`; a one-record list followed by `!Type:Cat` at an offset other than 4; an `!Option:AutoSwitch`-led list; a block with no `^` before the next header; and a one-record list `N,T,^` followed by `!Type:Cat` at offset 4. The offset-4 `!Type:Cat` row fails before the parser fix and passes after; the other rows are labeled pass-before controls and pass before and after. Verification: runs in `evidence/regression-testing/`.
- [x] AC-6: A test parses a full file of `!Option:AutoSwitch`, `!Account`, two list records with `D`, `L`, and `$` lines, `!Clear:AutoSwitch`, then `!Account / NChecking / TBank / DMain / ^ / !Type:Bank` and two transactions, and asserts that both list accounts and both transactions are parsed. It fails before the parser fix and passes after. Verification: fail-before and pass-after runs in `evidence/regression-testing/`.
- [x] AC-7: The existing tests named under `## Test Strategy` as "must pass without modification" pass with no change to their files' assertions, and `quicken_helper/data_model/q_wrapper/q_account.py` is unchanged. Verification: final QA pytest run in `evidence/qa-gates/` and the scope check in `evidence/other/`.
- [x] AC-8: A parametrized `legacy_write` test writes into `io.StringIO` and asserts the date line for each row: ISO text `2025-01-02` writes `D01/02/2025`; `01/02'25` writes `D01/02/2025`; `datetime.date(2025, 1, 2)` writes `D01/02/2025`; `01/02/2025` writes `D01/02/2025`; `bad` writes `Dbad`. The ISO, `'yy`, and `date` rows fail before the writer fix and pass after. `tests/legacy/test_qif_to_csv_unit.py` asserts `D01/02/2025` in place of `D2025-01-02`. Verification: fail-before and pass-after runs, with the before and after writer text, in `evidence/regression-testing/`.
- [x] AC-9: `legacy_write` tests assert exact lines for a top-level tag with a category (`LFood/Trip`), a top-level tag without a category (`L/Trip`), and a split tag (`SFood/Trip`), and a write-then-parse test asserts that the repository parser reads the tag back on the transaction and on the split. Each fails before the writer fix and passes after. Verification: fail-before and pass-after runs in `evidence/regression-testing/`.
- [x] AC-10: `QTransaction.is_valid` returns True for a transaction with a non-sentinel date regardless of amount and category, and False for a transaction with the sentinel date. A new test asserts that `to_dict` of an uncategorized zero-amount transaction returns `category == ""` and `amount == "0"` without raising; it fails before the model fix and passes after. `to_dict` of a sentinel-date transaction raises `ValueError` whose message names the date as the requirement. The `is_valid` docstring and the `to_dict` `Raises:` text describe the date-only rule. Verification: fail-before and pass-after runs in `evidence/regression-testing/`; code review of the docstrings.
- [x] AC-11: A test builds the Merge shape (named account, `!Type:Bank`, category `""`, one `ExcelSplit` with a tag, an empty memo, and a non-empty `rationale`), calls `to_dict`, writes it with `legacy_write` into `io.StringIO`, and asserts the exact text, including `D01/02/2025`, `SFood/Trip`, and `$-5`, with no `E` line and no rationale text. It fails before the writer fixes and passes after. Verification: fail-before and pass-after runs in `evidence/regression-testing/`.
- [x] AC-12: Each intentional update to an existing test listed under `## Test Strategy` is recorded with the behavior change it reflects, and no other existing assertion is removed or weakened. Verification: record in `evidence/other/` and diff review.
- [x] AC-13: Production changes are limited to `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/legacy/qif_writer.py`, and `quicken_helper/data_model/q_wrapper/q_transaction.py`; `tests/gui_viewers/test_merge_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `scaling.py`, `app.py`, and `convert_tab.py` are unchanged. Verification: `git diff --name-only` against the pull request base, recorded in `evidence/other/`.
- [x] AC-14: The change adds no dependency (`pyproject.toml` dependency tables and `poetry.lock` unchanged), no coverage exclusion or `omit` entry, no `# pragma: no cover`, no `# noqa`, no `# type: ignore`, and no test that creates a file. Verification: diff review and a Grep of the changed files, recorded in `evidence/other/`.
- [x] AC-15: Each modified production file has at least 85% line and 75% branch coverage, the repository totals are at or above 85% line and 75% branch, and no changed line loses coverage relative to the `Phase 0 baseline`. Verification: per-file and total figures from the final QA coverage JSON in `evidence/qa-gates/`, compared with `evidence/baseline/`.
- [x] AC-16: `poetry run black --check .`, `poetry run ruff check --no-fix`, and `poetry run pyright` (0 errors) are clean, and the full test suite passes, in one pass of the final QA loop. Each modified production file has no more than 800 logical lines. Verification: final QA results in `evidence/qa-gates/`.
- [ ] AC-17: Workflow `CI` is green on the pull request head, including `CI Required Gate`. This criterion is CI-dependent and is verified and checked off by the orchestrator after the CI green gate. Verification: CI run result for the head SHA recorded in `evidence/other/`.

## Declined Items and Follow-ups

For the orchestrator to record as follow-ups; none is changed by this issue.

- Declined — item (d), the `$` line in `!Type:Invst` read as `transfer_amount`: the mapping matches the emitter (`QTransaction.emit_qif` writes `$<transfer_amount>` for a security), so the model round-trips consistently, and no repository input shows an investment split. That `$` in an investment record is the transferred amount is general knowledge, not verified in the repository. Recorded as "not changed; matches format".
- Declined — CSV Tag and Labels columns written empty (`quicken_helper/gui_viewers/csv_profiles.py` lines 48 and 76; `write_csv_quicken_windows` in `quicken_helper/legacy/qif_writer.py` line 338): populating them is a CSV-format decision in a fourth production file, outside the three-file scope.
- Follow-up — CSV date form: the CSV writers in `csv_profiles.py` write `date` verbatim (ISO from `to_dict`).
- Follow-up — `break_into_sections` returns a dict, so a section key that recurs non-consecutively keeps only its last slice; a file that interleaves another section between transaction blocks would lose the earlier blocks (needs a failing test).
- Follow-up — `[rec["category"], rec["tag"]] = value.split("/")` raises an unpacking `ValueError` for an `L` or `S` value with two `/` characters, failing the whole parse (needs a failing test).
- Follow-up — the transaction pattern body `([^!]*)` ends a group at the first `!` in any line, for example a payee containing `!` (needs a failing test).
- Follow-up — `QuickenFile.emit_qif` with the transactions flag calls `emit_section`, which passes `with_header` positionally into `with_account` and never sets `with_type`, so that output lacks `!Type:` headers.
- Follow-up — `legacy_write` does not write the `transfer_amount` key that `to_dict` emits for securities.
- Follow-up — account record codes outside `N, D, T, L, /, $` raise `ValueError` outside the `try` in `parse_account_entry`, failing the whole parse.

## Risks & Mitigations

- Reviewers may read changed assertions in existing tests as weakened tests. Mitigation: AC-12 records each intentional change with its reason and fail-before evidence; docstrings and messages are updated to match.
- New branches may be left uncovered, and the `qif_writer.py` baseline predates issue #34 test changes. Mitigation: parametrized matrices cover each branch; the file is re-measured at the `Phase 0 baseline`.
- `qif_writer.py` and `qif_file_parser_emitter.py` are above the 500-line guidance tier. Mitigation: one small helper per concern; target below the 700-line advisory tier; new tests in files below 500 lines.
- The test job runs on Windows and the static job on Linux. Mitigation: tests compare strings built with `\n` and never read files.
- Rollback: revert the pull request; no data migration is involved.

## Rollout & Follow-up

- Release: merge through a pull request to the trunk after workflow `CI` is green.
- Post-fix: open follow-up items for the entries under `## Declined Items and Follow-ups`.
- Links: issue #36 (URL in `issue.md`); source records under `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/other/`.
