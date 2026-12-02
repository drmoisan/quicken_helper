# Scope Check (AC-16, AC-17, AC-23, AC-24)

Timestamp: 2026-12-02T13-33
Task: [P4-T5]
Command: sh SCRATCH/issue-22-scope-check.sh (git diff --name-only BASE -- quicken_helper tests; git status --porcelain -- quicken_helper tests; git diff --name-only TSPACK with git status --porcelain through SCRATCH/issue-22-check-manifest.py; git diff --name-only BASE for the TypeScript pack files; logical line counts of covered-extension files in git diff --name-only BASE and git status --porcelain; existence tests)
EXIT_CODE: 0
Output Summary:
- BASE = 6185eaef8089655a6176225b5fadd6885dd9f9c4; TSPACK = 9550ea33d6695538819374367c2e8333548a7ef8 (`evidence/baseline/branch-refs.2026-12-02T13-16.md`).
- AC-23: `git diff --name-only BASE -- quicken_helper tests` printed nothing; `git status --porcelain -- quicken_helper tests` printed nothing.
- AC-24: 72 changed paths (union of `git diff --name-only TSPACK` and `git status --porcelain --untracked-files=all`) checked against 706 keys of `.push-down-manifest.json`: `MANIFEST_HITS 0`; `.push-down-manifest.json` is not listed. `.claude/rules/typescript.md`, `.claude/rules/typescript-suppressions.md`, and `.claude/agents/typescript-engineer.md` are present in `git diff --name-only BASE`. `artifacts/claude-customizations/push-down-20261202T125222Z.json` is tracked.
- AC-16: no file with a covered extension (`.py .ps1 .psm1 .ts .tsx .js .cjs .mjs .cs .sh .bats`) appears in `git diff --name-only BASE` or `git status --porcelain` (`COVERED_FILE_COUNT 0`), so none exceeds 800 logical lines; neither `tests/gui_viewers/test_merge_tab.py` nor `quicken_helper/gui_viewers/merge_tab.py` is listed; `config/file-size-baseline.json` is absent.
- AC-17: `.github/drm-copilot/ci-required-checks.json` is absent.
- Git printed informational LF-to-CRLF working-copy warnings; not findings.
- These checks ran on the working tree before any commit; the orchestrator re-runs the history-based checks on the committed head.
