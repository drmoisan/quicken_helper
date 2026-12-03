# privacy-tree-scan

Timestamp: 2026-12-03T16-11
Command: sh SCRATCH/issue-60-stage.sh; sh SCRATCH/issue-60-scan.sh tree (PRIVACY_DENY_PATTERNS unset, --owner-patterns-file .privacy-deny-patterns.absent)
EXIT_CODE: 0
Output Summary: Final generic tree scan: exit 0; PRV001 to PRV012 all 0; baselined=3; stale=0; owner patterns: not supplied; generic rules only. Staged list (85 paths, appended below): feature paths only; 0 paths under .claude/agent-memory/ or .dev/epics/. No commit made.

## Output (p8t5-tree, last 2 lines, sanitized)

```text
warning: owner patterns: not supplied; generic rules only
PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=3 stale=0; owner patterns: not supplied; generic rules only
```

.dev/active/0022-harness-baseline-integration/issue.md
.dev/active/0024-ci-upgrade-and-dependabot/issue.md
.dev/active/0028-convert-tab-empty-input-path-guard/issue.md
.dev/active/0040-phase-12-background-tasks-progress-hooks/evidence/other/pr-body.2026-12-03T03-55.md
.dev/active/0042-phase-12-configurable-pipelines/evidence/other/pr-body.2026-12-03T05-46.md
.dev/active/0046-desktop-electron-shell/policy-audit.2026-12-03T09-52.md
.dev/active/0060-privacy-guard/evidence/baseline/black-baseline.2026-12-03T15-21.md
.dev/active/0060-privacy-guard/evidence/baseline/jest-coverage-baseline.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/baseline/out-of-scope-paths.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/baseline/pyright-baseline.2026-12-03T15-21.md
.dev/active/0060-privacy-guard/evidence/baseline/pytest-coverage-baseline.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/baseline/ruff-baseline.2026-12-03T15-21.md
.dev/active/0060-privacy-guard/evidence/baseline/ts-arch-baseline.2026-12-03T15-21.md
.dev/active/0060-privacy-guard/evidence/baseline/ts-format-baseline.2026-12-03T15-21.md
.dev/active/0060-privacy-guard/evidence/baseline/ts-lint-baseline.2026-12-03T15-21.md
.dev/active/0060-privacy-guard/evidence/baseline/ts-typecheck-baseline.2026-12-03T15-21.md
.dev/active/0060-privacy-guard/evidence/other/execution-stop.2026-12-03T15-43.md
.dev/active/0060-privacy-guard/evidence/other/follow-ups.2026-12-03T16-07.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P1-T1.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P1-T2.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P1-T3.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P1-T4.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P2-T1.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P2-T2.2026-12-03T15-39.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P2-T3.2026-12-03T15-42.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P3-T1.2026-12-03T15-47.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P3-T2.2026-12-03T15-49.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P4-T1.2026-12-03T15-52.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P4-T2.2026-12-03T15-55.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P5-T1.2026-12-03T15-56.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P6-T1.2026-12-03T15-59.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P6-T2.2026-12-03T15-59.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P6-T3.2026-12-03T16-00.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P6-T4.2026-12-03T16-00.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P6-T5.2026-12-03T16-00.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P6-T6.2026-12-03T16-01.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P7-T1.2026-12-03T16-02.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P7-T2.2026-12-03T16-03.md
.dev/active/0060-privacy-guard/evidence/other/task-check.P7-T3.2026-12-03T16-04.md
.dev/active/0060-privacy-guard/evidence/other/tree-fix-authors.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/other/tree-fix-links.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/other/tree-fix-records.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/qa-gates/coverage-per-file.2026-12-03T16-06.md
.dev/active/0060-privacy-guard/evidence/qa-gates/final-qc-jest.2026-12-03T16-05.md
.dev/active/0060-privacy-guard/evidence/qa-gates/final-qc-pytest.2026-12-03T16-05.md
.dev/active/0060-privacy-guard/evidence/qa-gates/final-qc-python-static.2026-12-03T16-05.md
.dev/active/0060-privacy-guard/evidence/qa-gates/final-qc-typescript-static.2026-12-03T16-05.md
.dev/active/0060-privacy-guard/evidence/qa-gates/phase-gate.P1.2026-12-03T15-35.md
.dev/active/0060-privacy-guard/evidence/qa-gates/phase-gate.P2.2026-12-03T15-44.md
.dev/active/0060-privacy-guard/evidence/qa-gates/phase-gate.P3.2026-12-03T15-50.md
.dev/active/0060-privacy-guard/evidence/qa-gates/phase-gate.P4.2026-12-03T15-56.md
.dev/active/0060-privacy-guard/evidence/qa-gates/phase-gate.P5.2026-12-03T15-58.md
.dev/active/0060-privacy-guard/evidence/qa-gates/phase-gate.P6.2026-12-03T16-01.md
.dev/active/0060-privacy-guard/evidence/qa-gates/phase-gate.P7.2026-12-03T16-04.md
.dev/active/0060-privacy-guard/evidence/qa-gates/privacy-tree-scan.2026-12-03T15-58.md
.dev/active/0060-privacy-guard/evidence/qa-gates/scope-check.2026-12-03T16-06.md
.dev/active/0060-privacy-guard/plan.2026-12-03T09-34.md
.dev/active/0060-privacy-guard/spec.md
.dev/potential/promoted/2026-12-02-ci-upgrade-and-dependabot.md
.dev/potential/promoted/2026-12-02-convert-tab-empty-input-path-guard.md
.dev/potential/promoted/2026-12-02-harness-baseline-integration.md
.github/workflows/ci.yml
.gitignore
.pre-commit-config.yaml
CLAUDE.md
artifacts/claude-customizations/push-down-20261202T122632Z.json
artifacts/claude-customizations/push-down-20261202T125222Z.json
config/privacy-baseline.json
desktop/renderer/merge/rowFormat.ts
docs/developer-tooling.md
pyproject.toml
scripts/__init__.py
scripts/privacy/__init__.py
scripts/privacy/baseline.py
scripts/privacy/check_private_data.py
scripts/privacy/rules.py
scripts/privacy/sources.py
tests/controllers/test_transfer_guard.py
tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx
tests/desktop/renderer/merge/rowFormat.test.ts
tests/scripts/privacy/test_privacy_baseline.py
tests/scripts/privacy/test_privacy_cli.py
tests/scripts/privacy/test_privacy_rules.py
tests/scripts/privacy/test_privacy_sources.py
tests/sidecar/test_sidecar_context.py
