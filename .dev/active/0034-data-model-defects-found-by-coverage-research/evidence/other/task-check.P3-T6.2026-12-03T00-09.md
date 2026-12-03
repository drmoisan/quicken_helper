# Task Check [P3-T6] (F6 fix, F7 deletion)

Timestamp: 2026-12-03T00-09
Command: sh SCRATCH/issue-34-taskcheck.sh (Black check, Ruff --no-fix, Pyright on the changed files; launcher pytest of S-CORE with --cov=quicken_helper.utilities.core_util --cov-branch --cov-report=term-missing --cov-report=json); grep -rn _coerce_mapping_like quicken_helper tests --include=*.py
EXIT_CODE: 0
Output Summary: Black 0 (2 files unchanged), Ruff 0 (All checks passed!; no unused import), Pyright 0 (0 errors); pytest 121 passed, 0 failed, including `test_from_dict_rejects_non_mapping_source`, `test_from_dict_names_first_non_string_key`, and the unchanged `test_from_dict_rejects_non_string_keys`. Grep for `_coerce_mapping_like` under quicken_helper/ and tests/ returned no match (exit 1).

## Per-file JSON figures: quicken_helper.utilities.core_util

| Metric | Covered | Total | Percent | Threshold | Result |
|---|---|---|---|---|---|
| Lines | 135 | 139 | 97.1% | 85% | pass |
| Branches | 67 | 70 | 95.7% | 75% | pass |

Missing lines 45, 141, 144, 187 are pre-existing (outside the edited regions).

- Changed files: quicken_helper/utilities/core_util.py (`from_dict` raises with `_string_keyed_mapping_error`, which branches on `isinstance(src, Mapping)`, keeps the prefix `from_dict expects string-keyed mapping for <class>`, and names `type(src).__name__` or the first non-string key; the unreachable `dict[K, V]` step of `convert_value`, the function `_coerce_mapping_like`, and the imports `Iterable as ABCIterable` and `Mapping as ABCMapping` used only by them are deleted), tests/utilities/test_core_util_convert_value.py (F6 docstring sentence).
- Selection rule: S-CORE, test files matching the Grep tokens `core_util`, `from_dict`, `convert_value`.
- Selection: tests/utilities/test_core_util_convert_value.py, tests/controllers/test_match_session_internals.py, tests/utilities/test_data_conversion.py, tests/utilities/test_converters_collection_edges.py, tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py, tests/utilities/test_core_utilities.py, tests/utilities/test_from_dict.py, tests/utilities/test_convert_value.py, tests/controllers/test_match_session_apply_updates_unit.py, tests/controllers/test_match_session_unit_methods.py, tests/controllers/test_match_session.py.
- Scratch note: the task-check script wrote its JSON report under an MSYS-style path that Python resolved outside SCRATCH; the script now passes the Windows form of the SCRATCH path, and the stray file was removed.
