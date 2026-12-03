Timestamp: 2026-12-03T07-43
Command: sh SCRATCH/issue-47-taskcheck.sh quicken_helper.sidecar.framing,quicken_helper.sidecar "quicken_helper/sidecar/__init__.py quicken_helper/sidecar/framing.py tests/sidecar/test_sidecar_framing.py" tests/sidecar/test_sidecar_framing.py tests/test_import_side_effects.py
EXIT_CODE: 0
Output Summary:
- Changed files (new): quicken_helper/sidecar/__init__.py, quicken_helper/sidecar/framing.py, tests/sidecar/test_sidecar_framing.py.
- Selection rule: files under tests/ matching the sidecar token `quicken_helper.sidecar` (tests/sidecar/test_sidecar_framing.py), plus the created test file, plus tests/test_import_side_effects.py.
- Black check exit 0 (3 files would be left unchanged); Ruff --no-fix exit 0 (All checks passed!); Pyright exit 0 (0 errors).
- Pytest selection: 21 passed, 0 failed; exit 0 (the nine named framing tests, test_error_names_match_d4 parametrized over the 12 codes).
- Informational coverage: quicken_helper/sidecar/framing.py 86/86 statements, 10/10 branches, no missing line; quicken_helper/sidecar/__init__.py 4/4.
- Basename uniqueness: Glob tests/**/test_sidecar_framing.py returned no match before creation.
