# Data Model Defects Research (Issue #34)

- Issue: #34
- Branch: bug/data-model-defects-34
- Inputs: `.dev/active/0034-data-model-defects-found-by-coverage-research/issue.md`; `.dev/active/0032-coverage-threshold-increase/evidence/other/defect-followups.2026-12-02T22-44.md` and the five `defect-note.*.md` files beside it; `.dev/active/0032-coverage-threshold-increase/research/2026-12-02T21-30-coverage-threshold-increase-research.md` (`## Research Question 5`); `.dev/active/0032-coverage-threshold-increase/evidence/qa-gates/final-qc-pytest.2026-12-02T22-40.md` (its table is recorded in `final-qc-pytest.2026-12-02T22-38.md`, declared identical line for line).
- Method: every conclusion below comes from reading the current tree. No code was run. Each item is marked **verified by reading** or **needs confirmation by a failing test**.
- Timestamp note: the researcher has no clock tool. The filename stamp `2026-12-02T23-15` was chosen after the newest observed artifact time (plan file `plan.2026-12-02T18-08.md`, America/New_York, that is 23:08 UTC); the orchestrator should rename the file if a clock-read stamp is required.

## Summary and Recommendation

- F1 to F6 are real defects as described (F1, F2, F3, F4, F6 verified by reading; F5 verified by reading, with run-to-run variation needing a test to show). F2 has a larger user-facing impact than the issue states: every QIF parsed by the application carries a non-default `QAccount`, so `QTransaction.to_dict` raises `NotImplementedError` on the Convert tab QIF path, the Merge tab "Apply and Save" path, and the category popout. Those three GUI flows currently fail for any parsed QIF transaction.
- Fixing only the `NotImplementedError` would expose three further output defects on the same path (nested-dict `type`, `cleared`, and `security` values that the legacy writers print verbatim, and `is_valid` rejecting split transactions whose category the merge flow clears). The recommended F2 fix therefore defines the `to_dict` output as the flat legacy record that all five consumers already read (see F2).
- Two new defects were found on the same paths and are recommended for the same change: N1 (`emit_qif` writes `CEnumClearedStatus.CLEARED` instead of `C*`) and N2 (`is_valid` rejects a transaction whose splits exist but whose category is blank).
- Minor items: resolve F7, F8, F11 (the issue's F9), D1, and D2 now; decline the dataclass `__eq__` observation (follow-up F9) and record N3 and N4 as follow-ups.
- Scope: one change for issue #34, in phases, touching 9 production files (8 modified, 1 deleted). It exceeds the direct-mode batch budget of 3 Python production files, so the orchestrator needs the `large` route.

## Numbering Note

The issue and the issue #32 follow-up file number the minor items differently. This document uses the issue numbering and maps the others:

| This document | Issue #34 | `defect-followups.2026-12-02T22-44.md` | Subject |
|---|---|---|---|
| F7 | F7 | (research F7) | dead `dict[K, V]` branch in `core_util` |
| F8 | F8 | F8 | quadratic `run_filter` in `helpers.py` |
| F9-eq | (not listed) | F9 | dataclass-generated `ExcelTransaction.__eq__` |
| F11 | F9 | F11 | `tests/gui_viewers/test_app.py` reaches the real DPI call |
| D1 | F10 (first half) | D1 | delete `quicken_helper/gui_viewers/utils.py` |
| D2 | F10 (second half) | D2 | `# pragma: no cover` in `category_popout.py` |
| N1 to N4 | (new) | (new) | found by this research |

## Current State Analysis

### Consumers of `QTransaction.to_dict`

Verified by reading. Every production consumer reads a flat "legacy record" dictionary:

| Consumer | Keys read | Shape expected |
|---|---|---|
| quicken_helper/legacy/qif_writer.py `write_qif` lines 439-456, `legacy_write` lines 489-587 (reached from quicken_helper/controllers/io_service.py `write_qif` line 107; called by quicken_helper/gui_viewers/merge_tab.py line 556 with `QTransaction` objects and by quicken_helper/gui_viewers/convert_tab.py line 423 with dicts) | `type`, `account`, `date`, `amount`, `payee`, `memo`, `category`, `checknum`, `cleared`, `address`, `action`, `security`, `quantity`, `price`, `commission`, `splits` | scalars written with `f"{X}{value}"`; `splits` a list of mappings with `category`, `memo`, `amount` |
| quicken_helper/gui_viewers/csv_profiles.py lines 37-52, 59-79 (through io_service.py `_normalize_txn` lines 63-80) | `date`, `payee`, `amount`, `category`, `account`, `memo`, `checknum` | scalars |
| quicken_helper/legacy/qif_writer.py `write_csv_flat` lines 198-246, `write_csv_exploded` lines 249-295 (convert_tab.py lines 436, 439) | the same field list as above; `splits` iterated with `s.get(...)` | scalars; `splits` list of mappings |
| quicken_helper/gui_viewers/convert_tab.py `_txn_to_dict` lines 24-34, then quicken_helper/gui_viewers/helpers.py `filter_date_range` and `apply_multi_payee_filters` | `date`, `payee` | scalars |
| quicken_helper/gui_viewers/category_popout.py `_coerce_txn_dict` lines 33-41, then quicken_helper/controllers/match_excel.py `extract_qif_categories` lines 321-325 | `category`, `splits` (`s.get("category")`) | `splits` list of mappings |
| quicken_helper/data_model/q_wrapper/q_file.py `QuickenFile.to_dict` lines 187-195 | nests the whole dict | no production caller (search for `to_dict` under `quicken_helper/`) |

`QTransaction.to_dict` (quicken_helper/data_model/q_wrapper/q_transaction.py lines 225-262) instead emits `account` through `QAccount.to_dict()` (which raises), `type` as `QifHeader.to_dict()` (a dict), `cleared` as `EnumClearedStatus.to_dict()` (`{"type": "ClearedStatus", "value": ...}`), `security` as `QSecurity.to_dict()` (a dict), `splits` as `str(list)`, and the check number under `action_chk`, which no consumer reads.

### Parser always sets a non-default account

Verified by reading. quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py `_parse_transaction_entry` sets `rec["account"] = entry[0]` (line 475), the `QAccount` parsed from the `!Account` block (`_normalize_group_0`, lines 409-422). Any account with a name differs from `QAccount()` (quicken_helper/data_model/q_wrapper/q_account.py `__eq__` lines 43-50), so `_addif("account", ...)` calls `QAccount.to_dict`, which raises (q_account.py line 66). The parser also always sets `cleared` (line 545, `NOT_CLEARED` default), which differs from `_MISSING_CLEARED` (`UNKNOWN`), so `cleared` is always serialized.

## Research Question 1 and 2: F1 to F6

### F1 — `_MISSING_SPLITS` sentinel and truthiness checks

**Defect: real. Verified by reading.**

- Code path: q_transaction.py line 33 defines `_MISSING_SPLITS: Final[list[ISplit]] = [QSplit(category="", amount=Decimal(0))]`; line 61 `splits: list[ISplit] = field(default_factory=lambda: _MISSING_SPLITS)` returns the same list object to every instance. `splits_exist()` (line 75) checks identity and truthiness correctly, but `emit_category` (line 152, `"--Split--" if self.splits`) and `emit_qif` (line 219, `self.splits or ()`) test truthiness, so a default transaction emits `L--Split--` and a split block `S` / `$0`.
- Additional manifestations found:
  - quicken_helper/data_model/excel/excel_transaction.py `build_transaction_no_splits` (line 158) creates `ExcelTransaction()` and never sets `splits`, so every single-row Excel transaction carries the sentinel. quicken_helper/controllers/match_excel.py `apply_excel_splits` (lines 500-512) tests `if not excel_splits` (truthy sentinel passes), assigns `list(excel_splits)` to the bank transaction, and, with `clear_top_category=True` as the Merge tab passes (merge_tab.py line 544), clears the bank category. The bank transaction loses its category and gains one split with an empty category and amount 0. The copied list is no longer the sentinel object, so `splits_exist()` then reports True for it.
  - quicken_helper/gui_viewers/merge_tab.py `_txn_to_dict` (lines 286-293) lists the sentinel as a split in the previews for every transaction built without splits.
  - The sentinel is shared mutable state: an `append` on any default instance's `splits` changes every other default instance.
- Parsed transactions: `_parse_transaction_entry` sets `rec["splits"]` only when splits exist (lines 523-525), so parsed non-split transactions keep the sentinel.
- Minimal reproduction (needs confirmation by a failing test):
  - `QTransaction(date=date(2025, 1, 2), amount=Decimal("-1"), category="Food").emit_qif().split("\n")` contains `L--Split--` and an `S` line; expected `LFood` and no `S`, `E`, or `$` line.
  - `QTransaction().splits is not QTransaction().splits` is False today. Assert identity only; a test that mutates the sentinel would corrupt other tests in the same xdist worker.
  - Merge-flow reproduction in `tests/controllers/`: a `MatchSession` pairing a bank `QTransaction(category="Food", splits=[])` with `build_transaction_no_splits(...)` output, then `apply_excel_splits(session, clear_top_category=True)`; expected bank category `Food` and no splits.
- Callers and dependent tests: `splits_exist` has no production caller (search `splits_exist` under `quicken_helper/`). Tests that deliberately avoid the path by passing explicit `splits`: tests/data_model/q_wrapper/test_qif_transaction_ordering.py (docstring lines 6-9), tests/controllers/test_match_excel_workflows.py, tests/controllers/test_match_session_internals.py, tests/controllers/test_io_service_errors.py, tests/data_model/q_wrapper/test_qif_transaction.py (`_mk_txn` line 32). tests/data_model/q_wrapper/test_qif_transaction_ordering.py `test_splits_exist_distinguishes_explicit_splits` (lines 92-107) expects `(False, False, True)` and remains valid after the fix. Tests that build `QTransaction` without `splits` and do not assert on splits: tests/controllers/test_match_excel.py lines 253-382, tests/gui_viewers/test_merge_tab.py lines 547-561. No test asserts the sentinel split or `L--Split--` for a non-split transaction (search for `--Split--` under `tests/`: only test_qif_transaction.py lines 76 and 151, both with explicit splits).
- Recommended minimal fix (q_transaction.py only):
  - Replace the sentinel with a per-instance empty list through a typed factory, following the `_empty_tags()` pattern of q_file.py lines 24-37 (Pyright strict infers `list[Unknown]` from a bare `default_factory=list`, which that file avoids): `def _empty_splits() -> list[ISplit]: return []`.
  - `splits_exist()` returns `bool(self.splits)`; `emit_category` and `emit_qif` call `self.splits_exist()`; remove `_MISSING_SPLITS`.
- Output change: a transaction without splits emits its category and no split lines; default instances no longer share a list; `QTransaction() == QTransaction(splits=[])` becomes True (both hash `tuple(sorted([]))`). Single-row Excel matches no longer clear the bank category in the Merge flow.
- Regression risk: GUI — Merge previews lose the spurious split row; Merge "Apply and Save" keeps the bank category for single-row Excel matches (corrected behavior). Equality among default transactions is unchanged relative to each other, so `bank_txns.index(b)` in merge_tab.py lines 504, 680, 715 behaves as before. Exporters — unchanged until F2 lands (the path currently raises). Controllers — `apply_excel_splits` now skips single-row Excel transactions, as its docstring intends ("skip if none provided").

### F2 — `QTransaction.to_dict` raises for a non-default account; `splits` serialized with `str(list)`

**Defect: real. Verified by reading.**

- Code path: q_transaction.py `_addif` lines 244-249 calls `value.to_dict()` for any `IToDict` field that differs from its default; line 251 passes `self.account`; q_account.py line 66 raises `NotImplementedError`. Line 259 `_addif("splits", self.splits, _MISSING_SPLITS)` falls to `str(value)` because a list is not `IToDict`.
- User-facing impact (verified by reading): Convert tab QIF input (convert_tab.py lines 321-322 call `_txn_to_dict` on every parsed transaction), Merge tab "Apply and Save" (merge_tab.py line 556 → io_service.py line 107 → qif_writer.py line 444), and the category popout (category_popout.py line 35, reached from merge_tab.py lines 612 and 630) all raise for parsed QIF data. io_service.py wraps the QIF failure in `OSError` (line 113) and the tabs show an error dialog.
- Further defects that become reachable once the raise is removed (verified by reading):
  - `type` → dict → qif_writer.py line 497 writes `!Type:{'code': '!Type:Bank', ...}`.
  - `cleared` → dict → line 539 writes `C{'type': 'ClearedStatus', 'value': 'N'}` for every parsed transaction (parser default `NOT_CLEARED`).
  - `security` → dict → line 560 writes `Y{'name': ...}` (reachable for investment transactions once F3 is fixed).
  - `splits` as text → qif_writer.py line 573 iterates characters and calls `.get` on a string (`AttributeError`); match_excel.py line 325 does the same.
  - N2 (below): `is_valid` (lines 64-69) requires a non-empty category, and the Merge flow clears the category of every transaction that receives Excel splits, so `to_dict` raises `ValueError` for those transactions.
  - N3 (below): the check number is emitted as `action_chk`; all consumers read `checknum`.
- Minimal reproduction (needs confirmation by a failing test): `QTransaction(account=QAccount(name="Checking", type="Bank"), type=QifHeader(code="!Type:Bank"), date=date(2025, 1, 2), amount=Decimal("-5"), category="Food", splits=[]).to_dict()` raises `NotImplementedError`. A second test with `splits=[QSplit("Food", Decimal("-5"))]` asserts `result["splits"] == [{"category": "Food", "amount": "-5"}]`. A stream-level test feeds the result to `qif_writer.legacy_write(None, None, io.StringIO(), record)` (no file) and asserts the lines `!Account`, `NChecking`, `TBank`, `^`, `!Type:Bank`, `C*` (for a cleared transaction), `SFood`, `$-5`.
- Approaches considered:
  - A (selected): define `QTransaction.to_dict` as the flat legacy record that the consumers read, and also implement `QAccount.to_dict` so `QuickenFile.to_dict` and the `IToDict` contract stop raising.
  - B (rejected): implement only `QAccount.to_dict`. The raise disappears, but `account`, `type`, `cleared`, and `security` remain nested dicts, so the CSV `Account` column and the QIF `N`, `!Type:`, and `C` lines carry dict text. The Merge flow would change from a visible error to silently malformed QIF.
  - C (rejected): route `ITransaction` objects in io_service.py `write_qif` through `QTransaction.emit_qif`. The Convert tab converts to dicts before writing (convert_tab.py line 322), so `to_dict` must work regardless; C adds a second QIF writer path without removing the need for A.
- Recommended `to_dict` contract (key → value; keys omitted when the value is at its default):
  - `date` → ISO text (unchanged); `amount` → text (unchanged); `category`, `payee`, `memo`, `tag` → text (unchanged).
  - `account` → `self.account.name`.
  - `type` → the header type name: `self.type.code` with a leading `!Type:` removed (parsed headers have `QifHeader.type == ""`, qif_file_parser_emitter.py line 421).
  - `cleared` → `self.cleared.value`, only for `CLEARED` and `RECONCILED`, mirroring the `C` rule of `emit_qif` (lines 205-210).
  - `checknum` → `self.action_chk` (replaces `action_chk`; see N3).
  - `security` → `self.security.name`; `price`, `quantity`, `commission`, `transfer_amount` → text of each non-zero value, only when `security_exists()`.
  - `splits` → `[split.to_dict() for split in self.splits]`, only when `splits_exist()`. `QSplit.to_dict` (q_split.py lines 70-82) yields `category`, `amount`, and optional `memo`, `tag`; `ExcelSplit.to_dict` (excel_split.py lines 23-31) yields the same keys plus `rationale`. The CSV writers use `extrasaction="ignore"` and `legacy_write` ignores unknown keys.
  - `QAccount.to_dict` → `{"name", "type", "description"}` plus `limit`, `balance_amount`, and `balance_date` (ISO) when non-default, in the style of `QSecurity.to_dict`.
- Production files: quicken_helper/data_model/q_wrapper/q_transaction.py, quicken_helper/data_model/q_wrapper/q_account.py.
- Public-API and output change: the shape of `QTransaction.to_dict` (and therefore `ExcelTransaction.to_dict` and `QuickenFile.to_dict`) changes; `QAccount.to_dict` stops raising. All in-repo consumers read the new shape; there is no other consumer.
- Tests that assert the current shape and must be updated in the same task:
  - tests/data_model/q_wrapper/test_qif_transaction_ordering.py `test_to_dict_with_default_account_serializes_fields` lines 248 (`type` dict → `"Bank"`), 249 (`action_chk` → `checknum`), 250 (`cleared` dict → `"*"`), 254 (`security` dict → `security`/`price` keys); docstring lines 6-9.
  - tests/data_model/q_wrapper/test_qif_value_object_ordering.py `test_qaccount_to_dict_raises_not_implemented` lines 200-207 (asserts the defect; replace with a serialization test) and docstring line 5.
  - tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py docstring line 6 (mentions the raise; stub-based tests unaffected).
  - tests/controllers/test_io_service_errors.py docstring lines 5-6 (assertions on `date`, `amount`, `payee`, `category` unchanged).
  - Unaffected: tests/data_model/q_wrapper/test_qif_transaction_ordering.py `test_to_dict_rejects_invalid_transaction` (category `""`, no splits; still invalid under N2), tests/data_model/interfaces/test_enum_cleared_status.py `test_to_dict_returns_type_and_value` (the enum method is unchanged), tests/data_model/q_wrapper/test_qif_value_object_ordering.py `test_to_dict_serializes_value_objects` (`QifHeader.to_dict` unchanged).
- Regression risk: GUI — the Convert QIF path, Merge save, and category popout start working for parsed data; output text is new because these paths raise today. Exporters — QIF output gains correct `!Account`, `!Type:`, `C`, `N`, and split lines; CSV gains the account name and check number. Controllers — `io_service._normalize_txn` unchanged. Residual: N4 (ISO dates in QIF output) is unchanged.

### F3 — investment security fields discarded by the parser

**Defect: real. Verified by reading.**

- Code path: qif_file_parser_emitter.py collects `Y`, `I`, `Q`, `O`, `$` into `security_data` for `!Type:Invst` (lines 141-147, 499-502) under keys `security_name`, `price`, `quantity`, `commission`, `transfer_amount`. Line 535 calls `from_dict(QTag, security_data)`; `QTag` has no field with those names, and quicken_helper/utilities/core_util.py `from_dict` (lines 424-434) iterates only dataclass fields, so the result is an empty `QTag()` and cannot raise (the `except` at lines 536-542 is unreachable). It is stored under `rec["_security"]`, which `from_dict(QTransaction, rec)` (line 547) ignores. The transaction keeps `_MISSING_SECURITY`.
- Minimal reproduction: tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py `test_parse_investment_transaction_accepts_security_fields` (lines 102-115) already parses `YACME`, `I10`, `Q3`, `O1` and asserts the defective result `txn.security == QTransaction().security` (line 115, a characterization assertion). The regression test replaces line 115 with `txn.security == QSecurity(name="ACME", price=Decimal("10"), quantity=Decimal("3"), commission=Decimal("1"))` and `txn.security_exists() is True` (needs confirmation by a failing test). This contradicts the issue #32 follow-up statement that no test asserts a defective result.
- Where the data should live: `QTransaction.security` (q_transaction.py line 62, type `ISecurity`), which `emit_qif` already writes (lines 171-200) and the recommended `to_dict` serializes. Fix: map `Y` to `name` in `_FIELD_MAP["SecurityTransaction"]` (line 142) and set `rec["security"] = from_dict(QSecurity, security_data)` in place of line 535, with the error text kept as "Error constructing ISecurity". `QSecurity` is exported by quicken_helper/data_model/q_wrapper (excel_transaction.py line 20 imports it from there). `from_dict(QTransaction, rec)` then passes the instance through, because `ISecurity` is a runtime-checkable protocol (quicken_helper/data_model/interfaces/i_security.py line 11; core_util.py lines 318-320). `to_decimal` converts the text values (converters_scalar.py line 405).
- Round trip: emit must round-trip it, and it can with no emitter change: `emit_qif` writes `Y`, `I`, `Q`, `O`, `$` with the same codes the parser maps (qif_codes.py lines 125-152). Recommended test: parse an investment transaction, emit it through `QTransaction.emit_qif(with_account=True, with_type=True)`, parse the text again, compare `security`. This needs confirmation by a test, because date and cleared emission must also parse (see N1). Known limit, not changed: inside `!Type:Invst`, a `$` line is always read as `transfer_amount` (the security map is checked before the split map, lines 499-503).
- Error path: after the fix a malformed price (`Iabc`) reaches the `except` (lines 536-542); `to_decimal` behavior for invalid text needs confirmation by a test, which then covers that branch.
- Production file: quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py.
- Output change: parsed investment transactions carry their security; `security_exists()` becomes True; emitted and serialized output gains the security lines and keys.
- Dependent tests: test_qif_file_parser_emitter_transactions.py line 115 (update); tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py avoids the path (defect note P2-T3).
- Regression risk: GUI and exporters — only investment-account QIF input changes; with the F2 contract the legacy writer prints `Y`, `Q`, `I`, `O` lines from flat keys. Controllers — unaffected.

### F4 — `match_excel.emit_qif_transactions` writes nothing for `QTransaction`

**Defect: real. Verified by reading.**

- Code path: match_excel.py lines 515-544 call `emit_qif(out)` when an `emit_qif` attribute exists. `QTransaction.emit_qif(with_account: bool = False, with_type: bool = False) -> str` (q_transaction.py line 161) binds the stream to `with_account` (truthy), builds a string, and the string is discarded; nothing is written and no error is raised.
- Callers: none in production (search for `emit_qif_transactions` outside `.dev/`: match_excel.py line 515, tests/controllers/test_match_excel_workflows.py lines 6, 301-323, and docs/archive/agent-c-summary.archive.md). It is not in `__all__` (match_excel.py lines 42-55). `QuickenFile.emit_transactions` (q_file.py lines 146-163) already emits transactions with account and type headers.
- Recommendation: remove the function. Its documented contract (`emit_qif(out)`) contradicts the `ITransaction` protocol, and the model-based emitter exists. Also remove the imports that become unused (`IO` from line 26; `Callable` from line 21, whose only other use is line 529), and delete `test_emit_qif_transactions_dispatch`, `test_emit_qif_transactions_rejects_object_without_emitter`, and the stubs `OutEmitter`, `TextEmitter`, `SilentObject` (test_match_excel_workflows.py lines 262-323) plus the docstring line 6 reference.
- Regression test: a removal has no behavior to fail before. Recommend the spec state the F4 criterion as "removed; no reference remains" verified by search; if the spec keeps "a regression test that fails before", the test asserts `not hasattr(match_excel, "emit_qif_transactions")`.
- Production file: quicken_helper/controllers/match_excel.py. Output change: none for any production caller. Regression risk: none for GUI, exporters, or controllers (no caller).

### F5 — hash-seed-dependent join order in `extract_string_field_from_rows`

**Defect: real. Verified by reading; the run-to-run difference needs a test to show.**

- Code path: excel_transaction.py lines 190-200 build a `set` and join it. Python string hashing is randomized per process (no `PYTHONHASHSEED` setting found in the repository), so for two or more distinct values the order differs between processes and between xdist workers.
- Caller: `build_transaction_with_splits` (lines 228-231) for `action_chk` and `payee` of multi-row Excel groups. The joined payee feeds payee similarity in matching and the Merge previews.
- Fix: preserve first-seen row order: `values = list(dict.fromkeys(...))`, keeping the strip and empty filtering. The `values and len(values) >= 1` condition reduces to `values`.
- Regression test (needs confirmation): rows with payees `"Zeta"`, `"Alpha"`, `"Mid"`, `"Alpha"` produce `"Zeta | Alpha | Mid"`. Fail-before is probabilistic: the pre-fix run can pass when the set order happens to match. If it passes, record a fail-before exception dossier (`fail-before-exception.<timestamp>.md` under `evidence/regression-testing/`). A deterministic alternative is to shadow the module-global name `set` with `monkeypatch.setattr(excel_transaction, "set", <reversing set>, raising=False)` for the fail-before run only.
- Dependent tests: tests/data_model/excel/test_excel_transaction.py `test_extract_string_field_from_rows_single_distinct_value` and `test_build_transaction_with_splits_maps_memo_and_rationale` use one distinct value and stay valid; docstring lines 5-7 reference the defect.
- Production file: quicken_helper/data_model/excel/excel_transaction.py. Output change: the joined value is in row order. Regression risk: low; matching scores become reproducible.

### F6 — `from_dict` formats its `TypeError` with `src.keys()` on a non-mapping

**Defect: real. Verified by reading.**

- Code path: core_util.py lines 414-418: when `src` is not a string-keyed mapping, the message calls `next(iter(src.keys()), None)`; a list or scalar raises `AttributeError` instead of the intended `TypeError`. For a mapping, the message shows the first key, which may be a string key when a later key is the non-string one.
- Callers: qif_file_parser_emitter.py lines 302, 361, 388, 525, 535, 547 (always dicts); `_convert_dataclass_instance` (lines 148-149) checks `_is_mapping_of_str_any` first. The non-mapping case is reachable only by a direct call.
- Fix: branch on `isinstance(src, Mapping)`; for a non-mapping report `type(src).__name__`; for a mapping report the first non-string key.
- Regression test (needs confirmation by a failing test): `pytest.raises(TypeError, match="string-keyed mapping")` for `from_dict(QSplit, ["Food"])`.
- Dependent tests: tests/utilities/test_core_util_convert_value.py `test_from_dict_rejects_non_string_keys` (lines 273-277; check its `match=` text against the new message) and docstring lines 6-7.
- Production file: quicken_helper/utilities/core_util.py. Output change: exception type and text only. Regression risk: none for GUI, exporters, or controllers.

## Research Question 3: Minor Items and Decisions

| Item | Recommendation | Reason |
|---|---|---|
| F7 dead `dict[K, V]` branch | Resolve now | Verified unreachable by reading: core_util.py step 3 (lines 348-350) handles every target whose origin is `dict`, because quicken_helper/utilities/converters_collection.py line 240 registers `dict: _to_dict`, so step 4 (lines 352-365) never runs and `_coerce_mapping_like` (lines 259-284, its only caller is line 361) is unreachable. No test removes `dict` from `COLLECTION_CONVERTERS` (search under `tests/utilities/`). Delete both, and the imports `Iterable as ABCIterable` and `Mapping as ABCMapping` (lines 16, 18), whose only uses are in `_coerce_mapping_like`. core_util.py is already touched by F6. |
| F8 quadratic `run_filter` | Resolve now | helpers.py lines 156-163 call `mod.filter_by_payee(...)` once per element. `filter_by_payee` (quicken_helper/legacy/qif_writer.py lines 69-78) returns the matching elements in input order, and equality membership selects the same elements, so `return mod.filter_by_payee(tlist_materialized, q, ...)` gives an identical list. helpers.py has no Tk import and serves the Convert flow, so it is not Tk-only code. Test: replace `helpers.mod` through `monkeypatch` with a stub that counts calls; assert one call per query. |
| F9-eq dataclass `ExcelTransaction.__eq__` | Decline | `@dataclass` on excel_transaction.py line 94 generates a field-wise `__eq__` because the class body defines none; it applies only between two `ExcelTransaction` objects (cross-type comparison falls back to `QTransaction.__eq__`). The only production use is `excel_txns.index(e)` in merge_tab.py lines 684 and 746, where the stricter comparison is not harmful. No defect is demonstrated; record as declined. |
| F11 DPI call in `tests/gui_viewers/test_app.py` | Resolve now (test-only) | `test_app_init_builds_tabs` (lines 255-262) constructs `App`, which calls `detect_system_font_scale()` (quicken_helper/gui_viewers/app.py line 41), which on Windows calls `ctypes.windll.user32.GetDpiForSystem` (quicken_helper/gui_viewers/scaling.py lines 24-33). Fix: `monkeypatch.setattr(app_mod, "detect_system_font_scale", lambda: 1.0)` at the import location used by app.py (line 20 imports the name). No production file changes. scaling.py loses the host-dependent coverage of lines 24-33 on Windows; it is unmodified, so the per-file gate does not apply. |
| D1 delete `quicken_helper/gui_viewers/utils.py` | Resolve now | Verified by search: no import of `gui_viewers.utils`, `from .utils`, `from . import utils`, or `import utils` in production or tests; the only mention of `utils` in `*.py`, `*.toml`, `*.cfg`, `*.ini`, `*.json`, `*.yml`, `*.yaml` files is the module's own header comment. Its 14 covered lines come from tests/test_import_side_effects.py, which walks every module with `pkgutil.walk_packages` (line 73) and needs no change. It duplicates csv_profiles.py and helpers.py. |
| D2 `# pragma: no cover` in `category_popout.py` | Resolve now | Lines 9-13 wrap `from quicken_helper.controllers import match_excel as mex` in `try/except Exception` with the pragma. `match_excel` has no optional dependency (pandas is a main dependency, pyproject.toml line 24). Import directly, remove the `if mex is None` guard (lines 69-70), and delete tests/gui_viewers/test_category_popout.py `test_compute_category_sets_without_excel_module` (lines 214-223). The module attribute `mex` remains, so the `monkeypatch.setattr(cp, "mex", ...)` calls at lines 62 and 200 keep working. |
| N1 `C` line emits the enum name | Resolve now, in the F1 task | q_transaction.py line 206 formats `f"...{self.cleared}"`; `EnumClearedStatus` defines no `__str__` or `__format__` (quicken_helper/data_model/interfaces/enum_cleared_status.py), so Python 3.13 writes `CEnumClearedStatus.CLEARED`, which `EnumClearedStatus.from_char` rejects on re-parse. Fix: `self.cleared.value`. Verified by reading; needs a failing test. tests/data_model/q_wrapper/test_qif_transaction.py lines 156-158 avoid this line; update that comment and assert `C*`. Required for the F3 round-trip test. |
| N2 `is_valid` rejects split transactions with a blank category | Resolve now, in the F2 task | q_transaction.py lines 64-69; `apply_excel_splits(..., clear_top_category=True)` (match_excel.py lines 511-512) sets the category to `""` for every transaction that receives splits, so Merge save raises `ValueError` once F2 removes the earlier raise. Fix: accept `self.category != "" or self.splits_exist()`. `test_is_valid_reports_required_fields` (category `""`, no splits) stays False. |
| N3 check number key | Resolve now, in the F2 task | Covered by the `checknum` key of the F2 contract; the legacy writers and CSV profiles read `checknum` (qif_writer.py line 534, csv_profiles.py line 50). |
| N4 ISO dates in QIF output | Decline; follow-up | `to_dict` writes `date` as ISO text and `legacy_write` prints it (`D2025-01-02`); Quicken QIF readers typically expect `m/d'yy`. Behavior is unchanged by this issue and is not part of F1 to F6. |
| Zero-amount transactions | Decline; follow-up | `is_valid` also rejects `amount == 0`, so one zero-amount parsed transaction makes the whole Convert QIF run fail. Out of the issue's scope; record for a follow-up. |

## Research Question 4: Constraints for the Plan

### Coverage of every production file the fixes touch

Figures from the issue #32 final run (`final-qc-pytest.2026-12-02T22-38.md` table, declared identical to the 22-40 run); per-file lines confirmed against `artifacts/python/lcov.info` for core_util.py and category_popout.py (`LF:151 LH:132`, `LF:46 LH:46`, `BRF:16 BRH:15`).

| File | Items | Logical lines (read) | Line coverage | Branch coverage | Below 85% / 75%? |
|---|---|---|---|---|---|
| quicken_helper/data_model/q_wrapper/q_transaction.py | F1, F2, N1, N2 | 270 | 108/108 (100%) | 38/38 (100%) | No |
| quicken_helper/data_model/q_wrapper/q_account.py | F2 | 74 | 38/38 (100%) | 6/6 (100%) | No |
| quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | F3 | 585 | 261/269 (97.0%) | 102/112 (91.1%) | No |
| quicken_helper/controllers/match_excel.py | F4 | 545 | 169/171 (98.8%) | 62/64 (96.9%) | No |
| quicken_helper/data_model/excel/excel_transaction.py | F5 | 285 | 90/90 (100%) | 38/38 (100%) | No |
| quicken_helper/utilities/core_util.py | F6, F7 | 440 | 132/151 (87.4%) | 67/76 (88.2%) | No; smallest line margin (3 lines above 85%) |
| quicken_helper/gui_viewers/helpers.py | F8 | 320 | 171/171 (100%) | 78/78 (100%) | No |
| quicken_helper/gui_viewers/category_popout.py | D2 | 117 | 46/46 (100%) | 15/16 (93.8%) | No |
| quicken_helper/gui_viewers/utils.py | D1 (deleted) | (not read in full) | 14/112 (12.5%) | 0/46 (0%) | Yes; deletion removes it from the denominator, so no per-file gate applies |

- core_util.py projection from lcov: the uncovered lines are 143, 146, 264-282 (11 lines), and 354-362 (6 lines). Deleting F7 removes 19 statements (lines 259 and 353 are covered) and 6 branches (5 uncovered), giving about 130/132 lines and 66/70 branches before the F6 tests, which add a covered branch. Estimate only; confirm with the per-file coverage run.
- Repository totals (estimate): deleting utils.py removes 98 uncovered lines and 46 uncovered branches; F11 removes about 7 host-covered lines of scaling.py on Windows. Totals stay well above 85% / 75% (final run 91.89% / 87.67%).
- Not modified, below threshold, and not to be touched: quicken_helper/gui_viewers/scaling.py (36/124, 5/34), quicken_helper/gui_viewers/app.py (52/59, 1/2), quicken_helper/gui_viewers/convert_tab.py (177/236, 30/58). The F11 fix must stay in the test file.

### File size

No touched production file is at or above 700 lines. qif_file_parser_emitter.py (585) and match_excel.py (545, about 513 after F4) are in the 500-line guidance tier. Test files likely to receive tests are below 500: tests/data_model/q_wrapper/test_qif_transaction_ordering.py (266), tests/controllers/test_match_excel_workflows.py (324, shrinks with F4), tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py (159), tests/gui_viewers/test_app.py (294), tests/gui_viewers/test_category_popout.py (224). tests/gui_viewers/test_merge_tab.py is a baseline file at 1201 lines (`config/file-size-baseline.json`) and must not grow; no item requires editing it.

### Dependencies

No new dependency. `hypothesis` is not installed; no property test is planned (`quality-tiers.yml` does not exist, so no tier requires one).

### Test-placement notes

- F2 stream-level writer test: tests/legacy/ already holds tests/legacy/test_qif_writer_legacy_write.py; a new file named for the integration (for example `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py`) keeps the q_wrapper tests mirrored. Basenames must be unique because `tests/` has no `__init__.py` (issue #32 research, Pre-Mortem).
- F1 merge-flow test belongs in tests/controllers/ next to `apply_excel_splits` tests.

## Research Question 5: Scope Split

Recommendation: one change for issue #34 covering F1 to F6, N1 to N3, F7, F8, F11, D1, and D2, planned in phases (data model emission and serialization; parser; controller and utility cleanup; GUI-adjacent cleanup and test isolation).

- Reasons: F1, F2, N1, and N2 change the same two methods of q_transaction.py and their tests overlap; F3's round-trip test depends on N1 and its serialization on the F2 contract; the "known defect" docstrings in the issue #32 test files (test_qif_transaction_ordering.py, test_io_service_errors.py, test_excel_transaction.py, test_core_util_convert_value.py, test_match_excel_workflows.py, test_qif_value_object_ordering.py, test_qif_file_emit_fallbacks.py) are updated once; one full QA loop and one review cover all items.
- Alternative considered: split F4, F7, F8, F11, D1, and D2 into a second cleanup issue. It reduces review size but adds a second full QA loop and review for low-risk deletions; acceptable if the owner prefers smaller pull requests.
- Expected production-file count: 9 (8 modified, 1 deleted). The direct-mode batch budget allows 3 distinct Python production files per session and worktree, so the orchestrator must select the `large` route; the deletion of utils.py through `git rm` is not a `Write` or `Edit` and does not consume a slot, leaving 8 counted files.

## Numeric Derivation Evidence

### Claim 1: production files touched by the recommended scope = 9

- Complete Family: production files under `quicken_helper/` that the recommended fixes for F1 to F6, N1 to N3, F7, F8, D1, and D2 modify or delete (F11 and test files excluded).
- Exhaustive Search Scope: every item in the table of Research Questions 1 to 3 and every file named in its fix.
- Inclusion Rules: a file whose text changes or that is deleted.
- Exclusion Rules: test files; files read but not changed (io_service.py, qif_writer.py, csv_profiles.py, convert_tab.py, merge_tab.py, q_file.py, scaling.py, app.py).
- Primary Search Strategy or Query Expression: per-item enumeration of the fix text in this document.
- Primary Member Set: q_transaction.py (F1, F2, N1, N2, N3), q_account.py (F2), qif_file_parser_emitter.py (F3), match_excel.py (F4), excel_transaction.py (F5), core_util.py (F6, F7), helpers.py (F8), category_popout.py (D2), utils.py (D1).
- Primary Count: 9.
- Cross-check Search Strategy or Query Expression: per-file enumeration from the coverage table of Research Question 4 (one row per touched file).
- Cross-check Member Set: q_transaction.py, q_account.py, qif_file_parser_emitter.py, match_excel.py, excel_transaction.py, core_util.py, helpers.py, category_popout.py, utils.py.
- Cross-check Count: 9.
- Member-set Comparison: identical sets; the claim is supported.

### Claim 2: production callers of `emit_qif_transactions` = 0

- Complete Family: references to `emit_qif_transactions` in the repository outside `.dev/`.
- Exhaustive Search Scope: the whole working tree, excluding `.dev/`.
- Inclusion Rules: a call or import in `quicken_helper/`.
- Exclusion Rules: the definition itself; tests; archived documentation.
- Primary Search Strategy or Query Expression: Grep pattern `emit_qif_transactions`, glob `!.dev/**`.
- Primary Member Set: definition at match_excel.py line 515; tests at tests/controllers/test_match_excel_workflows.py lines 6, 301, 308, 314, 322; docs/archive/agent-c-summary.archive.md lines 50, 147, 195. Production callers: none.
- Primary Count: 0.
- Cross-check Search Strategy or Query Expression: Grep pattern `\.emit_qif\(|emit_category\(|emit_qif_transactions|\.to_dict\(\)` restricted to `quicken_helper/`, then reading `__all__` of match_excel.py (lines 42-55).
- Cross-check Member Set: within `quicken_helper/`, the only `emit_qif_transactions` match is the definition at line 515; the name is not exported in `__all__`.
- Cross-check Count: 0.
- Member-set Comparison: both searches find no production caller; the claim is supported.

## Testing Implications

- Each of F1, F2, F3, F5, F6, N1, and N2 gets a regression test that fails before its fix; the failing run is recorded under `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/regression-testing/`. F5 may need a fail-before exception dossier; F4 is a removal (see F4).
- Every test uses in-memory data: parser input as strings, writer output through `io.StringIO` and `legacy_write`, CSV writers replaced on `io_service` through `monkeypatch` (as tests/controllers/test_io_service_errors.py does). No temporary files.
- Round-trip test: parse → `emit_qif(with_account=True, with_type=True)` → parse for a bank transaction with and without splits and an investment transaction. Whether the emitted date form `m/d'yy` (q_transaction.py line 168) re-parses needs confirmation by the test.
- Each modified production file is measured per file with `--cov=<dotted.module> --cov-branch --cov-report=json:<path>`; the final QA loop runs the full suite once.

## Rejected Alternatives

- F2 option B (implement only `QAccount.to_dict`): leaves nested dicts in QIF and CSV output.
- F2 option C (route model objects to `emit_qif` in io_service.py): does not remove the need to fix `to_dict` for the Convert tab.
- F4 fix in place (call `t.emit_qif()` and write the string): keeps an unused function whose contract duplicates `QuickenFile.emit_transactions`.
- D2 keep the fallback and test the `except` path: requires re-executing the module with a failing import; the fallback has no purpose because `match_excel` has no optional dependency.

## Automation Feasibility

- Fully automatable; no human step is required. All fixes and tests are file edits and toolchain runs that `atomic-executor` performs (Black, Ruff, Pyright, the pytest launcher). The deletion of utils.py is a `git rm` in the executor's Bash route.
- The orchestrator must select the `large` route because 8 counted Python production files exceed the direct-mode batch budget.
- Facts for the orchestrator to confirm, which this researcher cannot check: that `artifacts/python/lcov.info` was produced by the issue #32 final tree (its core_util.py and category_popout.py totals match the final table), and the UTC stamp of this file.

## Pre-Mortem

- Review checklists: a reviewer may flag tests that still assert the old `to_dict` shape or the `QAccount.to_dict` raise, or docstrings that still cite "known defect F1/F2/F5/F6"; mitigation: the plan names each test and docstring listed under F2, F4, F5, F6, and D2 with its disposition in the task that changes the behavior.
- Coverage: core_util.py is 3 lines above the 85% line floor and every modified file is gated per file; mitigation: the F6 and F7 task deletes the dead branch and adds the F6 tests in the same task, and each task check records per-file JSON coverage for its file.
- Mirror parity: not applicable; no mirrored or bundled harness file is changed and no fact of the execution-environment brief changes. The task-researcher and feature-review agent memory files that cite utils.py or the old thresholds are updated by their owning agents, not by the plan.
- File size: not applicable for production files (largest touched file 585 lines); mitigation for tests: new tests go to new or small test files, and tests/gui_viewers/test_merge_tab.py (baseline 1201) is not edited.
- Test isolation: a fail-before test for F1 that appends to the shared sentinel would corrupt other tests in the same xdist worker, and the F11 and F8 stubs could leak; mitigation: the F1 test asserts identity only, and all replacements use `monkeypatch` at the import location used by the unit (`app_mod.detect_system_font_scale`, `helpers.mod`, `cp.mex`).
- CI-only behavior: the Windows coverage job currently covers scaling.py lines 24-33 through the real DPI call, and string hash seeds differ per process and per xdist worker; mitigation: F11 removes the host call (scaling.py is unmodified, so no per-file gate applies), and the F5 test asserts row order, which no longer depends on the hash seed.
- Evidence: the F4 removal and possibly F5 cannot produce a deterministic failing run; mitigation: the plan records a fail-before exception dossier under `evidence/regression-testing/` for each such item, and every gate artifact carries `Timestamp:`, `Command:`, `EXIT_CODE:`, and `Output Summary:`.
