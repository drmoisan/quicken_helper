# Final QC: Python Static Stages

Timestamp: 2026-12-03T05-36
Command: sh SCRATCH/issue-42-static.sh full lock (poetry run black --check .; poetry run ruff check --no-fix; poetry run pyright; poetry check --lock), each run as `env -u VIRTUAL_ENV poetry ...` from the repository root
EXIT_CODE: 0
Output Summary: one clean pass, with every step at exit 0 and no file rewritten. Black reports "174 files would be left unchanged."; Ruff reports "All checks passed!"; Pyright reports "0 errors, 0 warnings, 0 informations"; `poetry check --lock` exits 0.

| Step | Command | Exit code | Findings |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 files would be reformatted (174 unchanged) |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` (no path argument) | 0 | 0 findings |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` (`pyproject.toml` configuration, strict) | 0 | 0 errors, 0 warnings, 0 informations |
| Lock consistency | `env -u VIRTUAL_ENV poetry check --lock` | 0 | 0 errors; the warning about `[tool.poetry.dependencies]` versus `[project.dependencies]` also appears at baseline (`FEATURE/evidence/qa-gates/dependency-check.2026-12-03T04-56.md`) |

- Stages 4 and 6 (architecture-boundary and contract checks): the repository defines none.
- The full test stage is recorded separately in `final-qc-pytest.<timestamp>.md` ([P4-T2]).
- Before this pass, intent comments were added above the comprehensions that the commenting rule covers in the new modules. The pass above runs on the tree that contains those comments.
