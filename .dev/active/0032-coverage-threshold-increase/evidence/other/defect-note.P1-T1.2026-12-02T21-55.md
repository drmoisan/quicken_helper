# Defect Note P1-T1

Timestamp: 2026-12-02T21-55
Command: none (review of the test design against the spec `## Known Defects (Follow-ups)`)
EXIT_CODE: 0
Output Summary: Tests for `QTransaction` avoid the paths of F1 and F2; no test asserts a defective result.

- Test file: `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`.
- F1 (`_MISSING_SPLITS` truthiness in `emit_category` and `emit_qif`): skipped path is emission of a transaction built without explicit `splits`. Every emitted or compared transaction passes explicit `splits` through `make_txn`; the only sentinel-default transaction (`QTransaction()` in `test_splits_exist_distinguishes_explicit_splits`) is used for `splits_exist` only, which reports the sentinel correctly.
- F2 (`QTransaction.to_dict` raises for a non-default account; `splits` serialized with `str(list)`): skipped paths are `to_dict` with a non-default account and any assertion on the `splits` value. `test_to_dict_with_default_account_serializes_fields` uses the default account and asserts other keys only.
