# Defect Note P3-T1

Timestamp: 2026-12-02T22-08
Command: none (review of the test design against research finding F6)
EXIT_CODE: 0
Output Summary: `core_util` tests avoid the path of F6; no test asserts a defective result.

- Test file: `tests/utilities/test_core_util_convert_value.py`.
- F6 (`from_dict` with a dataclass target and a non-mapping source raises `AttributeError` while formatting its `TypeError` message, because it calls `src.keys()`): skipped path is `from_dict(<dataclass>, <non-mapping>)`. `test_from_dict_rejects_non_string_keys` uses a mapping with a non-string key, which formats the message correctly.
