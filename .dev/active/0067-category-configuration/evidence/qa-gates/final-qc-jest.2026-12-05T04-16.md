# Final QC: Jest (S9 local-QC gate)

Timestamp: 2026-12-05T04-14
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; then ISSUE67_TS_LABELS="r1final-ts s9final-ts" SCRATCH/issue-67-coverage.py --save s9final-ts --totals-ts --compare r1final-ts desktop/renderer/settings/settingsState.ts desktop/renderer/settings/SettingsView.tsx
EXIT_CODE: 0
Head: 75c25e36e14123a6d06e4d833539e8becd40153f
Pass type: full
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 35
Output Summary:
- Test Suites: 65 passed, 65 total. Tests: 686 passed, 0 failed, 686 total. Launcher exit 0.
- Two earlier launches exited 75 (queue timeout: the machine test-suite lock was held by another run); recorded as queue timeouts, not failures. The duration above is the measured run only.
- Totals (coverage-summary.json): line 100.0%, branch 100.0% PASS (thresholds 85% line, 75% branch).
- desktop/renderer/settings/settingsState.ts: line 100.0%, branch 100.0% PASS. desktop/renderer/settings/SettingsView.tsx: line 100.0%, branch 100.0% PASS.
- Phase 0 baseline comparison (`FEATURE/evidence/baseline/jest-coverage-baseline.2026-12-04T23-12.md`): 590 passed / 0 failed at baseline, 686 passed / 0 failed now; no new failing test. Repo-wide line 100% -> 100.0%, branch 100% -> 100.0%; no drop. Baseline in-scope files desktop/shared/protocol/v1-methods.ts and desktop/renderer/app.tsx: 100.0% / 100.0% in the baseline artifact and 100 / 100 in this run's coverage table; no drop. (The helper's `--compare phase0-ts` reports MISSING for these two files because the saved Phase 0 report keys paths under a different worktree root; the figures were compared from the recorded baseline values.)
