# scope-check

Timestamp: 2026-12-03T16-06
Command: python SCRATCH/issue-60-scope.py (git diff --name-only BASE, git status --porcelain, git diff --cached --name-only, git diff --stat BASE over never-edited files, logical line counts, duplicate basenames, import and noqa greps, purity greps, omit/exclude diff)
EXIT_CODE: 1
Output Summary: Result: one acceptance item NOT met; [P8-T3] left unchecked.
NOT met: scripts/privacy/rules.py has 713 logical lines (target: below 500); see execution-stop.2026-12-03T15-43.md. The other three modules are below 500 (292, 218, 405); every code and test file is at most 800 lines.
Scope: after excluding 15 out-of-scope paths (.claude/agent-memory/, .dev/epics/), 34 paths outside FEATURE changed; 33 are the Staging feature paths; 1 extra path, .dev/potential/promoted/2026-12-03-privacy-guard.md, was committed on the branch by the orchestrator before execution (not an executor edit). Staged list holds no out-of-scope path. Never-edited diff (config/file-size-baseline.json, jest.config.cjs, .push-down-manifest.json, AGENTS.md, package.json, package-lock.json, poetry.lock) is empty.
The two push-down record JSON files exceed 800 lines (5653, 5589); they are pre-existing data records whose two path values were replaced in place, not code files, and are not in config/file-size-baseline.json.
No duplicate test basename. Every scripts/privacy import is standard library or scripts.privacy. noqa: exactly one, sources.py, S603 pre-authorized form. Purity greps: 2 hits, both docstring words (test_privacy_cli.py docstring naming os.environ, where the test uses monkeypatch.setenv; a pre-existing docstring word 'requests' in test_sidecar_context.py); no violation. No added omit or exclude line in pyproject.toml or jest.config.cjs.

## Output (p8t3-scope, last 45 lines, sanitized)

```text
## Changed paths vs BASE (committed + working tree + untracked)
changed paths total: 103 out-of-scope excluded: 15
changed outside FEATURE: 34
unexpected (not in Staging): ['.dev/potential/promoted/2026-12-03-privacy-guard.md']
staging paths without change: []
staged out-of-scope paths: []
## Never-edited diff vs BASE
diff --stat lines: 0
## Logical line counts
artifacts/claude-customizations/push-down-20261202T122632Z.json 5653
artifacts/claude-customizations/push-down-20261202T125222Z.json 5589
.gitignore 30
pyproject.toml 123
scripts/__init__.py 1
scripts/privacy/__init__.py 1
scripts/privacy/rules.py 713
scripts/privacy/sources.py 292
scripts/privacy/baseline.py 218
scripts/privacy/check_private_data.py 405
tests/scripts/privacy/test_privacy_rules.py 798
tests/scripts/privacy/test_privacy_sources.py 287
tests/scripts/privacy/test_privacy_baseline.py 192
tests/scripts/privacy/test_privacy_cli.py 670
config/privacy-baseline.json 26
.github/workflows/ci.yml 391
.pre-commit-config.yaml 42
tests/controllers/test_transfer_guard.py 115
desktop/renderer/merge/rowFormat.ts 234
tests/desktop/renderer/merge/rowFormat.test.ts 346
tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx 79
tests/sidecar/test_sidecar_context.py 257
files above 800: ['artifacts/claude-customizations/push-down-20261202T122632Z.json', 'artifacts/claude-customizations/push-down-20261202T125222Z.json']
module scripts/privacy/rules.py 713 NOT below 500
module scripts/privacy/sources.py 292 below 500
module scripts/privacy/baseline.py 218 below 500
module scripts/privacy/check_private_data.py 405 below 500
## Duplicate test basenames
duplicates: []
## Imports of scripts/privacy
non-standard imports: []
noqa count: 1 ['sources.py:133'] S603 form: True
## Purity and determinism greps in new and changed test files
hits: ['tests/scripts/privacy/test_privacy_cli.py:652', 'tests/sidecar/test_sidecar_context.py:211']
## Coverage omit/exclude changes vs BASE
added omit/exclude lines: []
```
