# Task Check P1-T4

Timestamp: 2026-12-02T22-00
Command: sh SCRATCH/issue-32-taskcheck.sh quicken_helper.data_model.q_wrapper.q_split,quicken_helper.data_model.q_wrapper.q_tag,quicken_helper.data_model.q_wrapper.q_account,quicken_helper.data_model.q_wrapper.q_category,quicken_helper.data_model.q_wrapper.qif_header tests/data_model/q_wrapper/test_qif_value_object_ordering.py
EXIT_CODE: 0
Output Summary: Black 0 (1 file would be left unchanged); Ruff 0 (All checks passed!); Pyright 0 (0 errors); pytest 0 (24 passed). Informational coverage for this selection: q_split 51/52 lines, q_tag 31/31, q_account 35/38, q_category 32/35, qif_header 24/25; the remaining misses (`qif_entry` and `emit_qif` text methods, the split no-tag/no-memo branches) are covered by the existing q_wrapper tests.

- First pass: Black check exit 1; `poetry run black` applied, a `QTag.emit_qif` test added (lines 31-33 had no existing test), and the check restarted from step 1.
- Changed files: `tests/data_model/q_wrapper/test_qif_value_object_ordering.py` (new).
- Selection: S4 (the file itself). Rule: a new test file selects itself; no production file changed.
