# Preflight Fixes — Issue #32

Timestamp: 2026-12-02T21-49
Plan: .dev/active/0032-coverage-threshold-increase/plan.2026-12-02T16-22.md
Mode: single-pass preflight (DIRECTIVE: PREFLIGHT VALIDATION ONLY); task text only, no task added, removed, or reordered.

## Fixes

1. `## Execution Terms` defect rule | citation correction | The spec `## Known Defects (Follow-ups)` lists F1 to F5 and F11; F6 is a research finding. The citation now reads "spec F1 to F5 and F11, plus research finding F6".
2. [P1-T1] | defect-rule alignment | `QTransaction.to_dict` serializes `splits` with `str(list)` (research F2). Added that no assertion covers the `splits` value, so the test cannot assert the defective serialization.
3. [P1-T3] | test design clarification | `QuickenFile.to_dict` calls `to_dict()` on each account, and `QAccount.to_dict` raises `NotImplementedError` by design. `test_to_dict_serializes_sections` now names stub tags, categories, accounts, and transactions.
4. [P1-T5] | stale test name | `EnumClearedStatus.to_dict` returns `{"type": "ClearedStatus", "value": <value>}`, not the member name. Renamed `test_to_dict_returns_member_name` to `test_to_dict_returns_type_and_value`.
5. [P3-T1] | stale test name | `from_dict` with a non-type target delegates to `convert_value` and does not raise. Renamed `test_from_dict_rejects_non_type_target` to `test_from_dict_delegates_non_type_target_to_convert_value`.
6. [P3-T3] | test design clarification | The missed `raise` in `read_excel_df` runs only for a `TypeError` whose message lacks `sheet_name`. The reader stub now raises that exception.
7. [P4-T1] | conflict with the plan's own private-name rule | `test_split_amount_conversion_failure` targets `_txn_amount`, which no public function calls (exported only by its private name). The plan rule "private names are not imported; paths reachable only through private names are left uncovered" applies, so the test name was removed and the path is recorded as uncovered.
8. [P4-T3] | defect-rule alignment | `_normalize_txn` routes `ITransaction` rows through `QTransaction.to_dict`. Added that no assertion covers a serialized `splits` value (research F2).
9. [P5-T1] | seam citation | `run_probe` reads its input through `read_bytes` and writes through `ensure_dir`, `write_bytes`, and `write_text`. The task now names all four module seams instead of "file writes".
10. [P5-T2] | test isolation | `write_qif` with the default `ensure_parent=True` calls the real `Path.mkdir` through `_open_for_write`. Every `write_qif` call now passes `ensure_parent=False`; the `ensure_parent=True` path is already covered by existing tests (research reports the missed branch is the `False` path).
11. [P7-T4] | AC-10 verification alignment | Spec AC-10 names unpatched `open(` in its verification. The task now lists each `open(` match in the created files and the added lines of the extended files, and the acceptance requires each to be a fake-path call or a patched module-level `open`.

## Not Changed (recorded for the orchestrator)

- [P7-T7] depends on the policy-audit, code-review, and feature-audit templates being staged under `SCRATCH/templates/` before execution; `.dev/templates/policy_audit/` and no other template copy exists in this repository. The plan states the stop condition; this is an orchestrator precondition, not a plan defect.
