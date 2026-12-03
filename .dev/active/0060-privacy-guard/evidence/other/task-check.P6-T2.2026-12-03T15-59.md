# task-check.P6-T2

Timestamp: 2026-12-03T15-59
Command: sh SCRATCH/issue-60-pincheck.sh
EXIT_CODE: 0
Output Summary: Files: .github/workflows/ci.yml (full-run-marker needs). Test selection: no selected tests. full-run-marker needs holds six ids, privacy-scan after desktop-package-smoke. Pin check passes; actionlint exit 0.

## Output (p6t2-pin, last 9 lines, sanitized)

```text
Every action reference is pinned to a full commit SHA.
actionlint exit=0
secret references (line: key):
354: PRIVACY_DENY_PATTERNS
361: PRIVACY_DENY_PATTERNS
fetch-depth 0 lines: 1
pull_request condition lines: 2
full-run-marker needs:     needs: [workflow-lint, static-checks, quality-checks, typescript-checks, desktop-package-smoke, privacy-scan]
ci-required-gate needs: 
```
