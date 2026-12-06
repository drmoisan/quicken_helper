# Task Check [P1-T1]

Timestamp: 2026-12-04T23-27
Command: sh SCRATCH/issue-64-taskcheck.sh py "quicken_helper/orders tests/orders" "tests/orders"
EXIT_CODE: 0
Output Summary: black 0 (7 files unchanged after one `black` apply of 2 test files), ruff 0 (All checks passed!), pyright 0 (0 errors), pytest selection 153 passed, 0 failed.

- Changed files: quicken_helper/orders/__init__.py, model.py, invariants.py; tests/orders/strategies.py, test_model.py, test_invariants.py, test_model_properties.py (all new).
- Selection rule: mirrored test files of each changed production file (tests/orders/); no existing test imports the new modules.
- Steps: black --check (0), ruff check --no-fix (0), pyright (0), launcher pytest tests/orders (0).
- Informational coverage of the selection (not a gate): invariants.py 100% line / 100% branch; model.py 100% / 100%.
