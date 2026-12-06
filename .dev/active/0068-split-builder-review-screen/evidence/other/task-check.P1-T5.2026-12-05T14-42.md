# Task Check — P1-T5

Timestamp: 2026-12-05T14-42
Command: env -u VIRTUAL_ENV poetry run black -q quicken_helper/splits tests/splits; sh SCRATCH/issue-68-static.sh quicken_helper/splits/builder.py quicken_helper/splits/fingerprint.py tests/splits/test_builder.py tests/splits/test_builder_properties.py tests/splits/test_fingerprint.py; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/splits/test_builder.py tests/splits/test_builder_properties.py tests/splits/test_fingerprint.py
EXIT_CODE: 0
Output Summary: Black rewrote three test files once, then `black --check` 0; Ruff 0 findings; Pyright 0 errors; pytest 40 passed / 0 failed, including every named test and the three Hypothesis properties of the task. Every module under `quicken_helper/splits/` is below 500 lines (largest: model.py 462, builder.py 442).

## Changed files

- quicken_helper/splits/builder.py (new)
- quicken_helper/splits/fingerprint.py (new)
- tests/splits/test_builder.py (new)
- tests/splits/test_builder_properties.py (new)
- tests/splits/test_fingerprint.py (new)

## Selection

Rule: mirrored test files of each changed production file plus test files that import it. `tests/splits/test_builder.py` and `tests/splits/test_builder_properties.py` (builder) and `tests/splits/test_fingerprint.py` (fingerprint); no other test module imports either module.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <five files>` | 0 (after one `black` rewrite) |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <five files>` | 0 (`All checks passed!`) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <five files>` | 0 (0 errors) |
| Tests | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/splits/test_builder.py tests/splits/test_builder_properties.py tests/splits/test_fingerprint.py` | 0 (40 passed) |
| File size | `wc -l quicken_helper/splits/*.py` | 0 (every module below 500 lines) |

## Note

A debugging coverage run over `tests/splits` (not a gate and not coverage evidence) showed 141 passed; the one partial branch is the exhaustive `match` fall-through in `components.py`.
