# Fail-Before: F6 ([P3-T5])

Timestamp: 2026-12-03T00-08
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/utilities/test_core_util_convert_value.py -rA --cov=quicken_helper.utilities.core_util --cov-branch --cov-report=term-missing
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 2 failed, 23 passed on the tree before the F6 fix. The non-mapping test fails with AttributeError (`'list' object has no attribute 'keys'`) and the first-non-string-key test fails with AssertionError, as the plan expects (AC-12 fail-before).

## Failing tests

| Node ID | Exception | Observed |
|---|---|---|
| tests/utilities/test_core_util_convert_value.py::test_from_dict_rejects_non_mapping_source | AttributeError | `'list' object has no attribute 'keys'` raised from the `TypeError` message construction in `from_dict` |
| tests/utilities/test_core_util_convert_value.py::test_from_dict_names_first_non_string_key | AssertionError | message is `from_dict expects string-keyed mapping for QSplit (got keys like 'category')`; `7` is not named |
