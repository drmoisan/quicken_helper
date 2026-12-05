# Final QC - Python Static - Issue 66 [P6-T1]

Timestamp: 2026-12-05T12-32
Command: `sh SCRATCH/issue-66-final-static.sh` (Python steps: `env -u VIRTUAL_ENV poetry run black --check .`; `env -u VIRTUAL_ENV poetry run ruff check --no-fix`; `env -u VIRTUAL_ENV poetry run pyright`; `env -u VIRTUAL_ENV poetry check --lock`)
EXIT_CODE: 0
Output Summary: all four steps exit 0 with 0 findings in one pass on the tree at the branch head. Black: `358 files would be left unchanged.` Ruff: `All checks passed!` Pyright: `0 errors, 0 warnings, 0 informations`. `poetry check --lock` exit 0; it prints one configuration warning about `[project.dependencies]` that is unrelated to the lock file and does not change the exit code.

| Step | Command | Exit code | Finding count | Result line |
|---|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 | `358 files would be left unchanged.` |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 | `All checks passed!` |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 | `0 errors, 0 warnings, 0 informations` |
| Lock check | `env -u VIRTUAL_ENV poetry check --lock` | 0 | 0 | exit 0; one pre-existing `[project.dependencies]` configuration warning |

No step rewrote a file. Loop pass: 1.
