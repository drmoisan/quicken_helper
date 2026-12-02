# data-model-defects-found-by-coverage-research (Issue #34)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Promoted -> .dev/active/0034-data-model-defects-found-by-coverage-research/ (Issue #34)
- Source: `.dev/active/0032-coverage-threshold-increase/research/2026-12-02T21-30-coverage-threshold-increase-research.md`, `## Research Question 5`

- Issue: #34
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/34
- Last Updated: 2026-12-02
- Work Mode: full-bug

## Problem / Why

The coverage research for issue #32 read the uncovered branches of the data model, controllers, and utilities and reported the findings below. Each is a finding from code reading; none was confirmed by running code. Issue #32 adds tests only and does not fix them. Each item should be confirmed with a failing test before it is fixed, and items may be promoted separately.

- F1 (likely defect): `QTransaction.splits` defaults to the shared non-empty sentinel `_MISSING_SPLITS`, and `emit_category` and `emit_qif` in `quicken_helper/data_model/q_wrapper/q_transaction.py` test truthiness instead of calling `splits_exist()`. A transaction without explicit splits emits `L--Split--` and a sentinel split line. Parsed non-split transactions are affected on re-emit. The sentinel list is shared mutable state across instances.
- F2 (defect): `QTransaction.to_dict` calls `to_dict()` on any `IToDict` field that differs from its default; `QAccount.to_dict` in `quicken_helper/data_model/q_wrapper/q_account.py` raises `NotImplementedError`, so `to_dict` raises for every transaction with a non-default account. `splits` is serialized with `str(list)`. `io_service._normalize_txn` routes `ITransaction` objects through this method.
- F3 (defect): investment security fields are parsed into `QTag` and stored under the key `_security` in `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, which is not a `QTransaction` field; `from_dict` ignores it, so the security data is discarded.
- F4 (defect, no callers): `emit_qif_transactions` in `quicken_helper/controllers/match_excel.py` calls `emit_qif(out)`, which for `QTransaction` binds `out` to `with_account` and discards the returned string, so nothing is written.
- F5 (determinism defect): `extract_string_field_from_rows` in `quicken_helper/data_model/excel/excel_transaction.py` joins a `set` of strings; for more than one distinct value the order depends on the string hash seed and differs between processes.
- F6 (defect): `from_dict` in `quicken_helper/utilities/core_util.py` with a dataclass target and a non-mapping source raises `AttributeError` while formatting its `TypeError` message (`src.keys()`).
- F7 (dead code): the `dict[K, V]` branch of `convert_value` and `_coerce_mapping_like` in `quicken_helper/utilities/core_util.py` appear unreachable.
- F8 (performance): `apply_multi_payee_filters.run_filter` in `quicken_helper/gui_viewers/helpers.py` re-evaluates `mod.filter_by_payee(...)` once per element inside a comprehension (quadratic).
- F9 (test isolation): `tests/gui_viewers/test_app.py` reaches the real Windows DPI call through `App()`, so the test depends on the host.
- F10 (decision): `quicken_helper/gui_viewers/utils.py` is not imported by any production module and may be deleted; `quicken_helper/gui_viewers/category_popout.py` carries a `# pragma: no cover`, which conflicts with the coverage exclusion policy.

## Expected Behavior

- F1: a transaction without splits emits its category line and no split lines.
- F2: `to_dict` returns a dictionary for a transaction with an account; splits serialize as structured data.
- F3: investment security fields survive a parse.
- F4: `emit_qif_transactions` writes the emitted text to the output stream, or the function is removed if it has no use.
- F5: the joined value has a deterministic order.
- F6: the `TypeError` is raised with a correct message.
- F7 to F10: dead code removed or justified; filter evaluated once; the test replaces the DPI seam; the unused module and the pragma are resolved.

## Acceptance Criteria (early draft)

- [ ] Each of F1 to F6 has a regression test that fails before its fix and passes after it.
- [ ] No behavior relied on by the GUI flows changes other than the corrected defects; the QIF round-trip tests pass.
- [ ] F7 to F10 are each either resolved or recorded as declined with a reason.
- [ ] Changed files meet the coverage thresholds stated in `CLAUDE.md`.

## Constraints & Risks

- F1 and F2 change emitted or serialized output; exporters and the merge flow depend on that output and need review.
- Some items touch code that the planned replacement of the Tk interface may retire (F8, F9, F10).

## Next Step

- [ ] Promote to GitHub issue (bug report template), optionally one issue per item
- [ ] Create the active bug folder from the template
