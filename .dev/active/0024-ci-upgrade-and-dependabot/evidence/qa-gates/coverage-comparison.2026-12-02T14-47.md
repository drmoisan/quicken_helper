# Coverage Comparison: Final Gate against Phase 0 Baseline (issue #24)

Timestamp: 2026-12-02T14-47
Command: diff SCRATCH/out/cov-baseline.txt SCRATCH/out/cov-final.txt (outputs of SCRATCH/issue-24-coverage-summary.py for the Phase 0 baseline run and the final gate run)
EXIT_CODE: 0
Output Summary:
- Baseline artifact: `evidence/baseline/pytest-coverage-baseline.2026-12-02T14-35.md` (the greatest `pytest-coverage-baseline.*.md`).
- Final artifact: `evidence/qa-gates/final-qc-pytest.2026-12-02T14-47.md`.

| Measure | Phase 0 baseline | Final gate | Threshold (`CLAUDE.md`) | Result |
|---|---|---|---|---|
| Tests | 417 passed, 0 failed | 417 passed, 0 failed | — | no new failing test |
| Repo-wide line | 64.29% (2789/4338) | 64.29% (2789/4338) | 64% | met, no drop |
| Repo-wide branch | 44.13% (594/1346) | 44.13% (594/1346) | 44% | met, no drop |
| Per-file (80 files under `quicken_helper/`) | baseline table | identical | — | no per-file drop |

- Changed production files: none. New/changed-code coverage: N/A (no file under `quicken_helper/` changed).
- Result: PASS.

Plan task: [P3-T2]
