# Fail-Before: F2 ([P1-T7])

Timestamp: 2026-12-02T23-55
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/q_wrapper/test_qif_transaction_to_dict.py tests/data_model/q_wrapper/test_qif_value_object_ordering.py -rA --cov=quicken_helper.data_model.q_wrapper.q_transaction --cov=quicken_helper.data_model.q_wrapper.q_account --cov-branch --cov-report=term-missing
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 8 failed, 25 passed on the tree before the F2 fix (after [P1-T6]). Four failures are NotImplementedError from `QAccount.to_dict`; four are AssertionError from the nested-dict and `str(list)` serialization. As the plan expects, the `UNKNOWN` case of `test_to_dict_cleared_forms` passes (UNKNOWN equals `_MISSING_CLEARED`), and `test_to_dict_split_transaction_with_blank_category` passes after [P1-T6] (AC-4, AC-5, AC-6, AC-7 fail-before).

## Failing tests

| Node ID | Exception | Observed |
|---|---|---|
| tests/data_model/q_wrapper/test_qif_transaction_to_dict.py::test_to_dict_returns_flat_record_for_named_account | NotImplementedError | `QAccount.to_dict is not implemented yet` |
| tests/data_model/q_wrapper/test_qif_transaction_to_dict.py::test_to_dict_serializes_splits_as_mappings | AssertionError | `splits` is the text `[QSplit(category='Food', ...)]` |
| tests/data_model/q_wrapper/test_qif_transaction_to_dict.py::test_to_dict_cleared_forms[EnumClearedStatus.RECONCILED-R] | AssertionError | `cleared` is `{'type': 'ClearedStatus', 'value': 'R'}` |
| tests/data_model/q_wrapper/test_qif_transaction_to_dict.py::test_to_dict_cleared_forms[EnumClearedStatus.NOT_CLEARED-None] | AssertionError | `cleared` is `{'type': 'ClearedStatus', 'value': 'N'}`, expected absent |
| tests/data_model/q_wrapper/test_qif_transaction_to_dict.py::test_to_dict_security_keys_only_when_security_exists | AssertionError | `security` is `{'name': 'ACME', 'price': '10', 'quantity': '3'}` |
| tests/data_model/q_wrapper/test_qif_transaction_to_dict.py::test_legacy_write_prints_flat_record | NotImplementedError | `QAccount.to_dict is not implemented yet` |
| tests/data_model/q_wrapper/test_qif_value_object_ordering.py::test_qaccount_to_dict_serializes_fields[defaults-omitted] | NotImplementedError | `QAccount.to_dict is not implemented yet` |
| tests/data_model/q_wrapper/test_qif_value_object_ordering.py::test_qaccount_to_dict_serializes_fields[all-fields] | NotImplementedError | `QAccount.to_dict is not implemented yet` |

## Passing new tests (expected)

- test_to_dict_cleared_forms[EnumClearedStatus.UNKNOWN-None]
- test_to_dict_split_transaction_with_blank_category

## Note

`test_to_dict_split_transaction_with_blank_category` asserts that `to_dict` does not raise and returns `category` `""` and `amount` `-5` (AC-14). A first draft also asserted the `splits` shape, which belongs to AC-5 and is already asserted by `test_to_dict_serializes_splits_as_mappings`; that assertion was removed before this recorded run so that the test matches the plan's definition.
