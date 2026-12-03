# Code Review: QIF Account Block Round Trip (#36)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0036-qif-account-block-round-trip`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 36.
**Base Branch:** `origin/main` (merge base `d0be7ed8473c065208ff5795942e2c86ed9441bf`)
**Head Branch:** `bug/qif-account-block-round-trip-36` (reviewed head `9d6cfc3a92fa8878b700dfdf607995e42bdcbc68`, pull request #37)
**Review Type:** First review

---

## Executive Summary

The branch replaces the fixed-offset account-list heuristic in `QifFileParserEmitter._is_account_list` with a scan to the first `^` and a transaction-type header test, normalizes dates and writes tags in `legacy_write`, and reduces `QTransaction.is_valid` to the date-only rule. Evidence reviewed: the full diff from `d0be7ed` to `9d6cfc3`; `_classify_header_type`, `break_into_sections`, `_normalize_group_0`, and `_split_on_caret` in the parser; `to_date` and `default_date` in `utilities/converters_scalar.py`; every production caller of `is_valid` and `to_dict` (`q_transaction.to_dict`, `controllers/io_service._normalize_txn`, `legacy/qif_writer.write_qif`, `q_file.to_dict`, and the GUI paths named in the issue #34 review); every producer of a `tag` key; the fail-before, pass-after, writer-text, scope, intentional-update, follow-up, and AC-verification records; `artifacts/python/coverage.json`; CI run 47013836003 (API, check rollup, run log); and a reviewer probe of 25 edge inputs run in memory against the branch head.

**What changed:**
- `qif_file_parser_emitter.py`: `_is_transaction_type_header` (stripped, lower-cased lookup in `_SECTION_NORMALIZE` equal to `"Transaction"`); `_is_account_list` scans from `start + 1`, returns False only when the line after the first `^` is a transaction-type header, and returns True when a `!` line or the end of input comes first.
- `qif_writer.py`: `_qif_date_text` (`to_date(value, False)`; sentinel result writes `str(value)`; otherwise `%m/%d/%Y`); `_category_tag_text` (`<cat>/<tag>`, `/<tag>`, `<cat>`, or empty); `legacy_write` uses them for `D`, `L`, and `S` lines.
- `q_transaction.py`: `is_valid` returns `self.date != _MISSING_DATE`; docstring, `Raises:` text, and `ValueError` message updated.

**Top 3 risks:**
1. `_qif_date_text` inherits every reading rule of `to_date`, including the Excel-serial fallback for digit-only text and an unguarded `OverflowError` for an out-of-range serial. The docstring promise that unparseable text is written unchanged does not hold for those inputs. No repository flow produces them.
2. Inputs that the base silently mis-parsed now parse differently: a single account block of any length before a transaction header now yields its transactions (intended), and an account block with an empty record (`!Account`, `^`, `!Type:Bank`) now raises `ValueError` for the whole parse.
3. Convert and Merge output changes visibly (date form, tags, and previously rejected zero-amount or uncategorized transactions now written). The spec lists these under `## Output Changes Visible to Users`; Quicken's acceptance of the forms is labeled general knowledge and is not verified.

**PR readiness recommendation:** **Ready** — no blocking finding; CI is green at the reviewed head. The items below are follow-ups and records housekeeping.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `quicken_helper/legacy/qif_writer.py` | `_qif_date_text` (lines 489-508) | The helper calls `to_date(value, False)`, which reads digit-only text as an Excel serial: `"2"` is written `D01/02/1900`, `"45567"` is written `D10/02/2024`, and `"99999999"` raises `OverflowError: date value out of range` from `_from_excel_serial` (not caught by `should_raise=False`). The docstring states that text that cannot be parsed is written unchanged "so that no input is lost". A literal `1900-01-01` equals the sentinel and is written as given (ISO) rather than `01/01/1900`. Ambiguous input follows `to_date`: `13/01/2025` is read as day-month and written `01/13/2025`; `02/03/2025` is read as month-day; `1/2/25` is read with the Python `%y` pivot (2025). | Record a follow-up: either guard the serial fallback for the writer (for example accept only `str` and `date` inputs and catch `OverflowError`) or narrow the docstring to "text that `to_date` does not recognize". Add a row for a digit-only string. | Data fidelity of written QIF; the documented contract of a new helper. Not reachable from the current flows: `to_dict` writes ISO text and the QFX path writes `MM/DD/YYYY`. | Reviewer probe (`legacy_write(None, None, StringIO, {"date": ..., "amount": "1"})` at the head); `converters_scalar.py` lines 356-391 |
| Info | `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | `_is_account_list` (lines 234-274) | Edge behavior checked by probe: blank lines and surrounding whitespace inside the record are tolerated; CRLF input parses; `!Option:AutoSwitch` lists, multi-record lists, one-record lists before `!Clear:AutoSwitch`, `!Type:Cat`, `!Type:Memorized`, or end of input stay account lists; a multi-account export (`AutoSwitch` list, then `!Account` + `!Type:Bank` block, then `!Account` + `!Type:CCard` block) yields 2 accounts and 2 transactions in one collapsed `"Transaction"` section. Two residual cases: (a) a blank line between `^` and `!Type:Bank` keeps the account-list classification (1 account, 0 transactions), unchanged from the base; (b) an empty record `!Account`, `^`, `!Type:Bank` is now classified as a transaction block, and `_normalize_group_0` raises `ValueError("Expected !Account and !Type separated by ^. Malformed QIF?")` for the whole parse, where the base returned zero transactions without error. A header with leading whitespace (` !Type:Bank`) is not detected by `_get_header_indices`, which tests `startswith("!")` without stripping (pre-existing). | Optional follow-up: skip blank lines after `^` when looking for the header, and decide whether an empty account record should be skipped or reported. | Fail-fast on degenerate input is consistent with the error-handling policy; none of these shapes is produced by the repository emitter. | Reviewer probe; `qif_file_parser_emitter.py` lines 276-278 and 459-472 |
| Info | `tests/data_model/q_wrapper/test_qif_transaction_regressions.py` | `test_is_valid_accepts_blank_category_with_splits` | After the intentional update the test asserts the date-only rule (rows for no splits and zero amount now expect True), but the name still describes the issue #34 split rule. The ids `blank-category-without-splits` and `zero-amount` remain accurate. | Optional rename (for example `test_is_valid_depends_only_on_date`) in a later change; the docstring already states the new rule. | Readability; not a weakened assertion. | Diff lines 91-110 |
| Info | `.dev/active/0036-qif-account-block-round-trip/spec.md`, `evidence/qa-gates/ci-run.2026-12-03T01-44.md`, `evidence/other/ac-verification.2026-12-03T01-39.md` | working tree and records | The CI evidence and the AC-17 check-off are uncommitted; the AC-verification artifact still lists AC-17 as `PENDING CI`; the AC-17 verification clause names `evidence/other/`, while the CI record is in `evidence/qa-gates/` (a canonical location). | Commit the CI evidence, the check-off, and these review records, and confirm CI on the resulting head. | CI-dependent check-off protocol. | `git status` and `git diff -- spec.md` at review start |

No Blocker, Major, or Warning finding. No covered file in the branch diff is at or above 700 logical lines (largest: `qif_file_parser_emitter.py` 634, `qif_writer.py` 631).

---

## Implementation Audit

### Python implementation audit (if applicable)

#### What changed well

- `_is_account_list` decides on structure, not line count. The only exits are the first `^` (single block only when a transaction-type header follows directly) and a `!` line or end of input before any `^` (account list, matching the base fallback for short input). The header test strips and lower-cases, so `!type:bank` and trailing spaces are accepted. `_classify_header_type` still advances past `!Option:AutoSwitch` before calling it, and `break_into_sections` still collapses consecutive equal keys, so a file of several `!Account` + `!Type:` blocks forms one `"Transaction"` section and a following list is unaffected. The one-record list before `!Type:Cat` at offset 4, which the base misread as a transaction block, is now an account list.
- `is_valid` consumers: the only production caller is `QTransaction.to_dict`. The reviewer Grep for `is_valid(` under `quicken_helper/` finds the protocol declaration, a commented-out method in `excel_transaction.py`, and `to_dict`. No `to_dict` consumer (`io_service._normalize_txn`, `write_qif`, `write_csv`, `q_file.to_dict`, the Convert and Merge paths) catches `ValueError` to filter records; the old rule only aborted the whole run. The relaxation therefore removes aborts and filters nothing that a consumer depended on. The CSV writers now receive zero-amount and uncategorized records and write them with an empty category, which matches the spec's stated output change.
- Tag forms: `_category_tag_text` writes `L[Savings]/Trip` for a bracketed transfer category with a tag (probe), `L/Trip` with no category, and no line when both are empty or `None`. Every producer of a `tag` key (`QTransaction.to_dict`, `QSplit.to_dict`, `ExcelSplit.to_dict`) stores the tag separately from the category, because the parser splits `L` and `S` values at `/`; a doubled `/<tag>` suffix does not arise from in-repository records. The write-then-parse test confirms the parser reads both tags back.
- The `D` line keeps the existing `if d:` guard, so an empty or missing date writes no line, as before. `date` and `datetime` objects and ISO datetime text are normalized (probe).

#### Typing and API notes

- Public signatures are unchanged. The `to_dict` contract (ISO `date` text) is unchanged; only the writer converts.
- `_qif_date_text` and `_category_tag_text` take `Any`, documented in their docstrings as the legacy record value type.

#### Error handling and logging

- No handler, exception type, or log call added. The `ValueError` message of `to_dict` names the date requirement. See the Minor finding for the `OverflowError` path inherited from `to_date`.

---

## Test Quality Audit

The new tests assert exact classification keys and slice starts, exact date and tag lines, exact Merge-shaped text, transaction equality after re-parse, and parsed tags. Labeled pass-before controls are present for each classification and writer matrix, and the fail-before records show each regression row failing with `AssertionError` before its fix.

Intentional test updates: the reviewer compared the base and head of the four updated files. The changes are limited to the rows and arrangements listed in `intentional-test-updates.2026-12-03T01-38.md`: two `is_valid` rows in each matrix move from False to True, `test_to_dict_rejects_invalid_transaction` uses the sentinel date (still asserting `ValueError`), the CSV unit test asserts `D01/02/2025`, and the restored round trip gains `reparsed[0] == first`. The sentinel-date rows still expect False. No unrelated assertion is removed or loosened.

### Reviewed test and QA artifacts

- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py` (298 lines, 21 tests) — round trips, classification rows and controls, realistic file.
- `tests/legacy/test_qif_writer_dates_tags.py` (162 lines, 10 tests) — date matrix, tag rows, write-then-parse, Merge-shaped `ExcelSplit` exact text.
- Updated: `test_qif_file_parser_emitter_transactions.py` (203), `test_qif_transaction_ordering.py` (270), `test_qif_transaction_regressions.py` (130), `test_qif_to_csv_unit.py` (412).
- `evidence/regression-testing/fail-before.parser-ac1.*`, `fail-before.parser.*` (13 failed, 8 controls passed), `fail-before.is-valid.*`, `fail-before.writer.*` (8 failed, 2 controls passed; CSV unit test 1 failed), with matching `pass-after.*` records and the before and after writer text.
- `evidence/qa-gates/final-qc-python-static.2026-12-03T01-35.md`, `final-qc-pytest.2026-12-03T01-35.md`, `coverage-per-file.2026-12-03T01-36.md`, `ci-run.2026-12-03T01-44.md`; `evidence/other/scope-check.2026-12-03T01-37.md`.

### Quality assessment prompts

- **Determinism:** in-memory text and fixed dates; no clock, randomness, or file access.
- **Isolation:** no shared state; no patching needed.
- **Speed:** 889 tests in 10.75 s in CI.
- **Diagnostics:** messages include the input lines; exact-text comparison for writer output.
- **Location:** both new files mirror their production modules under `tests/`; neither is colocated with production code.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | No credentials or tokens in the diff. |
| No unsafe subprocess or command construction | ✅ PASS | No subprocess use added. |
| Input validation at boundaries | ✅ PASS | Header recognition is case- and whitespace-insensitive; unparseable date text falls back to the original text (with the digit-only exception in the Minor finding). |
| Error handling remains explicit | ✅ PASS | No broad handler added; `to_dict` keeps its `ValueError`. |
| Configuration / path handling is safe | ✅ PASS | `pyproject.toml`, `poetry.lock`, and `config/file-size-baseline.json` unchanged; no coverage `omit` or `exclude`; added-line scan finds no `noqa`, `type: ignore`, `pyright:`, or `pragma`. |
| CI workflow change | N/A | `.github/` unchanged. |
| Documentation accuracy and tone | ✅ PASS | Statements about what Quicken exports or accepts are labeled "general knowledge, not verified in repository" in the spec (Backward-compatibility expectations, item (d)) and are not acceptance conditions; the tests assert only repository behavior. Records are factual and neutral. |

---

## Research Log

No external research was required. The reviewer read the parser's sectioning path and `to_date`, Grep-searched every `is_valid(`, `.to_dict(`, and `"tag"` occurrence under `quicken_helper/`, cross-read totals and per-file summaries of `artifacts/python/coverage.json`, re-counted logical lines of every changed Python file, scanned the added lines for suppression and temporary-file tokens, ran an in-memory probe of parser and writer edge inputs against the head (scratch script, not committed), and confirmed the PR head, check rollup, and CI log lines with `gh`.

---

## Verdict

The structural classification is correct for the shapes the repository emits and for the Quicken-style shapes named in the spec, real account lists remain lists, and every consumer of `is_valid` and `to_dict` was checked against the relaxed rule. Each fix is backed by regression tests with fail-before evidence, every modified production file is above 85% line and 75% branch with all added lines covered, no suppression, pragma, or exclusion is added, and CI is green at `9d6cfc3a92fa8878b700dfdf607995e42bdcbc68`. No blocking finding. One Minor follow-up concerns the digit-only and out-of-range inputs of the new date helper.
