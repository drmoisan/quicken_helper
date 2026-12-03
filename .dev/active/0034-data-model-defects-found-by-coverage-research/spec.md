# data-model-defects (Spec)

- **Issue:** #34
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-02
- **Status:** Ready for planning
- **Version:** 1.0
- **Work Mode:** full-bug (acceptance criteria source: this file only)
- **Authoritative research:** `.dev/active/0034-data-model-defects-found-by-coverage-research/research/2026-12-02T23-15-data-model-defects-research.md`

## Context

- Summary: the coverage research for issue #32 read the uncovered branches of the data model, controllers, and utilities and reported defects F1 to F10 (`issue.md`). The issue #34 research confirmed F1 to F6 by reading, found two further defects on the same paths (N1, N2) and one serialization key mismatch (N3), and resolved the minor items F7, F8, F11, D1, and D2. Issue #32 added tests only; several of its test files carry "known defect" docstrings and deliberately avoid the defective paths.
- Item numbering follows the research `## Numbering Note`: the issue's F9 is F11 here; the issue's F10 is split into D1 (delete `quicken_helper/gui_viewers/utils.py`) and D2 (`# pragma: no cover` in `category_popout.py`); F9-eq is the dataclass `ExcelTransaction.__eq__` observation; N1 to N4 are new.
- Observed environment: Windows desktop application (Tk GUI), Python 3.13; CI runs static checks on Linux and tests on Windows.
- Customer impact and severity:
  - F2 is high severity. Every parsed QIF transaction carries a non-default `QAccount`, so `QTransaction.to_dict` raises `NotImplementedError` on three GUI flows: the Convert tab QIF input path, the Merge tab "Apply and Save" path, and the category popout. These flows fail for any parsed QIF transaction today (verified by reading; to be confirmed by the regression tests).
  - F1 is medium severity. A transaction without explicit splits emits `L--Split--` and a sentinel split block; in the Merge flow a single-row Excel match clears the bank category and attaches a zero-amount split with an empty category.
  - F3 discards investment security data at parse time. N1 writes an unparseable `C` line. N2 would make Merge save fail once F2 is fixed.
  - F4, F5, F6, F7, F8, F11, D1, D2 are low severity (no caller, nondeterminism, wrong exception type, dead code, quadratic filter, host-dependent test, unused module, coverage pragma).
- First observed: 2026-12-02, issue #32 coverage research, on `main` at the issue #32 merge.

## Repro & Evidence

Expected behavior per item (observable contract; each item's regression test asserts it):

- F1: a `QTransaction` built without `splits` emits its category line (`L<category>`) and no `S`, `E`, or `$` split lines; two default instances do not share one `splits` list object.
- F2: `QTransaction.to_dict` returns the flat legacy record defined under `### Technical specifications` for a transaction with a named account; `splits` is a list of mappings.
- F3: investment security fields (`Y`, `I`, `Q`, `O`, `$` in `!Type:Invst`) are stored on `QTransaction.security` as a `QSecurity` and survive parse, emit, and re-parse.
- F4: `emit_qif_transactions` is removed from `quicken_helper/controllers/match_excel.py`.
- F5: the joined value of `extract_string_field_from_rows` lists distinct values in first-seen row order.
- F6: `from_dict` raises `TypeError` with a correct message for a non-mapping source and for a mapping with a non-string key.
- N1: `emit_qif` writes `C*` for a cleared transaction and `CR` for a reconciled one.
- N2: `is_valid` accepts a transaction whose category is blank when its splits exist.

Current reproductions (from the research; each is confirmed by a failing test before the fix):

- F1: `QTransaction(date=date(2025, 1, 2), amount=Decimal("-1"), category="Food").emit_qif().split("\n")` contains `L--Split--` and an `S` line. `QTransaction().splits is QTransaction().splits` is True.
- F1 (merge flow): a `MatchSession` pairing a bank `QTransaction(category="Food", splits=[])` with the output of `build_transaction_no_splits(...)`, then `apply_excel_splits(session, clear_top_category=True)`, clears the bank category and attaches one split with category `""` and amount `0`.
- F2: `QTransaction(account=QAccount(name="Checking", type="Bank"), type=QifHeader(code="!Type:Bank"), date=date(2025, 1, 2), amount=Decimal("-5"), category="Food", splits=[]).to_dict()` raises `NotImplementedError`.
- F3: `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` `test_parse_investment_transaction_accepts_security_fields` asserts the defective result `txn.security == QTransaction().security`.
- F5: rows with payees `"Zeta"`, `"Alpha"`, `"Mid"`, `"Alpha"` join in hash-seed-dependent order.
- F6: `from_dict(QSplit, ["Food"])` raises `AttributeError` (from `src.keys()`) instead of `TypeError`.
- N1: a `QTransaction` with `cleared=EnumClearedStatus.CLEARED` emits `CEnumClearedStatus.CLEARED`.
- N2: a `QTransaction` with `category=""` and one `QSplit` reports `is_valid() is False`.

## Scope & Non-Goals

- In scope (one change, planned in phases as the research recommends: data model emission and serialization; parser; controller and utility cleanup; GUI-adjacent cleanup and test isolation): F1, F2, F3, F4, F5, F6, N1, N2, N3, F7, F8, F11, D1, D2, and the update of the "known defect" docstrings and avoidance notes in the issue #32 test files.
- Out of scope / non-goals:
  - F9-eq (dataclass-generated `ExcelTransaction.__eq__`): declined; see `## Declined Items and Follow-ups`.
  - N4 (ISO dates in QIF output written by the legacy writer): declined; follow-up.
  - Zero-amount transactions rejected by `is_valid`: declined; follow-up.
  - The known parser limit that a `$` line inside `!Type:Invst` is always read as `transfer_amount` is not changed.
- Explicitly excluded files: `tests/gui_viewers/test_merge_tab.py` (file-size baseline entry; must not be edited), `quicken_helper/gui_viewers/scaling.py`, `quicken_helper/gui_viewers/app.py`, `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `quicken_helper/legacy/qif_writer.py`, `quicken_helper/controllers/io_service.py`, `quicken_helper/gui_viewers/csv_profiles.py`, `quicken_helper/data_model/q_wrapper/q_file.py`, and `config/file-size-baseline.json`.
- Constraints carried from the delegation: no new dependency, no coverage exclusion or `# pragma: no cover`, no `# noqa` or `# type: ignore` suppression, no temporary files in tests.

## Root Cause Analysis

All causes below are verified by reading (research `## Research Question 1 and 2` and `## Research Question 3`); each is confirmed by a failing regression test before its fix.

- F1: `_MISSING_SPLITS` in `q_transaction.py` is a module-level non-empty list returned by the `splits` default factory to every instance. `splits_exist()` checks identity correctly, but `emit_category` and `emit_qif` test truthiness. `build_transaction_no_splits` in `excel_transaction.py` never sets `splits`, and `apply_excel_splits` in `match_excel.py` tests `if not excel_splits`, so the sentinel passes and is copied onto the bank transaction.
- F2: `QTransaction.to_dict` calls `to_dict()` on every `IToDict` field that differs from its default; `QAccount.to_dict` raises `NotImplementedError`, and the parser always sets a named account. Once the raise is removed, `type`, `cleared`, and `security` serialize as nested dicts that the legacy writers print verbatim, and `splits` serializes as `str(list)`, which the writers iterate character by character.
- F3: the parser builds `from_dict(QTag, security_data)` (no matching fields, so an empty `QTag`) and stores it under `rec["_security"]`, a key `from_dict(QTransaction, rec)` ignores.
- F4: `emit_qif_transactions` calls `emit_qif(out)`, which binds the stream to `with_account` and discards the returned string; the function has no production caller.
- F5: `extract_string_field_from_rows` joins a `set`; string hash order is randomized per process.
- F6: the `TypeError` message in `core_util.from_dict` calls `src.keys()` on a source that may not be a mapping.
- N1: `emit_qif` formats `self.cleared` directly; `EnumClearedStatus` defines no `__str__` or `__format__`, so the enum name is written.
- N2: `is_valid` requires a non-empty category, while `apply_excel_splits(..., clear_top_category=True)` clears the category of every transaction that receives splits.
- N3: `to_dict` emits the check number under `action_chk`; every consumer reads `checknum`.
- F7: in `core_util.convert_value`, step 3 handles every target whose origin is `dict` because `converters_collection.py` registers `dict: _to_dict`, so the step 4 `dict[K, V]` branch and its only callee `_coerce_mapping_like` are unreachable.
- F8: `apply_multi_payee_filters.run_filter` in `helpers.py` calls `mod.filter_by_payee(...)` once per element inside a comprehension.
- F11: `tests/gui_viewers/test_app.py` `test_app_init_builds_tabs` constructs `App`, which calls `detect_system_font_scale()` and, on Windows, the real DPI API.
- D1: `quicken_helper/gui_viewers/utils.py` has no importer in production or tests and duplicates `csv_profiles.py` and `helpers.py`.
- D2: `category_popout.py` wraps the `match_excel` import in `try/except Exception` with `# pragma: no cover`; `match_excel` has no optional dependency.

## Proposed Fix

### Design summary (what changes where):

- `quicken_helper/data_model/q_wrapper/q_transaction.py` (F1, F2, N1, N2, N3): replace the shared sentinel with a typed per-instance empty-list factory; route `emit_category` and `emit_qif` through `splits_exist()`; write `self.cleared.value` on the `C` line; accept a blank category when splits exist in `is_valid`; redefine `to_dict` as the flat legacy record.
- `quicken_helper/data_model/q_wrapper/q_account.py` (F2): implement `QAccount.to_dict`.
- `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` (F3): map `Y` to `name` in the security field map and store `from_dict(QSecurity, security_data)` under `rec["security"]`.
- `quicken_helper/controllers/match_excel.py` (F4): remove `emit_qif_transactions` and the imports it alone used.
- `quicken_helper/data_model/excel/excel_transaction.py` (F5): collect distinct values in first-seen order.
- `quicken_helper/utilities/core_util.py` (F6, F7): correct the `TypeError` message construction; delete the unreachable `dict[K, V]` branch, `_coerce_mapping_like`, and the imports only they used.
- `quicken_helper/gui_viewers/helpers.py` (F8): call `mod.filter_by_payee` once per query.
- `quicken_helper/gui_viewers/category_popout.py` (D2): import `match_excel` directly and remove the `mex is None` guard and the pragma.
- `quicken_helper/gui_viewers/utils.py` (D1): delete.
- `tests/gui_viewers/test_app.py` (F11, test only): replace the DPI seam through `monkeypatch`.

The research numeric derivation (`## Numeric Derivation Evidence`, Claim 1) enumerates the production files above through two strategies (per-item fix text and per-file coverage table) and compares the member sets; this spec relies on that enumeration and on the named list above, not on a bare count.

### Boundaries and invariants to preserve:

- `QTransaction` equality, hashing, and ordering semantics are unchanged except that `QTransaction() == QTransaction(splits=[])` becomes True (both compare an empty split tuple). `bank_txns.index(b)` and `excel_txns.index(e)` in `merge_tab.py` behave as before.
- `splits_exist()` keeps returning `(False, False, True)` for default, explicit empty, and explicit non-empty splits (`test_splits_exist_distinguishes_explicit_splits`).
- `security_exists()` keeps its identity check against `_MISSING_SECURITY`.
- `is_valid()` remains False for a transaction with a blank category and no splits, for the missing date, and for a zero amount.
- `EnumClearedStatus.to_dict`, `QifHeader.to_dict`, `QSplit.to_dict`, `QSecurity.to_dict`, and `ExcelSplit.to_dict` are unchanged.
- The emitted QIF codes and line order of `emit_qif` are unchanged except for the corrected `L`, split, and `C` lines.
- The module attribute `mex` remains on `category_popout`, so `monkeypatch.setattr(cp, "mex", ...)` in tests keeps working.

### Dependencies or blocked work:

- F3's round-trip test depends on N1 (re-parseable `C` line) and its serialization on the F2 contract.
- F2's stream-level writer test depends on F1 (no sentinel split) and N2 (split transactions with a blank category are valid).
- No external dependency and no blocked work.

### Implementation strategy (what changes, not sequencing):

#### Files/modules to change:

- Modified production files: `quicken_helper/data_model/q_wrapper/q_transaction.py`, `quicken_helper/data_model/q_wrapper/q_account.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/controllers/match_excel.py`, `quicken_helper/data_model/excel/excel_transaction.py`, `quicken_helper/utilities/core_util.py`, `quicken_helper/gui_viewers/helpers.py`, `quicken_helper/gui_viewers/category_popout.py`.
- Deleted production file: `quicken_helper/gui_viewers/utils.py` (through `git rm`).
- Test files to update (dispositions from the research):
  - `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`: `test_to_dict_with_default_account_serializes_fields` (`type` becomes `"Bank"`, `action_chk` becomes `checknum`, `cleared` becomes `"*"`, `security` dict becomes `security` and `price` keys); docstring.
  - `tests/data_model/q_wrapper/test_qif_value_object_ordering.py`: replace `test_qaccount_to_dict_raises_not_implemented` with a serialization test; docstring.
  - `tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py`: docstring.
  - `tests/data_model/q_wrapper/test_qif_transaction.py`: the comment that avoids the `C` line; assert `C*`.
  - `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py`: replace the characterization assertion in `test_parse_investment_transaction_accepts_security_fields`.
  - `tests/controllers/test_io_service_errors.py`: docstring.
  - `tests/controllers/test_match_excel_workflows.py`: delete `test_emit_qif_transactions_dispatch`, `test_emit_qif_transactions_rejects_object_without_emitter`, the stubs `OutEmitter`, `TextEmitter`, `SilentObject`, and the docstring reference.
  - `tests/data_model/excel/test_excel_transaction.py`: docstring.
  - `tests/utilities/test_core_util_convert_value.py`: `test_from_dict_rejects_non_string_keys` `match=` text if the message changes; docstring.
  - `tests/gui_viewers/test_category_popout.py`: delete `test_compute_category_sets_without_excel_module`.
  - `tests/gui_viewers/test_app.py`: F11 seam.
- New test file (proposed): `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py` for the F2 contract and the stream-level writer test. Basenames must be unique across `tests/` because `tests/` has no `__init__.py`.

#### Functions/classes/CLI commands impacted:

- `QTransaction.splits` default, `QTransaction.splits_exist`, `QTransaction.is_valid`, `QTransaction.emit_category`, `QTransaction.emit_qif`, `QTransaction.to_dict`; module constant `_MISSING_SPLITS` (removed).
- `QAccount.to_dict`.
- `_FIELD_MAP["SecurityTransaction"]` and `_parse_transaction_entry` in `qif_file_parser_emitter.py`.
- `match_excel.emit_qif_transactions` (removed). Indirectly, `match_excel.apply_excel_splits` (single-row Excel transactions now carry no splits and are skipped).
- `extract_string_field_from_rows` (and, through it, `build_transaction_with_splits`).
- `core_util.from_dict`, `core_util.convert_value`, `core_util._coerce_mapping_like` (removed).
- `helpers.apply_multi_payee_filters` (`run_filter`).
- `category_popout` module import and `compute_category_sets` guard.
- No CLI command is affected.

#### Data flow and validation changes:

- Parsed and constructed transactions without splits carry an empty per-instance list.
- `to_dict` output feeds `io_service.write_qif` → `qif_writer.legacy_write`, the CSV writers, `convert_tab._txn_to_dict`, `category_popout._coerce_txn_dict`, and `QuickenFile.to_dict` with the flat record.
- `is_valid` validation: `date != _MISSING_DATE and amount != 0 and (category != "" or splits_exist())`.

#### Error handling and logging updates:

- `QAccount.to_dict` no longer raises `NotImplementedError`.
- `to_dict` still raises `ValueError` for an invalid transaction.
- `from_dict` raises `TypeError` (not `AttributeError`) for a non-mapping source.
- The F3 parser `except` branch keeps the message text "Error constructing ISecurity" and becomes reachable for a malformed security value; its behavior is confirmed by a test.
- No logging change.

#### Rollback/feature-flag considerations (if applicable):

- No feature flag. Rollback is a revert of the pull request; no data migration is involved.

### Technical specifications (interfaces/contracts):

#### Inputs/outputs and formats:

`QTransaction.to_dict` contract (F2, N3). Keys are omitted when the value is at its default. Value forms:

| Key | Value | Condition |
|---|---|---|
| `date` | `self.date.isoformat()` (text) | always (unchanged) |
| `amount` | `str(self.amount)` | always (unchanged) |
| `category` | text | always present (unchanged; may be `""` for a valid split transaction under N2) |
| `payee`, `memo`, `tag` | text | when non-empty (unchanged) |
| `account` | `self.account.name` (text) | when the account differs from `QAccount()` |
| `type` | `self.type.code` with a leading `!Type:` removed (for example `"Bank"`, `"Invst"`) | when the header differs from `QifHeader(code="")` |
| `cleared` | `self.cleared.value` (`"*"` or `"R"`) | only for `CLEARED` and `RECONCILED` |
| `checknum` | `self.action_chk` (text) | when non-empty; replaces the `action_chk` key |
| `security` | `self.security.name` (text) | only when `security_exists()` and the name is non-empty |
| `price`, `quantity`, `commission`, `transfer_amount` | text of each value | only when `security_exists()` and the value is non-zero |
| `splits` | `[split.to_dict() for split in self.splits]`: a list of mappings with `category`, `amount` (text), and optional `memo`, `tag` (`ExcelSplit` adds `rationale`) | only when `splits_exist()` |

- No value in the record is a nested dict except the entries of `splits`; no value is the text of a Python list or enum.
- `ExcelTransaction.to_dict` and `QuickenFile.to_dict` inherit or nest this shape.
- `QAccount.to_dict` returns `{"name", "type", "description"}` plus `limit`, `balance_amount`, and `balance_date` (ISO text) when non-default, in the style of `QSecurity.to_dict`.

QIF emission (F1, N1): a transaction without splits emits `L<category>[/<tag>]` and no `S`, `E`, or `$` split lines; the `C` line carries `EnumClearedStatus.value`.

Parser (F3): within `!Type:Invst`, `Y` maps to `QSecurity.name`, `I` to `price`, `Q` to `quantity`, `O` to `commission`, `$` to `transfer_amount`; the parsed transaction holds a `QSecurity` on `security`, and `security_exists()` is True.

F5: `extract_string_field_from_rows` returns distinct non-empty stripped values joined with `" | "` in first-seen row order.

F6: `from_dict` with a dataclass target raises `TypeError` whose message names `type(src).__name__` for a non-mapping source and the first non-string key for a mapping source, and contains the text `string-keyed mapping`.

#### Required configuration keys and defaults:

- None.

#### Backward-compatibility expectations:

- `QTransaction.to_dict` changes shape (public method). All in-repo consumers read the flat record; no other consumer exists (research `### Consumers of QTransaction.to_dict`). The change is called out in the pull request description.
- `match_excel.emit_qif_transactions` is removed; it is not exported in `__all__` and has no production caller.
- `quicken_helper/gui_viewers/utils.py` is removed; nothing imports it.

#### Performance constraints (latency/throughput/memory):

- F8 reduces `run_filter` from one `filter_by_payee` call per element to one call per query. No other performance change is expected.

## Assumptions, Constraints, Dependencies

- Assumptions: findings marked "needs confirmation by a failing test" in the research are confirmed or refuted by the regression tests; a refuted finding is reported to the orchestrator as a deviation, not silently dropped. The research figures for per-file coverage come from the issue #32 final run.
- Constraints: Black, Ruff, and Pyright strict clean; no suppression, pragma, or coverage exclusion; no temporary files in tests; `tests/gui_viewers/test_merge_tab.py` and the excluded production files listed under `## Scope & Non-Goals` are not edited; no file-size baseline entry is added; every touched file stays at or below 800 lines.
- External dependencies: none added. `hypothesis` is not installed and no property test is planned (`quality-tiers.yml` does not exist).
- Route: the orchestrator selects the `large` route because the modified Python production files exceed the direct-mode batch budget (research `## Research Question 5`).

## Data / API / Config Impact

### Output and API changes

- `QTransaction.to_dict`: returns the flat legacy record (table above) instead of nested dicts; `action_chk` key renamed to `checknum`; `splits` is a list of mappings instead of text; raises no longer for a named account.
- `QAccount.to_dict`: returns a dictionary instead of raising.
- `QTransaction.emit_qif` / `emit_category`: non-split transactions emit their category and no split lines; `C` line carries `*` or `R`.
- `QTransaction.is_valid`: True for a transaction with blank category and existing splits (date and amount still required).
- `QTransaction()` default instances no longer share a `splits` list; `QTransaction() == QTransaction(splits=[])` becomes True.
- Parsed investment transactions carry their `QSecurity`; emitted and serialized output gains the security lines and keys.
- `extract_string_field_from_rows`: deterministic first-seen order.
- `core_util.from_dict`: `TypeError` with corrected message instead of `AttributeError` for a non-mapping source.
- Removed: `match_excel.emit_qif_transactions`, `core_util._coerce_mapping_like`, `quicken_helper/gui_viewers/utils.py`.

### Regression risk to the GUI flows

- Convert flow (`convert_tab.py`, `helpers.py`, `qif_writer.py` through `io_service.py`): the QIF input path raises today for parsed transactions; after the fix it produces output. QIF output gains correct `!Account`, `N`, `T`, `!Type:`, `C`, and split lines; CSV output gains the account name and check number. Residual known behavior: dates are written in ISO form (N4, declined). A parsed zero-amount transaction still makes the run fail (declined follow-up). Payee filtering returns the same list in the same order (F8).
- Merge flow (`merge_tab.py`, `match_excel.py`, `io_service.py`): previews lose the spurious sentinel split row; "Apply and Save" keeps the bank category for single-row Excel matches; transactions that receive Excel splits with a cleared category now pass `is_valid` and are written with their splits; save no longer raises `NotImplementedError`. Payee similarity on multi-row Excel groups becomes reproducible (F5).
- Category popout (`category_popout.py`, `match_excel.extract_qif_categories`): stops raising for parsed QIF transactions; split categories are read from the list of mappings. Import of `match_excel` becomes unconditional; behavior is unchanged because the import cannot fail without a broken installation.
- Mitigation: the regression tests below exercise each changed contract in memory; the QIF round-trip tests and the existing GUI tests pass; the pull request description lists the output changes.

- Data or migration considerations: none; no persisted format other than exported QIF and CSV files is involved.
- Logging/telemetry updates: none.
- Compatibility notes: no CLI flag or configuration schema change.

## Test Strategy

- Regression tests (each fails before its fix and passes after; the failing run is recorded under `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/regression-testing/`): F1 (emission, identity, merge flow), F2 (contract, stream-level writer), F3 (parse and round trip), F5, F6, N1, N2. F4 is a removal verified by search (optionally an `assert not hasattr(match_excel, "emit_qif_transactions")` test). F5 may need a fail-before exception dossier `fail-before-exception.<timestamp>.md` under `evidence/regression-testing/` if the pre-fix run passes by chance, or a deterministic fail-before through `monkeypatch.setattr(excel_transaction, "set", <reversing set>, raising=False)` for the fail-before run only.
- Unit tests: `QAccount.to_dict` serialization; `to_dict` omission of default keys; `cleared` only for `CLEARED` and `RECONCILED`; `security` keys only when `security_exists()`; F3 malformed security value (`Iabc`) through the parser `except` branch; F6 mapping with a later non-string key; F8 call count through a `monkeypatch` stub of `helpers.mod`.
- Edge cases: default transaction (no splits, no security); explicit empty splits; blank category with and without splits; reconciled versus not-cleared status; investment transaction with only some security fields; single versus multiple distinct Excel values.
- Test isolation: the F1 identity test asserts identity only and never mutates a shared list; all replacements use `monkeypatch` at the import location used by the unit (`app_mod.detect_system_font_scale`, `helpers.mod`, `cp.mex`). Writer tests use `io.StringIO` and `legacy_write`; no test creates a temporary file.
- Coverage: each modified production file is measured per file with `--cov=<dotted.module> --cov-branch --cov-report=json:<path>`; `core_util.py` has the smallest line margin and its F6 tests and F7 deletion land in the same task.
- Toolchain: `poetry run black --check .` → `poetry run ruff check --no-fix` → `poetry run pyright` → `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` (with `--cov --cov-branch --cov-report=term-missing` for the coverage run).
- Manual validation: none required.

## Acceptance Criteria

Each criterion names its verification method. "Fail-before evidence" means a recorded failing run of the named test against the pre-fix tree under `evidence/regression-testing/`.

### Defect fixes with regression tests

- [x] AC-1 (F1, emission): a `QTransaction` with `category="Food"`, a date, a non-zero amount, and no `splits` argument emits the line `LFood`, no `L--Split--` line, and no split line (no line starting with `S`, `E`, or `$`); `emit_category()` returns `LFood` (with `/<tag>` when a tag is set). Verification: regression test in `tests/data_model/q_wrapper/` with fail-before evidence.
- [x] AC-2 (F1, shared state): `QTransaction().splits is not QTransaction().splits` and `QTransaction().splits == []`; `_MISSING_SPLITS` no longer exists in `q_transaction.py`; `splits_exist()` still returns `(False, False, True)` for default, explicit empty, and explicit non-empty splits. Verification: regression test asserting identity only (no mutation) with fail-before evidence; `test_splits_exist_distinguishes_explicit_splits` passes; search for `_MISSING_SPLITS` under `quicken_helper/` returns no match.
- [x] AC-3 (F1, merge flow): with a `MatchSession` pairing a bank `QTransaction(category="Food", splits=[])` and a transaction from `build_transaction_no_splits(...)`, `apply_excel_splits(session, clear_top_category=True)` leaves the bank category `"Food"` and the bank `splits_exist()` False. Verification: regression test in `tests/controllers/` with fail-before evidence.
- [x] AC-4 (F2, contract): for `QTransaction(account=QAccount(name="Checking", type="Bank"), type=QifHeader(code="!Type:Bank"), date=date(2025, 1, 2), amount=Decimal("-5"), category="Food", action_chk="101", cleared=EnumClearedStatus.CLEARED, splits=[])`, `to_dict()` returns a dictionary equal to `{"date": "2025-01-02", "amount": "-5", "category": "Food", "account": "Checking", "type": "Bank", "checknum": "101", "cleared": "*"}`, with no `action_chk`, `splits`, or `security` key and no nested dict value. Verification: regression test (proposed file `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py`) with fail-before evidence (`NotImplementedError` before the fix).
- [x] AC-5 (F2, splits and status forms): with `splits=[QSplit("Food", Decimal("-5"))]`, `to_dict()["splits"] == [{"category": "Food", "amount": "-5"}]`; with `cleared=EnumClearedStatus.RECONCILED` the `cleared` value is `"R"`; with `NOT_CLEARED` or `UNKNOWN` the `cleared` key is absent; for a transaction whose `security_exists()` is True, `security` is the security name and `price`, `quantity`, `commission`, `transfer_amount` appear as text only when non-zero; for a default security none of those keys appears. Verification: unit tests in the same file; the splits case has fail-before evidence.
- [x] AC-6 (F2, stream-level writer): passing the `to_dict()` record of a cleared bank transaction with a named account and one split to `qif_writer.legacy_write(None, None, io.StringIO(), record)` writes the lines `!Account`, `NChecking`, `TBank`, `^`, `!Type:Bank`, `C*`, `SFood`, and `$-5`, and no line containing `{`, `[`, or `EnumClearedStatus`. Verification: regression test using `io.StringIO` (no file) with fail-before evidence.
- [x] AC-7 (F2, `QAccount`): `QAccount(name="Checking", type="Bank").to_dict()` returns a dictionary with `name`, `type`, and `description`, and includes `limit`, `balance_amount`, and `balance_date` (ISO text) only when non-default; it does not raise. `test_qaccount_to_dict_raises_not_implemented` is replaced by this serialization test. Verification: unit test in `tests/data_model/q_wrapper/test_qif_value_object_ordering.py`; search for `NotImplementedError` in `q_account.py` returns no match.
- [x] AC-8 (F3, parse): parsing a `!Type:Invst` transaction with `YACME`, `I10`, `Q3`, `O1` yields `txn.security == QSecurity(name="ACME", price=Decimal("10"), quantity=Decimal("3"), commission=Decimal("1"))` and `txn.security_exists() is True`; the key `_security` no longer appears in `qif_file_parser_emitter.py`. Verification: the characterization assertion in `test_parse_investment_transaction_accepts_security_fields` is replaced with these assertions, with fail-before evidence; search for `_security"` in the parser returns no match.
- [x] AC-9 (F3, round trip and error path; amended by the orchestrator on 2026-12-03 after the recorded deviation `evidence/other/deviation.F3-round-trip.2026-12-03T00-02.md`): an investment transaction parsed from QIF text, emitted with `emit_qif()`, and parsed again under the same account header has a `security` equal to the first parse's `security` and to the expected `QSecurity` value; a malformed security value (`Iabc`) exercises the parser's "Error constructing ISecurity" branch with its behavior asserted. Verification: unit tests in `tests/data_model/qif_parsers_emitters/`. The original wording required the round trip through `emit_qif(with_account=True, with_type=True)`; that form fails for a reason outside F3 (the account block written by `QAccount.qif_entry` carries a `D` line that `QifFileParserEmitter._is_account_list` does not accept), which the criterion's own deviation clause anticipated. The account-block round trip is tracked as a separate defect in `.dev/potential/2026-12-03-qif-account-block-round-trip.md`.
- [x] AC-10 (F4): `emit_qif_transactions` is removed from `quicken_helper/controllers/match_excel.py`, together with imports that become unused; `test_emit_qif_transactions_dispatch`, `test_emit_qif_transactions_rejects_object_without_emitter`, and the stubs `OutEmitter`, `TextEmitter`, `SilentObject` are removed from `tests/controllers/test_match_excel_workflows.py`. Verification: search for `emit_qif_transactions` under `quicken_helper/` and `tests/` returns no match; Ruff reports no unused import. A fail-before run is not applicable to a removal; the executor records a fail-before exception dossier, or adds a test asserting `not hasattr(match_excel, "emit_qif_transactions")` with fail-before evidence.
- [x] AC-11 (F5): `extract_string_field_from_rows` over rows with payees `"Zeta"`, `"Alpha"`, `"Mid"`, `"Alpha"` returns `"Zeta | Alpha | Mid"`; single-value and empty-value behavior is unchanged. Verification: regression test in `tests/data_model/excel/test_excel_transaction.py` with fail-before evidence, or a fail-before exception dossier if the pre-fix run passes by hash-seed chance.
- [x] AC-12 (F6): `from_dict(QSplit, ["Food"])` raises `TypeError` matching `string-keyed mapping` (not `AttributeError`), and its message names the source type `list`; for a mapping whose first key is a string and a later key is not, the message names the non-string key. Verification: regression test in `tests/utilities/` with fail-before evidence; `test_from_dict_rejects_non_string_keys` passes (its `match=` text updated if needed).
- [x] AC-13 (N1): `emit_qif()` of a transaction with `cleared=EnumClearedStatus.CLEARED` contains the line `C*`, with `RECONCILED` contains `CR`, and with `NOT_CLEARED` or `UNKNOWN` contains no `C` line; no emitted line contains `EnumClearedStatus`. The avoidance comment in `tests/data_model/q_wrapper/test_qif_transaction.py` is replaced by an assertion of `C*`. Verification: regression test with fail-before evidence.
- [x] AC-14 (N2): `is_valid()` is True for a transaction with a date, a non-zero amount, `category=""`, and one `QSplit`; it stays False for a blank category with no splits, for the missing date, and for a zero amount; `to_dict()` of the split transaction does not raise. Verification: regression test with fail-before evidence; `test_is_valid_reports_required_fields` and `test_to_dict_rejects_invalid_transaction` pass unchanged.
- [x] AC-15 (N3): `to_dict()` emits the check number under `checknum` and never under `action_chk`. Verification: covered by the AC-4 assertion; `test_to_dict_with_default_account_serializes_fields` is updated to the new keys and value forms.

### Minor items

- [x] AC-16 (F7): the `dict[K, V]` branch of `convert_value`, the function `_coerce_mapping_like`, and the imports used only by them are removed from `quicken_helper/utilities/core_util.py`; all existing `tests/utilities/` tests pass. Verification: search for `_coerce_mapping_like` under `quicken_helper/` and `tests/` returns no match; Ruff reports no unused import; per-file coverage of `core_util.py` meets AC-23.
- [x] AC-17 (F8): `apply_multi_payee_filters.run_filter` calls `mod.filter_by_payee` exactly once per query and returns the same elements in the same order as before. Verification: unit test in `tests/gui_viewers/test_helpers.py` replacing `helpers.mod` through `monkeypatch` with a call-counting stub; existing helper tests pass.
- [x] AC-18 (F11): `tests/gui_viewers/test_app.py` `test_app_init_builds_tabs` replaces `detect_system_font_scale` on the `app` module through `monkeypatch`, so the test no longer reaches the Windows DPI API; no production file changes for this item. Verification: code reading of the test and a passing run; `quicken_helper/gui_viewers/app.py` and `quicken_helper/gui_viewers/scaling.py` are unchanged in the branch diff.
- [x] AC-19 (D1): `quicken_helper/gui_viewers/utils.py` is deleted; no import of it remains; `tests/test_import_side_effects.py` passes unchanged. Verification: file absent in the branch diff; search for `gui_viewers.utils`, `from .utils`, and `from . import utils` under `quicken_helper/` and `tests/` returns no match.
- [x] AC-20 (D2): `quicken_helper/gui_viewers/category_popout.py` imports `match_excel` directly with no `try/except`, no `# pragma: no cover`, and no `mex is None` guard; the module attribute `mex` remains; `test_compute_category_sets_without_excel_module` is removed; the remaining category popout tests pass. Verification: search for `pragma: no cover` under `quicken_helper/` returns no match; passing test run.

### Test documentation, scope, and regression

- [x] AC-21: the "known defect" docstrings and avoidance notes for F1, F2, F5, F6, N1, and F4 in the issue #32 test files are updated to describe the corrected behavior: `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`, `tests/data_model/q_wrapper/test_qif_value_object_ordering.py`, `tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py`, `tests/data_model/q_wrapper/test_qif_transaction.py`, `tests/controllers/test_io_service_errors.py`, `tests/data_model/excel/test_excel_transaction.py`, `tests/utilities/test_core_util_convert_value.py`, and `tests/controllers/test_match_excel_workflows.py`. Verification: search under `tests/` for `known defect` and for the defect labels used in those docstrings returns no stale reference to a fixed item.
- [x] AC-22: no behavior outside the corrected defects changes: the QIF parse and emit tests, the Convert, Merge, and category popout tests, and the remaining existing tests pass; `tests/gui_viewers/test_merge_tab.py`, `quicken_helper/gui_viewers/scaling.py`, `quicken_helper/gui_viewers/app.py`, and `quicken_helper/gui_viewers/convert_tab.py` are unchanged; no new dependency appears in `pyproject.toml` or `poetry.lock`; no `# noqa`, `# type: ignore`, `# pragma: no cover`, or coverage `omit`/`exclude` entry is added; no test creates a temporary file. Verification: full-suite run in the final QA loop; branch diff review.

### Quality gates

- [x] AC-23: each modified production file listed under `#### Files/modules to change` meets line coverage >= 85% and branch coverage >= 75%, and no changed line loses coverage. Verification: per-file coverage JSON under `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/coverage/`.
- [x] AC-24: repository totals remain at or above 85% line and 75% branch coverage (thresholds from `CLAUDE.md` `## Coverage Thresholds`). Verification: final QA coverage run recorded under `evidence/qa-gates/`.
- [x] AC-25: `poetry run black --check .`, `poetry run ruff check --no-fix`, and `poetry run pyright` (0 errors) pass in one clean pass of the final QA loop. Verification: final QA gate artifacts under `evidence/qa-gates/`.
- [x] AC-26 (CI-dependent; orchestrator-verified at S9): workflow `CI` is green on the pull request head, including `CI Required Gate`. Verification: CI result on the final head SHA recorded by the orchestrator.

## Declined Items and Follow-ups

The orchestrator records these items (for example, as entries under `.dev/potential/` or follow-up issues):

| Item | Decision | Reason |
|---|---|---|
| F9-eq: dataclass-generated `ExcelTransaction.__eq__` | Declined | The field-wise comparison applies only between two `ExcelTransaction` objects; the only production use (`excel_txns.index(e)` in `merge_tab.py`) is not harmed. No defect is demonstrated. |
| N4: ISO dates in QIF output written by `legacy_write` | Declined; follow-up | Behavior is unchanged by this issue and outside F1 to F6; Quicken QIF readers typically expect `m/d'yy`. |
| Zero-amount transactions rejected by `is_valid` | Declined; follow-up | One parsed zero-amount transaction makes the Convert QIF run fail; outside the issue's scope. |
| `$` inside `!Type:Invst` always read as `transfer_amount` | Not changed; noted | Known parser limit recorded by the research; no reported impact. |

## Risks & Mitigations

- Risk: reviewers flag tests or docstrings that still assert the old `to_dict` shape, the `QAccount.to_dict` raise, or a "known defect" note. Mitigation: AC-4, AC-7, AC-15, and AC-21 name each test and docstring and its disposition.
- Risk: `core_util.py` falls below the per-file line floor (smallest margin). Mitigation: the F7 deletion and F6 tests land in the same task; per-file coverage is measured at that task check.
- Risk: a fail-before test for F1 mutates the shared sentinel and corrupts other tests in the same xdist worker. Mitigation: the F1 test asserts identity only.
- Risk: F5 and F4 cannot produce a deterministic failing run. Mitigation: fail-before exception dossier or the deterministic alternatives named in AC-10 and AC-11.
- Risk: F11 removes host-dependent coverage of `scaling.py` on the Windows CI runner. Mitigation: `scaling.py` is unmodified, so no per-file gate applies; repository totals stay above thresholds per the research estimate, confirmed by AC-24.
- Risk: the F3 round trip exposes a further emit or parse mismatch (for example, the `m/d'yy` date form). Mitigation: AC-9 requires a recorded deviation rather than a silent scope change.
- Rollback: revert the pull request.

## Rollout & Follow-up

- Release/rollout: merge to `main` through a pull request after CI is green; the pull request description lists the output and API changes under `### Output and API changes`.
- Post-fix clean-up: record the items under `## Declined Items and Follow-ups`; agent memory files that cite `quicken_helper/gui_viewers/utils.py` are updated by their owning agents.
- Links: issue #34; source research `.dev/active/0034-data-model-defects-found-by-coverage-research/research/2026-12-02T23-15-data-model-defects-research.md`; origin `.dev/active/0032-coverage-threshold-increase/research/2026-12-02T21-30-coverage-threshold-increase-research.md`.
