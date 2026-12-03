# Dependency Check ([P1-T1])

Timestamp: 2026-12-03T04-56
Command: env -u VIRTUAL_ENV poetry add --group dev hypothesis; append `/.hypothesis/` to .gitignore; sh SCRATCH/issue-42-depcheck.sh (git diff BASE -- pyproject.toml; python SCRATCH/issue-42-lockdiff.py SCRATCH/issue-42-base-poetry.lock poetry.lock; env -u VIRTUAL_ENV poetry check --lock; env -u VIRTUAL_ENV poetry run python SCRATCH/issue-42-hypothesis-version.py; grep of the ci.yml install lines; git diff BASE -- .gitignore; git check-ignore -v .hypothesis/constants)
EXIT_CODE: 0
Output Summary: owner-authorization precondition met (`evidence/other/owner-authorization-hypothesis.2026-12-03T04-29.md`). `poetry add` resolved `^6.170.27` and installed 2 packages with 0 updates and 0 removals. The pyproject diff adds exactly one line in `[tool.poetry.group.dev.dependencies]`. The lock comparer prints `ADDED` lines only (hypothesis 6.170.27, sortedcontainers 2.4.0) and no `REMOVED` or `CHANGED` line; the only removed lock line is the old `content-hash`. `poetry check --lock` exits 0 (one pre-existing Poetry warning about `[tool.poetry.dependencies]` versus `[project.dependencies]`, unrelated to this change). The import script prints `hypothesis 6.170.27` and exits 0. The `.gitignore` diff adds exactly `/.hypothesis/` and removes no line; `git check-ignore -v .hypothesis/constants` exits 0 naming `.gitignore` and `/.hypothesis/`. Task check (selection `tests/test_import_side_effects.py`): 1 passed; `git status --porcelain` lists no `.hypothesis` path.

BASE: merge base of origin/main and HEAD.

## git diff BASE -- pyproject.toml

```diff
@@ -13,6 +13,7 @@ pandas-stubs = "^2.3.2.250827"
 viztracer = "^1.0.4"
 pytest-cov = "^7.0.0"
 pytest-xdist = "^3.8.0"
+hypothesis = "^6.170.27"
 
 [tool.poetry.group.lint.dependencies]
 black = "25.1.0"
```

## Lock comparer output (base lock vs current lock)

```text
ADDED hypothesis 6.170.27
ADDED sortedcontainers 2.4.0
```

Removed lock lines: `content-hash = "797e5373..."` (replaced by the new hash). `git diff --stat BASE -- poetry.lock`: 127 insertions, 1 deletion.

## poetry check --lock

```text
Warning: [tool.poetry.dependencies] is set but [project.dependencies] is not and 'dependencies' is not in [project.dynamic]. ...
LOCK_EXIT=0
```

The warning is emitted on the base tree as well; it concerns the existing runtime dependency declaration and is not changed by this task.

## Installed version (AC-32)

```text
hypothesis 6.170.27
VERSION_EXIT=0
```

## ci.yml install lines

```text
.github/workflows/ci.yml: run: poetry install --with dev,lint --no-interaction   (static job)
.github/workflows/ci.yml: run: poetry install --with dev --no-interaction        (test job)
```

Both install the development group, so CI installs `hypothesis` for Pyright and pytest without a workflow change.

## git diff BASE -- .gitignore

```diff
@@ -19,6 +19,7 @@ __pycache__/
 /coverage.xml
 /htmlcov/
 /.pytest_cache/
+/.hypothesis/
 /pyright.log
 /pyright_errors.txt
 /gui_errors.txt
```

## git check-ignore -v .hypothesis/constants

```text
.gitignore:22:/.hypothesis/	.hypothesis/constants
CHECK_IGNORE_EXIT=0
```

## Task check

Black, Ruff, and Pyright on `tests/test_import_side_effects.py`: exit 0 each. Launcher pytest of `tests/test_import_side_effects.py`: 1 passed, exit 0. `.hypothesis` lines in `git status --porcelain`: 0.
