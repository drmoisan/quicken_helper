# Research: QIF Account-Block Round Trip (Issue #36)

- Issue: #36
- Branch: `bug/qif-account-block-round-trip-36`
- Research stamp: `2026-12-03T00-50` (supplied by the orchestrator; the researcher has no clock)
- Inputs read: `.dev/active/0036-qif-account-block-round-trip/issue.md`; from `.dev/active/0034-data-model-defects-found-by-coverage-research/`: `evidence/other/deviation.F3-round-trip.2026-12-03T00-02.md`, `evidence/other/follow-ups.2026-12-03T00-22.md`, `evidence/other/ac9-amendment-record.2026-12-03T00-39.md`, `code-review.2026-12-03T00-34.md`, `evidence/qa-gates/coverage-per-file.2026-12-03T00-19.md`, `evidence/baseline/pytest-coverage-baseline.2026-12-02T23-45.md`, `spec.md`, and the issue #34 research; the current production and test code on this branch.

Marking convention: **[verified: read]** means confirmed by reading the cited code or evidence; **[needs failing test]** means the conclusion is derived from reading and must be confirmed by a fail-before run; **[general knowledge, not verified in repository]** marks statements about the QIF format or Quicken behavior that no repository file proves.

## Summary

- Primary defect: `QifFileParserEmitter._is_account_list` decides between "account list" and "single account block followed by transactions" by testing only the line at offset `start + 4`. Any account block that is not exactly `N`, `T`, and `^` (three lines) is misclassified. `QAccount.qif_entry(with_header=True)` always writes a fourth line (`D<description>`), so every block emitted by `QTransaction.emit_qif(with_account=True, with_type=True)` and by `QuickenFile.emit_transactions` is classified as an account list, and its transactions are never parsed.
- Recommended fix: make `_is_account_list` structural (scan to the `^` that ends the first account record, then test whether the next line is a transaction-type `!Type:` header). Leave the emitter unchanged.
- Related observations: fix (a) ISO dates in the legacy QIF writer, (b) tags dropped by the legacy QIF writer, (c) the over-strict `is_valid` rule, and add (e) the Merge-shaped `ExcelSplit` writer test in this change; decline (d) the `$` mapping inside `!Type:Invst`.
- Expected production-file count: 3 (`quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/legacy/qif_writer.py`, `quicken_helper/data_model/q_wrapper/q_transaction.py`). No GUI file and no file named in the do-not-edit list is touched.

## 1. Primary Defect

### 1.1 Code path [verified: read]

- `QTransaction.emit_qif` (`quicken_helper/data_model/q_wrapper/q_transaction.py` lines 187-249) builds `parts` starting with `self.account.qif_entry(with_header=True)` when `with_account` is True (line 192) and `self.type.code` when `with_type` is True (line 193), then joins non-empty parts with `\n` (lines 244-249).
- `QAccount.qif_entry` (`quicken_helper/data_model/q_wrapper/q_account.py` lines 38-41) returns `!Account\nN<name>\nT<type>\nD<description>\n^` with the header. The `D` line is written unconditionally, including `D` with an empty description.
- `QuickenFile.emit_transactions` (`quicken_helper/data_model/q_wrapper/q_file.py` lines 146-163) calls `emit_qif(with_account=True, with_type=True)` for the first transaction of each account, so whole-file transaction emission produces the same block shape.
- `QifFileParserEmitter._parse` (`qif_file_parser_emitter.py` lines 568-581) calls `break_into_sections`, then parses the `"Transaction"` section with `parse_transactions`.
- `break_into_sections` (lines 258-280) takes every line starting with `!` as a header (`_get_header_indices`, lines 227-229), classifies each with `_classify_header_type` (lines 231-256), collapses consecutive equal keys (lines 271-274), and returns a dict of slices (line 280).
- `_classify_header_type` returns `"skip"` for `!Clear:AutoSwitch` (line 242), moves to the next line for `!Option:AutoSwitch` (lines 245-249), and for `!Account` returns `"Account"` when `_is_account_list` is True and `"Transaction"` otherwise (lines 252-253).
- `_is_account_list` (lines 218-225): `return not (start + 4 < len(lines) and lines[start + 4].startswith("!Type:"))`.
- `parse_transactions` (lines 555-566) joins the Transaction section and extracts groups with the pattern compiled in `parse` (lines 59-62): `^(!Account[^\^]+\^\r?\n!Type:[^\r\n]+\r?\n)([^!]*)`. The pattern itself accepts any number of account lines before `^`; only the classification step depends on the line count.

### 1.2 Why the emitted text is not parsed back [verified: read; consistent with the issue #34 probe]

Emitted text from the deviation record: `!Account / NBrokerage / TInvst / D / ^ / !Type:Invst / D1/2'24 / YACME / ...`.

1. Header indices are 0 (`!Account`) and 5 (`!Type:Invst`).
2. For index 0, `lines[4]` is `^`, not `!Type:`, so `_is_account_list` returns True and the block is classified `"Account"`.
3. Index 5 is classified `"Transaction"` through `_SECTION_NORMALIZE`.
4. The sections are `{"Account": lines[0:5], "Transaction": lines[5:]}`. The Transaction section starts at `!Type:Invst` and holds no `!Account` line, so the pattern finds no group and `parse_transactions` returns `[]`. The account block is parsed into `qf.accounts` instead.

The same input without the `D` line puts `!Type:` at `start + 4`, which is why `_header()` in `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` (line 25, three account lines) parses.

Secondary consequence for multi-account emission [verified: read; needs failing test]: for `QuickenFile.emit_transactions` with two accounts, the second `!Account` is also classified `"Account"`. The pairs are Account, Transaction, Account, Transaction; because `break_into_sections` builds a dict (line 280), the later slice of each key overwrites the earlier one, and the surviving Transaction slice again starts at `!Type:`, so no transaction from either account is parsed.

The same misclassification affects a block with fewer lines: `!Account / NX / ^ / !Type:Bank` puts `!Type:` at `start + 3`, so it is also read as an account list [verified: read].

### 1.3 QIF account-block format

Repository evidence (no `.qif` file exists in the repository; all evidence is in-memory test text and code) [verified: read]:

- The parser's account field map (`_FIELD_MAP["Account"]`, lines 99-106) accepts `N` (name), `D` (description), `T` (type), `L` (credit limit), `/` (statement balance date), `$` (statement balance amount). Any other code raises `ValueError("Unknown field code ...")` in `parse_account_entry` (lines 294-297), outside the `try`, so such a file fails the whole parse.
- Account-list text in tests: `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py` lines 143-155 (`!Account`, `N`, `T`, `D`, `L`, `$`, `^`, `!Option:AutoSwitch`, `N`, `/`, `^`) and lines 98-101 (`!Option:AutoSwitch`, `!Account`, `Nx`, `^`); `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py` lines 155-158 (multi-entry list whose first entry has a `D` line); `tests/controllers/test_qif_loader_protocol.py` line 264.
- Single account block followed by `!Type:` in tests: `_header()` in `test_qif_file_parser_emitter_transactions.py` line 25 (`N`, `T`, `^`); `test_qif_file_parser_emitter_edges.py` lines 108, 119, 136-137 (blank lines, `N`+`L`, `N`+`T`).
- The legacy writer emits `!Account / N / T / ^` (`quicken_helper/legacy/qif_writer.py` lines 501-506), which fits the current offset rule only because it writes exactly two field lines.
- No repository file shows `B`, `X`, or `R` lines in an account record.

General description of the format [general knowledge, not verified in repository]:

- An account record holds `N` (name), `T` (type: `Bank`, `Cash`, `CCard`, `Invst`, `Oth A`, `Oth L`), and optionally `D` (description), `L` (credit limit), `/` (statement balance date), and `$` (statement balance), and ends with `^`. Published descriptions of the format do not consistently list `B`, `X`, or `R` for account records; whether a Quicken release writes them is unknown here.
- A full Quicken export writes the account list between `!Option:AutoSwitch` and `!Clear:AutoSwitch`, with several records under one `!Account` header. Each register then follows as a single `!Account` block (one record, `^`) immediately followed by `!Type:<register type>` and that account's transactions. Quicken commonly includes the `D` line, and may include `L`, `/`, and `$`, in these single-account blocks; that is the case the current offset rule mis-reads.

### 1.4 Candidate approaches

Selected: structural heuristic in `_is_account_list` only.

- Scan from `start + 1` to the first line whose stripped text is `^`. If the next line exists and is a transaction-type header, the block is a single account block (`"Transaction"`); otherwise it is an account list. If a line starting with `!` or the end of input is reached before any `^`, return True (account list), which matches the current fallback for short input.
- Define "transaction-type header" through the existing `_SECTION_NORMALIZE` map: the stripped, lower-cased line maps to `"Transaction"` (`!type:bank`, `cash`, `ccard`, `invst`, `oth a`, `oth l`). This is case-insensitive like `_classify_header_type`, and it stops a one-record account list followed directly by `!Type:Cat` or `!Type:Tag` from being taken as a transaction block. It loses nothing: today a block classified `"Transaction"` before an unrecognized `!Type:` header yields no transaction anyway, because that header opens its own `"Unknown"` section and the pattern then has no `!Type:` line in the Transaction slice.
- Works for the `!Option:AutoSwitch` path unchanged, because `_classify_header_type` already advances `start` to the `!Account` line before calling `_is_account_list`.
- Keep the method small; extract the header test into a private helper (for example `_is_transaction_type_header`) with a docstring, per `.claude/rules/self-explanatory-code-commenting.md`.

Rejected alternatives:

- Emitter only (omit the `D` line when the description is empty in `QAccount.qif_entry`): fixes the repository's own output for empty descriptions only; a non-empty description, and Quicken exports carrying `D`, `L`, `/`, or `$`, would still be misclassified; it also changes `tests/data_model/q_wrapper/test_qif_account.py` lines 81-82.
- Both: the emitter change adds no correctness once the heuristic is structural, and removes the `D`-line coverage the round-trip test provides.

### 1.5 Regression tests

New tests [needs failing test for each item marked FB]:

- FB: round trip through the account block. Parse `_header("Brokerage", "Invst") + "D01/02/2024\nT-30\nYACME\nI10\nQ3\nO1\n^\n"`, emit the parsed transaction with `emit_qif(with_account=True, with_type=True)`, re-parse; assert one transaction, `reparsed[0] == first`, and the security equal. Restore `test_investment_security_survives_emit_and_reparse` (`test_qif_file_parser_emitter_transactions.py` lines 122-149) to this form and remove the docstring sentence about the issue #34 deviation. Fail-before is already observed: `fail-before.F3.2026-12-03T00-00.md` records re-parse count 0 for the `with_account=True` form.
- FB: bank round trip with a non-empty account description, cleared status, payee, memo, tag, and splits through `emit_qif(with_account=True, with_type=True)`; assert `reparsed[0] == first`.
- FB: `QuickenFile.emit_transactions` with transactions in two accounts, re-parsed; assert each transaction carries its own account and the count equals the input.
- FB (rows with optional lines): parametrized `break_into_sections` cases that must classify the `!Account` block as `"Transaction"`: account lines `N,T,D`; `N,T,D<text>`; `N,T,D,L500`; `N,T,/01/02/2024,$5.25`; `N` only; lower-case `!type:bank`; types `CCard`, `Invst`, `Oth A`. The current rule passes only the three-line case, so every listed row except the plain `N,T` control fails before the fix.
- Pass-before controls (real account lists stay lists): multi-record list whose first record has `D`, `L`, `/`, `$`; one-record list at end of input; one-record list followed by `!Clear:AutoSwitch`; one-record list followed by `!Type:Cat`; `!Option:AutoSwitch`-led list; a block with no `^` before the next header. The `!Type:Cat` row passes before only when it is not at offset 4; include one at offset 4 (record `N,T,^` then `!Type:Cat`), which fails before (currently classified `"Transaction"`) and is a defect the selected rule also fixes.
- FB: a realistic full file: `!Option:AutoSwitch`, `!Account`, two list records with `D`/`L`/`$`, `!Clear:AutoSwitch`, then `!Account / NChecking / TBank / DMain / ^ / !Type:Bank` and two transactions. Assert the account list and both transactions are parsed.

Existing tests that depend on the current heuristic, and their disposition after the selected fix [verified: read, traced by hand]:

| Test | Current result | After fix |
|---|---|---|
| `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py::test_break_into_sections_classifies_headers` (`option-autoswitch-resolved-by-next-line`) | Account | Unchanged (no `^` follow-up line) |
| `test_qif_file_parser_emitter_edges.py::test_parse_malformed_account_group_raises_value_error` | Transaction, raises | Unchanged (`^` then `!Type:Bank`) |
| `test_qif_file_parser_emitter_edges.py::test_parse_unparseable_account_is_skipped` | Transaction | Unchanged |
| `test_qif_file_parser_emitter_edges.py::test_parse_empty_group_body_logs_debug` | Transaction ×2 | Unchanged |
| `test_qif_file_parser_emitter_edges.py::test_parse_account_section_builds_accounts` | Account | Unchanged (`^` then `NSavings`) |
| `tests/controllers/test_qif_loader_protocol.py::test_parse_qif_unified_protocol_reads_patched_stream` | Account | Unchanged |
| `test_qif_file_parser_emitter_transactions.py` tests using `_header()` | Transaction | Unchanged |
| `test_qif_file_parser_emitter_transactions.py::test_investment_security_survives_emit_and_reparse` | Passes in its reduced form | Update to the `with_account=True, with_type=True` form (intentional) |
| `tests/data_model/q_wrapper/test_qif_account.py` (`qif_entry` expectations) | Pass | Unchanged (emitter unchanged) |
| `tests/data_model/qif_parsers_emitters/test_qif_file_emit_transactions.py` | Stubs only | Unchanged |

## 2. Related Observations

### 2a. ISO dates in the legacy QIF writer — confirm and fix

Facts [verified: read]:

- `QTransaction.to_dict` writes `"date": self.date.isoformat()` (`q_transaction.py` line 282). Issue #34 kept this form unchanged (`.dev/active/0034-.../spec.md` line 169).
- `legacy_write` prints the value verbatim: `d = r.get("date", ""); if d: fp.write(f"D{d}\n")` (`qif_writer.py` lines 517-519). The writer has no date conversion, and the issue #34 scope check confirms `qif_writer.py` was not changed by that issue (`scope-check.2026-12-03T00-21.md` line 43). A dataclass record passed through `asdict` (`qif_writer.py` line 447) carries a `date` object, which also prints in ISO form.
- The legacy record contract uses `mm/dd/YYYY` text: `quicken_helper/legacy/qfx_to_txns.py` line 35 (`"date": date,  # "mm/dd/YYYY"`, produced by `_to_date` line 24 with `%m/%d/%Y`), and every writer test record in `tests/legacy/test_qif_writer.py`, `test_qif_writer_extra.py`, and `test_qif_writer_legacy_write.py` uses `01/02/2025`-style text. One test pins the verbatim ISO behavior: `tests/legacy/test_qif_to_csv_unit.py` line 157 (`assert "D2025-01-02" in text  # dates are written as strings directly`).
- The legacy dict-producing QIF parser no longer exists in the package; `quicken_helper/controllers/qif_loader.py` lines 64-65 keep only a commented reference (`open_and_parse_qif`). Its historical date form cannot be read on this branch; the orchestrator can confirm it with `git log -S "open_and_parse_qif"`. Before issue #34, `QTransaction.to_dict` raised `NotImplementedError` for any transaction with a named account (code review, finding 1), so the Convert QIF path from a parsed QIF file failed before writing, and only QFX input reached the writer (with `mm/dd/YYYY`).
- `QTransaction.emit_qif` writes `D<m>/<d>'<yy>` (`q_transaction.py` line 194).
- The repository parser accepts `m/d'yy` and `mm/dd/YYYY` (tests at `test_qif_file_parser_emitter_transactions.py` line 39 and `test_qif_file_parser_emitter_edges.py` line 108; the deviation record shows `1/2'24` parses). `to_date` (`quicken_helper/utilities/converters_scalar.py` lines 314-323) also accepts ISO.

What Convert and Merge write today [verified: read]: Convert (QIF input, QIF output) loads through `convert_tab._txn_to_dict` → `to_dict` (`convert_tab.py` lines 299, 322, 326) and writes through `io_service.write_qif` → `legacy_write`, giving `D2025-01-02`. Merge save passes `QTransaction` objects to `io_service.write_qif` (`merge_tab.py` line 556) → `write_qif` calls `to_dict` (`qif_writer.py` line 444) → `D2025-01-02`. Convert from QFX writes `D01/02/2025`. The same tool therefore writes two date forms depending on input.

Whether Quicken's QIF import accepts ISO dates is [general knowledge, not verified in repository]: Quicken exports `M/D'YY` for years from 2000 and commonly accepts `MM/DD/YYYY` and `MM/DD'YY` on import; ISO `YYYY-MM-DD` is not a documented QIF date form and is not reliably read.

Recommendation: normalize in `legacy_write`, the QIF-specific boundary. Parse the record's date with the already-imported `to_date(value, False)`; when it returns a real date, write `D` + `%m/%d/%Y`; when it returns the `default_date()` sentinel (unparseable text), write the original text unchanged. Rationale: one change covers dict, `to_dict`, and dataclass records; output matches the QFX path and the existing writer test records byte-for-byte; the four-digit year is unambiguous; the CSV writers and the `to_dict` contract (asserted by `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py` line 82, `test_qif_transaction_ordering.py` line 248, and `tests/controllers/test_io_service_errors.py` line 102) are untouched. Rejected: changing `to_dict` to `mm/dd/YYYY` (changes CSV output and three tests, and leaves ISO dict records and dataclass `date` objects unconverted); writing `m/d'yy` in the writer (would change every existing writer assertion, and `'yy` loses the century).

Tests: [needs failing test] parametrized `legacy_write` rows: ISO text → `D01/02/2025`; `01/02'25` → `D01/02/2025`; `datetime.date(2025, 1, 2)` → `D01/02/2025`; `01/02/2025` → unchanged; `bad` → `Dbad`. Update `tests/legacy/test_qif_to_csv_unit.py` line 157 to `D01/02/2025` and its comment (intentional behavior change).

CSV date form is outside this item (the CSV writers in `quicken_helper/gui_viewers/csv_profiles.py` write `date` verbatim); record as a follow-up.

### 2b. Tags dropped by the legacy writers — confirm and fix (QIF writer)

Facts [verified: read]:

- `to_dict` writes `tag` when non-empty (`q_transaction.py` lines 289-296); `QSplit.to_dict` writes `tag` when non-empty (`q_split.py` lines 80-81); `ExcelSplit.to_dict` always writes `tag` (`excel_split.py` lines 25-31).
- `legacy_write` writes `L{cat}` only (lines 529-531) and `S{sc}` only (lines 574-576); no code reads `tag`. No writer test record carries a `tag` key (Grep of `tests/` for `"tag"`).
- The model's own emitter writes `L<category>/<tag>` (`QTransaction.emit_category`, lines 175-185) and `S<category>/<tag>` (`QSplit.emit_qif`, lines 30-33). The parser splits `L` and `S` values on `/` into category and tag (`qif_file_parser_emitter.py` lines 494-495 and 510-513), so `L/Trip` parses to category `""` and tag `Trip`.
- Merge clears the top-level category but not the tag (`apply_excel_splits`, `quicken_helper/controllers/match_excel.py` lines 510-511).

Recommendation: in `legacy_write`, write `L{cat}/{tag}` when the tag is non-empty, `L{cat}` when only the category is non-empty, and nothing otherwise; apply the same rule to `S` lines with each split's `tag`. This mirrors `emit_category` and `QSplit.emit_qif`. Acceptance of `L/<tag>` with an empty category by Quicken is [general knowledge, not verified in repository]; the repository parser accepts it [verified: read].

Tests [needs failing test]: `legacy_write` with top-level tag and category (`LFood/Trip`), tag without category (`L/Trip`), split tag (`SFood/Trip`), and a write-then-parse check that the tag survives.

Declined part: the CSV Tag and Labels columns (`csv_profiles.py` lines 48 and 76, and the legacy `write_csv_quicken_windows` line 338 in `qif_writer.py`) are written empty. Populating them is a CSV-format decision in a fourth production file; record as a follow-up.

### 2c. `is_valid` rejects zero-amount and uncategorized transactions — confirm and fix

Facts [verified: read]:

- `is_valid` (`q_transaction.py` lines 74-90) requires a non-sentinel date, a non-zero amount, and a category unless splits exist. It is declared in `ITransaction` (`quicken_helper/data_model/interfaces/i_transaction.py` line 40, no docstring). The only production caller is `QTransaction.to_dict` (line 277), which raises `ValueError` when it is False (Grep of `quicken_helper/` for `is_valid`).
- `to_dict` consumers that therefore fail on one such transaction: `convert_tab._txn_to_dict` at load (lines 299, 322, 326; the whole Convert run fails into the handler at line 442); `io_service._normalize_txn` for CSV (lines 71-74, before the `try`, so `ValueError` propagates); legacy `write_qif` (line 444) for Merge save and Convert QIF, wrapped as `OSError` by `io_service.write_qif` (lines 111-113). Because `write_qif` opens the output before iterating (lines 430-457), a failure mid-list leaves a partially written file.
- The parser accepts uncategorized transactions: repository fixtures without an `L` line parse (`test_qif_file_parser_emitter_transactions.py` lines 69, 181-184; `test_qif_file_parser_emitter_edges.py` line 108). A zero amount appears in a writer test record (`tests/legacy/test_qif_writer.py` line 113, `"0.00"` for an `Invst` record); no parser fixture has `T0`.
- `legacy_write` handles both cases without special treatment: no `L` line for an empty category, `T0` for a zero amount (lines 520-531).
- Zero-amount and uncategorized transactions are common in real exports (memo-only entries, voided checks, investment share transfers without a cash amount, bank downloads not yet categorized) [general knowledge, not verified in repository].

Recommendation (minimal correct rule): `is_valid` returns `self.date != _MISSING_DATE`. A transaction without a `D` line is malformed QIF and stays rejected; amount and category are data, not validity. Update the `is_valid` docstring, the `to_dict` `Raises:` text, and the `ValueError` message ("Must have values for at least date, category, and amount") to name the date only.

Existing tests to update (intentional behavior change) [verified: read]:

- `tests/data_model/q_wrapper/test_qif_transaction_ordering.py::test_is_valid_reports_required_fields` rows `{"amount": Decimal(0)}` and `{"category": ""}` → `True`; docstring.
- `tests/data_model/q_wrapper/test_qif_transaction_ordering.py::test_to_dict_rejects_invalid_transaction` (lines 263-269) → build the invalid transaction with the sentinel date.
- `tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_is_valid_accepts_blank_category_with_splits` rows `blank-category-without-splits` and `zero-amount` → `True`; docstring.

New test [needs failing test]: `to_dict` of an uncategorized zero-amount transaction returns `category == ""` and `amount == "0"` without raising.

### 2d. `$` inside `!Type:Invst` read as `transfer_amount` — decline

Facts [verified: read]: `_parse_transaction_entry` checks the transaction map, then the security map when the header is `!Type:Invst`, then the split map (lines 492-517). `$` is in `SecurityTransaction` (line 147) and in `Split` (line 152), so in an investment record it always maps to `transfer_amount`. `QTransaction.emit_qif` writes `$<transfer_amount>` for a security (lines 220-224), so the model round-trips consistently.

Reason to decline: in the QIF format, `$` in an investment record is the amount transferred, and investment records do not carry split lines [general knowledge, not verified in repository]. The current mapping matches that and the emitter; no input in the repository or in the issue shows an investment split. An investment record that did contain `S` lines would raise `Error constructing ISplit` (split without amount), which is fail-fast. Record as "not changed; matches format".

### 2e. Merge-shaped `ExcelSplit` record through `legacy_write` — add the test

Facts [verified: read]: Merge assigns Excel splits to bank transactions and clears the top category (`apply_excel_splits`, `match_excel.py` lines 499-511), then writes `QTransaction` objects (`merge_tab.py` lines 544-556). `ExcelSplit.to_dict` always carries `memo`, `tag`, and `rationale` (`excel_split.py` lines 23-31); `ExcelSplit.emit_qif` raises `NotImplementedError` (line 34), which is unreachable on this path because the writer uses `to_dict`. The only writer contract test uses `QSplit` (`test_qif_transaction_to_dict.py` lines 178-209).

Recommendation: add a test that builds the Merge shape (named account, `!Type:Bank`, category `""`, one `ExcelSplit` with a tag, an empty memo, and a non-empty `rationale`), calls `to_dict`, writes it with `legacy_write` into `io.StringIO`, and asserts the exact text, including `D01/02/2025`, `SFood/Trip`, `$-5`, no `E` line, and no rationale text. With the tag in the fixture, the test fails before items 2a and 2b and passes after [needs failing test]. No production change.

### Other observations recorded for follow-up (not in the issue list)

- `break_into_sections` returns a dict, so a section key that recurs non-consecutively keeps only its last slice (line 280). With the selected fix, emitted multi-account text is all `"Transaction"` and unaffected; a real export that interleaves another section between transaction blocks would lose the earlier blocks [verified: read; needs failing test; ordering of real exports is general knowledge].
- `[rec["category"], rec["tag"]] = value.split("/")` (line 495, and line 511 for splits) raises an unpacking `ValueError` for a value with two `/` characters, failing the whole parse [verified: read; needs failing test].
- The pattern body `([^!]*)` (line 60) ends a transaction group at the first `!` in any line, for example a payee containing `!` [verified: read; needs failing test].
- `QuickenFile.emit_qif` with the transactions flag calls `emit_section`, which passes `with_header` positionally into `with_account` and never sets `with_type` (`q_file.py` lines 136-144, 181-184), so that output lacks `!Type:` headers [verified: read].
- `legacy_write` does not write the `transfer_amount` key that `to_dict` emits for securities (`qif_writer.py` lines 554-569) [verified: read].
- Account record codes outside `N, D, T, L, /, $` raise in both the list and the block path (section 1.3).

## 3. Constraints

### 3.1 Per-file coverage of files a fix would touch

Thresholds: 85% line and 75% branch per modified production file (`CLAUDE.md`).

| File | Line | Branch | Source | Logical lines |
|---|---|---|---|---|
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | 264/269 = 98.14% | 102/112 = 91.07% | `coverage-per-file.2026-12-03T00-19.md` (issue #34 final) | 585 |
| `quicken_helper/data_model/q_wrapper/q_transaction.py` | 115/115 = 100.00% | 56/56 = 100.00% | same | 339 |
| `quicken_helper/legacy/qif_writer.py` (flagged) | 224/228 = 98.25% | 98/102 = 96.08% | `pytest-coverage-baseline.2026-12-02T23-45.md` line 97 (issue #34 Phase 0); the file was not changed by issue #34 (`scope-check.2026-12-03T00-21.md` line 43), and it is not listed in the final per-file table or `final-qc-pytest.2026-12-03T00-18.md` | 587 |

- No touched file is below threshold. No touched file is at or above 700 logical lines; `qif_writer.py` and `qif_file_parser_emitter.py` are above the 500-line guidance tier, and each change adds roughly 10 to 25 lines, staying below 700. The `qif_writer.py` figure should be re-measured at this feature's `Phase 0 baseline`, because it predates the issue #34 test changes.
- Line counts are from the Read tool (the file ends at the stated line); the review also records 585 for the parser.

### 3.2 Other constraints [verified: read]

- No new dependency: `to_date` and `default_date` are already imported in `qif_writer.py` (lines 35-36).
- No temporary files: writer tests use `io.StringIO` with `legacy_write`, or the existing opener seam in `tests/legacy/test_qif_writer_legacy_write.py`; parser tests use in-memory text.
- Do-not-edit list: none of `tests/gui_viewers/test_merge_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `scaling.py`, `app.py`, or `convert_tab.py` needs a change. Every fix lies below the GUI in the parser, the writer, or the model.
- Direct-mode batch budget: three distinct production Python files is the maximum per session and worktree; the recommended scope uses exactly three, so a fourth production file (for example `csv_profiles.py`) would require the large route.

## 4. Scope Recommendation

| Item | Decision | Production file |
|---|---|---|
| Primary: structural `_is_account_list` | Fix | `qif_file_parser_emitter.py` |
| 2a: QIF date form in `legacy_write` | Fix | `qif_writer.py` |
| 2b: tags in `legacy_write` (`L`, `S`) | Fix | `qif_writer.py` |
| 2b: CSV Tag/Labels columns | Decline; follow-up | (`csv_profiles.py`) |
| 2c: `is_valid` requires date only | Fix | `q_transaction.py` |
| 2d: `$` in `!Type:Invst` | Decline (matches format and emitter) | none |
| 2e: Merge-shaped `ExcelSplit` writer test | Add test | none |
| CSV date form; observations in "Other observations" | Follow-up | none |

Expected production-file count: 3. Suggested phases: parser classification and round-trip tests; writer date and tag with the Merge-shaped test; `is_valid` rule and test updates.

## Numeric Derivation Evidence

No numeric count, enumeration, or population is proposed as the text of a `spec.md` acceptance criterion. The production-file count in section 4 is a planning estimate; if the spec adopts it, the record below supports it.

- Complete Family: production files changed by the recommended fixes.
- Exhaustive Search Scope: `quicken_helper/` (all production Python); every recommended item in section 4.
- Inclusion Rules: a file that holds a symbol whose behavior the recommended fixes change.
- Exclusion Rules: test files; files of declined or follow-up items; files only read by the fixes.
- Primary Search Strategy or Query Expression: item-to-file mapping from the code reads in sections 1 and 2 (primary → `_is_account_list`; 2a and 2b → `legacy_write`; 2c → `is_valid` and the `to_dict` message).
- Primary Member Set: `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/legacy/qif_writer.py`, `quicken_helper/data_model/q_wrapper/q_transaction.py`.
- Primary Count: 3.
- Cross-check Search Strategy or Query Expression: Grep of `quicken_helper/` for `def (_is_account_list|legacy_write|is_valid)\(`, keeping only executable definitions (excluding the commented `excel_transaction.py` line 55 and the protocol stub in `i_transaction.py` line 40, which has no body or docstring to change).
- Cross-check Member Set: `qif_file_parser_emitter.py` (line 218), `qif_writer.py` (line 489), `q_transaction.py` (line 74).
- Cross-check Count: 3.
- Member-set Comparison: identical sets.

## Testing Implications

- Test locations mirror production: parser tests under `tests/data_model/qif_parsers_emitters/` (extend `test_qif_file_parser_emitter_sections.py`, 288 lines, and `test_qif_file_parser_emitter_transactions.py`, 202 lines, or add a new `test_qif_file_parser_emitter_account_blocks.py` to keep files well below 500); writer tests under `tests/legacy/` (`test_qif_writer_legacy_write.py`, 243 lines); model tests under `tests/data_model/q_wrapper/`.
- Use `pytest.mark.parametrize` for the classification matrix and the date matrix; Arrange-Act-Assert; exact-text assertions for writer output.
- Fail-before evidence per fix: run the new tests on the pre-fix tree. Items with recorded expectations: the round trip (re-parse count 0), the optional-line classification rows, the `!Type:Cat` at offset 4 row, the ISO date row, the tag rows, the Merge-shaped test, and the `is_valid` rows.
- Task checks run the selection; the full suite runs only at the `Phase 0 baseline` and in the final QA loop through `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` (with `env -u VIRTUAL_ENV` in an agent worktree).

## Automation Feasibility

Fully automatable. Every fix and test works on in-memory text, model objects, and `io.StringIO`; no GUI interaction, external file, or manual Quicken import is required. Acceptance by Quicken itself of `MM/DD/YYYY` dates and `L/<tag>` lines is not verifiable in CI and is stated as general knowledge; it is not an acceptance condition.

## Pre-Mortem

- Review checklists: a reviewer can flag changed assertions in existing tests as weakened tests. Mitigation: the plan names each changed test (section 2c list, `tests/legacy/test_qif_to_csv_unit.py` line 157, `test_investment_security_survives_emit_and_reparse`) with the intentional behavior change and its fail-before evidence, and updates the `is_valid` docstring, `to_dict` `Raises:` text, and error message so code and docs agree; new helpers carry docstrings and the new loop carries an intent comment.
- Coverage: new branches (record ends at `^` with and without a following transaction header, header or end of input before `^`, unparseable date fallback, tag with and without category, split tag) could be left uncovered, and the `qif_writer.py` baseline predates issue #34 test changes. Mitigation: the parametrized matrices cover every branch; per-file line and branch figures for the three files come from the JSON report of the single final gate run and are compared with this feature's `Phase 0 baseline`.
- Mirror parity: not applicable; the change touches no file under `.claude/`, `.agents/`, `.codex/`, `.github/`, or a bundle, and no fact stated by the execution-environment brief.
- File size: `qif_writer.py` (587) and `qif_file_parser_emitter.py` (585) are above the 500-line guidance tier. Mitigation: keep additions small (one helper each), confirm both stay below 700 logical lines, and place new tests in files below 500 lines.
- Test isolation: tests must create no files; the writer's `write_qif` opens a path. Mitigation: use `legacy_write` with `io.StringIO`, or the existing opener seam in `test_qif_writer_legacy_write.py`; no module state is mutated; one `pytest -n auto` run per gate.
- CI-only behavior: the test job runs on Windows and the static job on Linux. Mitigation: tests compare strings built with `\n` and never read files or platform line endings, so `newline` translation cannot apply; date assertions use fixed dates, not the clock.
- Evidence: fail-before artifacts can be missing for test-only or pass-before rows. Mitigation: each fix has a fail-before run under `evidence/regression-testing/`; the pass-before control rows (real account lists) are labeled as controls, and the Merge-shaped test includes a tag so it has a genuine fail-before; the date and tag fixes record the before and after writer text.
