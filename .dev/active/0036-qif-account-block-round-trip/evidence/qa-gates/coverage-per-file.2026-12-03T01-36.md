# Per-File Coverage (Issue #36, [P4-T3])

Timestamp: 2026-12-03T01-36
Command: sh SCRATCH/issue-36-p4t3.sh (git diff -U0 BASE of the three production files to SCRATCH/issue-36-modified.diff; then issue-36-coverage.py --files, --compare phase0 SCRATCH/issue-36-modified.diff, --changed-lines SCRATCH/issue-36-modified.diff)
EXIT_CODE: 0
Output Summary: `--files` PASS for all three modified files; `--compare phase0` FAIL count 0; `--changed-lines` 114 added lines checked, FAIL count 0. Consumed final run: `FEATURE/evidence/qa-gates/final-qc-pytest.2026-12-03T01-35.md` (report saved as `SCRATCH/issue-36-cov-final.json`); baseline: `FEATURE/evidence/baseline/pytest-coverage-baseline.2026-12-03T01-12.md` (`SCRATCH/issue-36-cov-phase0.json`).

- `BASE` is `git merge-base origin/main HEAD`. The diff holds 12 hunks over the three files.

## Phase 0 and final figures

| File | Phase 0 line | Final line | Phase 0 branch | Final branch | `--files` |
|---|---|---|---|---|---|
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | 264/269 = 98.14% | 273/278 = 98.20% | 102/112 = 91.07% | 108/118 = 91.53% | PASS |
| `quicken_helper/data_model/q_wrapper/q_transaction.py` | 115/115 = 100.00% | 115/115 = 100.00% | 56/56 = 100.00% | 56/56 = 100.00% | PASS |
| `quicken_helper/legacy/qif_writer.py` | 224/228 = 98.25% | 235/239 = 98.33% | 98/102 = 96.08% | 102/106 = 96.23% | PASS |
| Repository total | 4005/4250 = 94.24% | 4025/4270 = 94.26% | 1200/1316 = 91.19% | 1211/1326 = 91.33% | PASS (`--totals`) |

## `--compare phase0` output

```text
REMOVED quicken_helper/data_model/q_wrapper/q_transaction.py: 1 covered lines, 0 executed branches
OK quicken_helper/data_model/q_wrapper/q_transaction.py | line 115/115=100.00% -> 115/115=100.00% | branch 56/56=100.00% -> 56/56=100.00%
REMOVED quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py: 1 covered lines, 0 executed branches
OK quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | line 264/269=98.14% -> 273/278=98.20% | branch 102/112=91.07% -> 108/118=91.53%
REMOVED quicken_helper/legacy/qif_writer.py: 7 covered lines, 7 executed branches
OK quicken_helper/legacy/qif_writer.py | line 224/228=98.25% -> 235/239=98.33% | branch 98/102=96.08% -> 102/106=96.23%
FAIL count: 0
```

`REMOVED` entries are lines and branches inside replaced hunks: the old `is_valid` return statement (`q_transaction.py`), the old `_is_account_list` return statement (`qif_file_parser_emitter.py`), and the old `D`, `L`, and `S` write statements with their guards (`qif_writer.py`). No unmodified file lost a covered line or branch.

## `--changed-lines` output

```text
Added lines checked: 114; FAIL count: 0
```
