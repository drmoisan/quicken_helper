# Code Review: Data Model Defects Found by Coverage Research (#34)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0034-data-model-defects-found-by-coverage-research`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 34.
**Base Branch:** `origin/main` (merge base `3d3db3fe44ab4528d6b00013d88723149f6d2a79`)
**Head Branch:** `bug/data-model-defects-34` (reviewed head `ee143fa5dec65b31f23939a01ccc68c74746ec85`, pull request #35)
**Review Type:** First review

---

## Executive Summary

The branch fixes the defects confirmed by the issue #34 research in eight production modules, deletes the unused `quicken_helper/gui_viewers/utils.py`, adds regression and contract tests, and updates the issue #32 test docstrings that described the defects. Evidence reviewed: the full diff from `3d3db3f` to `ee143fa`; every consumer of `QTransaction.to_dict` (`controllers/io_service.py`, `legacy/qif_writer.py` `write_qif`, `legacy_write`, and the CSV writers, `gui_viewers/csv_profiles.py`, `gui_viewers/convert_tab.py` `_txn_to_dict`, `gui_viewers/merge_tab.py` save path, `gui_viewers/category_popout.py` `_coerce_txn_dict`); the `splits` and `splits_exist()` uses; the parser's security path; `converters_collection.COLLECTION_CONVERTERS`; the fail-before artifacts, F5 dossier, deviation and follow-up records; the final-QA and per-file coverage artifacts; `artifacts/python/coverage.json`; and CI run 47003504499 (API, check rollup, and run log).

**What changed:**
- `q_transaction.py`: per-instance `splits` default (`_empty_splits`); `splits_exist()` is `bool(self.splits)`; `emit_category` and `emit_qif` test `splits_exist()`; the `C` line writes `self.cleared.value`; `is_valid` accepts a blank category when splits exist; `to_dict` returns the flat legacy record (`checknum`, account name, header code without `!Type:`, `*`/`R`, security name and non-zero values as text, `splits` as a list of mappings).
- `q_account.py`: `to_dict` implemented.
- `qif_file_parser_emitter.py`: `Y` maps to `name`; the record key is `security` and the value is `from_dict(QSecurity, ...)`.
- `match_excel.py`: `emit_qif_transactions` and its imports removed.
- `excel_transaction.py`: `extract_string_field_from_rows` joins in first-seen order.
- `core_util.py`: dead `dict[K, V]` branch and `_coerce_mapping_like` removed; `from_dict` error message names the source type or the first non-string key.
- `helpers.py`: `filter_by_payee` called once per query.
- `category_popout.py`: unconditional import; guard, pragma, and its test removed.
- `gui_viewers/utils.py`: deleted (no importer).

**Top 3 risks:**
1. The legacy writers ignore the `tag` key of the flat record and of each split mapping, so tags are not written by the Convert QIF/CSV output or the Merge save. The behavior predates the branch, but the branch makes these paths reachable for parsed files (before the fix, `to_dict` raised `NotImplementedError` for any transaction with a named account).
2. A parsed transaction without a category and without splits still fails `is_valid()`, so one such transaction makes `to_dict()` raise and fails the whole Convert run or Merge save. Only the zero-amount case is recorded as a follow-up.
3. The parser now raises `ValueError` for an investment transaction whose `I`, `Q`, `O`, or `$` value cannot be converted (before the fix the security data was discarded without error). This matches the existing handling of the `T` amount and is asserted by a test, but it is a behavior change for imperfect input files.

**PR readiness recommendation:** **Ready** — no blocking finding; CI is green at the reviewed head. The items below are follow-ups and records housekeeping.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `quicken_helper/legacy/qif_writer.py` (unchanged) | `legacy_write`, `write_csv_*` | The flat record carries `tag` (top level) and `tag` in each split mapping (`QSplit.to_dict`, `ExcelSplit.to_dict`), but no writer reads `tag`. A tagged category `Food/Trip` parsed from QIF is written back as `LFood`. Not introduced by this branch: the pre-branch record also held `tag` separately. | Record a follow-up (for example in `.dev/potential/2026-12-03-qif-account-block-round-trip.md`) to write `L<category>/<tag>` and `S<category>/<tag>` from the record, with a regression test through `legacy_write`. | Data fidelity of the Convert and Merge outputs; the branch makes these outputs reachable for parsed files. | `qif_writer.py` lines 529-582; `q_transaction.py` `to_dict` key list |
| Minor | `quicken_helper/data_model/q_wrapper/q_transaction.py` | `is_valid`, `to_dict` | A transaction with no `L` line and no splits fails `is_valid()`; `to_dict()` then raises `ValueError`, and `convert_tab._txn_to_dict` and `merge_tab` save do not catch it per record, so one uncategorized transaction fails the whole run. Unchanged rule; the branch relaxes it only for split transactions (N2). `follow-ups.2026-12-03T00-22.md` records the zero-amount case only. | Add the uncategorized case to the follow-up entry. | Bank QIF exports commonly contain uncategorized transactions. | `convert_tab.py` lines 299, 322, 326; `merge_tab.py` line 556 |
| Info | `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | `_parse_transaction_entry` lines 534-543 | With F3 the security data reaches `from_dict(QSecurity, ...)`, so a non-numeric or empty `I`/`Q`/`O`/`$` value now raises `ValueError("Error constructing ISecurity ...")`. Before the fix the data was discarded (`fail-before.F3`: `DID NOT RAISE`). `to_decimal` accepts thousands separators and parentheses, so common formats still parse. | None required; AC-9 asserts this behavior. Consider noting it in the release notes of the pull request. | Fail-fast is the repository error-handling policy. | `test_parse_malformed_security_value_raises`; `converters_scalar.to_decimal` |
| Info | `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py` | writer test | The writer contract test uses `QSplit`. The Merge save path assigns `ExcelSplit` objects to the bank transaction, whose `to_dict` adds `memo`, `tag`, and `rationale` keys (always present, possibly empty). The writer reads `category`, `memo`, and `amount` only and skips an empty memo, so the output is correct by reading, but no test covers this shape. | Optional: add a `legacy_write` test with an `ExcelSplit`-bearing transaction after `apply_excel_splits`. | Covers the main Merge output shape directly. | `excel_split.py` lines 23-31; `merge_tab.py` lines 544-556 |
| Info | `.dev/active/0034-data-model-defects-found-by-coverage-research/spec.md` | AC-9 | The criterion text was reworded and checked by the orchestrator. The original clause prescribed a deviation record and an unchecked criterion. The engineering handling (deviation record, transaction-only round trip under the input header, tracked potential entry) is sound and the excluded defect is outside F3; the rewording departs from the clause and from the text-preservation rule of acceptance-criteria tracking. | Reconcile the record: restore the original text and leave it unchecked with a pointer to the deviation, or state the amendment in the pull request description. | Traceability of criteria changes. | `git show 3ee6922:<spec>` line 263; `deviation.F3-round-trip.2026-12-03T00-02.md` |
| Info | `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/qa-gates/ci-run.2026-12-03T00-29.md`, `spec.md` | working tree | The CI evidence and the AC-26 check-off are uncommitted. | Commit them with these review records and confirm CI on the resulting head. | CI-dependent check-off protocol. | `git status` at review start |
| Info | `quicken_helper/gui_viewers/merge_tab.py` (unchanged) | `_txn_to_dict` lines 286-293 | Before F1, a default `QTransaction` returned the shared one-element sentinel from `getattr(t, "splits", None)`, so the Merge display showed a phantom zero split; with the per-instance empty list it shows none. Positive side effect, recorded for traceability. | None. | Confirms consumer behavior after the default change. | Reviewer read |

No Blocker, Major, or Warning finding. No covered file in the branch diff is at or above 700 logical lines (largest: `qif_file_parser_emitter.py` 585).

---

## Implementation Audit

### Python implementation audit (if applicable)

#### What changed well

- F1: the default factory returns a new typed list per instance; `splits_exist()`, `emit_category`, `emit_qif`, and `to_dict` all route through one predicate. Every `.splits` read in production was checked: `__eq__`, `__hash__`, `__lt__` sort the list (an empty list now compares equal to another empty list, as intended); `apply_excel_splits` assigns a new list; `merge_tab` display reads `e.splits or []`. No caller depended on the sentinel's identity (reviewer Grep for `_MISSING_SPLITS`: 0 matches).
- F2/N3 contract against consumers: `legacy_write` reads `type` (now `Bank`, giving `!Type:Bank` instead of a dict repr), `account` (name), `checknum`, `cleared` (`*`/`R`, written verbatim on the `C` line), `security`, `quantity`, `price`, `commission`, and `splits` as mappings with `category`, `memo`, `amount`. The CSV writers and `csv_profiles.py` read `account` and `checknum` as text. `io_service._normalize_txn`, `convert_tab._txn_to_dict`, and `category_popout._coerce_txn_dict` copy the mapping, and `match_excel.extract_qif_categories` reads `splits` as mappings. Every consumer key is supplied as text or as a list of mappings; no consumer reads `action_chk`.
- N2: `is_valid` now accepts the state that `apply_excel_splits(clear_top_category=True)` produces, which is the Merge save input; this removes a `ValueError` on that path.
- F3: one map key and one record key; `security_exists()` (identity against the sentinel) becomes True for a parsed security, which `to_dict` and `emit_qif` rely on.
- F7: the removed `dict` branch was unreachable because `COLLECTION_CONVERTERS` registers `dict` and is checked first (reviewer read of `converters_collection.py` line 240).
- F6: `_string_keyed_mapping_error` is called only when `_is_mapping_of_str_any` is False, so for a mapping a non-string key exists and `next(...)` cannot raise `StopIteration`.
- D2: the import is unconditional; `mex` remains a module attribute, so the existing `monkeypatch` seam is unchanged.

#### Typing and API notes

- `emit_qif_transactions` is a public removal; the reviewer found no caller under `quicken_helper/` or `tests/` other than the absence test. The commit message and spec state the removal.
- `to_dict` keeps its return type `dict[str, RecursiveDictStr]`; the value forms change (nested dicts become text). All in-repo consumers were checked above.

#### Error handling and logging

- `from_dict` raises `TypeError` with a specific message for both rejected source shapes. The parser logs and re-raises `ValueError` with the cause chained.

---

## Test Quality Audit

The new tests assert exact values, exact emitted lines, recorded stub calls, and raised exception types and messages. None asserts a corrected defect as expected behavior: the issue #32 characterization assertions (default security after parse, nested `type` and `cleared` dicts, `action_chk` key, `NotImplementedError` from `QAccount.to_dict`) are replaced with assertions of the corrected behavior.

### Reviewed test and QA artifacts

- `tests/data_model/q_wrapper/test_qif_transaction_regressions.py` (117 lines) — F1 emission and identity, N1 parametrized cleared lines, N2 validity matrix.
- `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py` (209 lines) — flat record equality, splits mappings, cleared forms, security keys, `legacy_write` into `io.StringIO`.
- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` (202 lines) — F3 parse, emit and re-parse, malformed value.
- `tests/controllers/test_match_excel_workflows.py` (291 lines) — F1 merge flow with `build_transaction_no_splits`; F4 absence.
- `tests/gui_viewers/test_helpers.py` (413 lines) — `CountingPayeeFilter` through `monkeypatch`.
- `evidence/regression-testing/fail-before.*` — F1, F2, F3, F4, F6, F8, N1, N2 each record `EXIT_CODE: 1` with the expected failure type on the pre-fix tree; `fail-before-exception.F5.*` records the seed-dependent pass with a fixed-seed probe.
- `evidence/qa-gates/final-qc-python-static.2026-12-03T00-18.md`, `final-qc-pytest.2026-12-03T00-18.md`, `coverage-per-file.2026-12-03T00-19.md`, `scope-check.2026-12-03T00-21.md`, `ci-run.2026-12-03T00-29.md`.

### Quality assessment prompts

- **Determinism:** in-memory inputs; F5 and F11 remove hash-seed and host-display dependence.
- **Isolation:** patches through `monkeypatch`; no shared mutable state.
- **Speed:** 857 tests in 7.53 s in CI.
- **Diagnostics:** collected-violation lists compared with `[]`; `pytest.raises(..., match=...)`.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | No credentials or tokens in the diff. |
| No unsafe subprocess or command construction | ✅ PASS | No subprocess use added. |
| Input validation at boundaries | ✅ PASS | Parser security values now validated through `from_dict`; `from_dict` rejects non-mapping sources with `TypeError`. |
| Error handling remains explicit | ✅ PASS | No broad handler added; the parser handler logs and re-raises with the cause. |
| Configuration / path handling is safe | ✅ PASS | `pyproject.toml`, `poetry.lock`, and `config/file-size-baseline.json` unchanged; no coverage `omit` or `exclude`. |
| CI workflow change | N/A | `.github/` unchanged. |
| Documentation accuracy and tone | ✅ PASS | Docstrings describe the corrected behavior; records are factual and neutral. |

---

## Research Log

No external research was required. The reviewer read every in-repo consumer of `to_dict` and every production read of `.splits`, confirmed `COLLECTION_CONVERTERS` registers `dict`, cross-read the totals and per-file summaries of `artifacts/python/coverage.json`, re-counted logical lines of every changed Python file, scanned the added lines for suppression and temporary-file tokens, and confirmed the PR head, check rollup, and CI log lines with `gh`.

---

## Verdict

The defect fixes are correct against their consumers, each is backed by a regression test with fail-before evidence (F5 by the permitted dossier), every modified production file is above 85% line and 75% branch, no suppression, pragma, or exclusion is added, and CI is green at `ee143fa5dec65b31f23939a01ccc68c74746ec85`. No blocking finding. Two Minor follow-ups (tag output, uncategorized transactions) concern pre-existing behavior on paths the branch makes reachable and should be recorded before the next change to the writers.
