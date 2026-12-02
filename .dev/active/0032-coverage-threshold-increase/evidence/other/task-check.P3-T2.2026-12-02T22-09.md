# Task Check P3-T2

Timestamp: 2026-12-02T22-09
Command: sh SCRATCH/issue-32-taskcheck.sh quicken_helper.utilities.converters_scalar tests/utilities/test_converters_scalar_edges.py
EXIT_CODE: 0
Output Summary: Black 0 (1 file would be left unchanged); Ruff 0 (All checks passed!); Pyright 0 (0 errors); pytest 0 (20 passed). Informational coverage for this selection alone: converters_scalar.py 147/206 lines; the remaining misses are covered by the existing `tests/utilities/test_converters_scalar.py` or are research class D lines (147, 338-342, 369, 381-382).

- Changed files: `tests/utilities/test_converters_scalar_edges.py` (new). `tests/utilities/test_converters_scalar.py` is not edited.
- Selection: S10 (the file itself). Rule: a new test file selects itself; no production file changed.
- `_ALLOW_BOOL_TO_INT` is changed only through `monkeypatch.setattr`.
