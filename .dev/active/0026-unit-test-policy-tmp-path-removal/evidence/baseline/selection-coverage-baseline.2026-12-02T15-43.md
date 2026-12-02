# Selection Coverage Baseline (Phase 0, issue #26)

Timestamp: 2026-12-02T15-42
Command: PYTHONPATH=SCRATCH env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest -p issue_26_fs_guard --cov=<selection modules> --cov-branch --cov-report=term-missing <selection files>; then `issue-26-coverage.py --save U1|U2|U3 --summary`
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Per-module figures of the three Phase 0 selection runs (exit 1 by design: the guard fails the 17 reworked tests after their bodies ran, so coverage is collected for every test). Snapshots `SCRATCH/issue-26-cov-U1.json`, `issue-26-cov-U2.json`, `issue-26-cov-U3.json`. Selection figures are compared only with selection figures.

| Run | Coverage arguments | Module | Lines | Line % | Branches | Branch % |
|---|---|---|---|---|---|---|
| U1 | `--cov=quicken_helper.controllers.qif_loader --cov=quicken_helper.legacy.qif_writer` | `quicken_helper/controllers/qif_loader.py` | 32/40 | 80.00 | 0/0 | n/a |
| U1 | same | `quicken_helper/legacy/qif_writer.py` | 167/228 | 73.25 | 55/102 | 53.92 |
| U1 | same | TOTAL | 199/268 | 74.25 | 55/102 | 53.92 |
| U2 | `--cov=quicken_helper.legacy.qfx_to_txns` | `quicken_helper/legacy/qfx_to_txns.py` | 80/85 | 94.12 | 16/20 | 80.00 |
| U3 | `--cov=quicken_helper.legacy.qdx_probe` | `quicken_helper/legacy/qdx_probe.py` | 142/190 | 74.74 | 50/80 | 62.50 |
