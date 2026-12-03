# Per-File Coverage — [P6-T3]

Timestamp: 2026-12-03T03-45
Command: sh SCRATCH/issue-40-perfile.sh (`git diff -U0 BASE` of the five modified production files to `SCRATCH/issue-40-modified.diff`; `issue-40-coverage.py --files`; `--pct phase0`; `--compare phase0 SCRATCH/issue-40-modified.diff`; `--changed-lines SCRATCH/issue-40-modified.diff --new quicken_helper/utilities/progress.py --new quicken_helper/controllers/task_runner.py`)
EXIT_CODE: 0
Output Summary: `--files` prints PASS for all seven files; `--pct`, `--compare`, and `--changed-lines` each print `FAIL count: 0`. Added lines checked: 361. The diff has 491 lines (`DIFF_EXIT=0`). BASE is `git merge-base origin/main HEAD`.
Consumed artifact: `evidence/qa-gates/final-qc-pytest.2026-12-03T03-44.md` (saved report `SCRATCH/issue-40-cov-final.json`); Phase 0 report `SCRATCH/issue-40-cov-phase0.json` from `evidence/baseline/pytest-coverage-baseline.2026-12-03T03-23.md`.

## Per-file table

| File | Phase 0 lines | Final lines | Phase 0 branches | Final branches | Result |
|---|---|---|---|---|---|
| `quicken_helper/utilities/progress.py` | new | 27/27 = 100.00% | new | 4/4 = 100.00% | PASS |
| `quicken_helper/controllers/task_runner.py` | new | 61/61 = 100.00% | new | 8/8 = 100.00% | PASS |
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | 273/278 = 98.20% | 282/287 = 98.26% | 108/118 = 91.53% | 108/118 = 91.53% | PASS |
| `quicken_helper/controllers/qif_loader.py` | 40/40 = 100.00% | 43/43 = 100.00% | 0/0 | 0/0 | PASS |
| `quicken_helper/controllers/data_session.py` | 52/52 = 100.00% | 53/53 = 100.00% | 4/4 = 100.00% | 4/4 = 100.00% | PASS |
| `quicken_helper/controllers/match_excel.py` | 155/157 = 98.73% | 165/167 = 98.80% | 54/56 = 96.43% | 54/56 = 96.43% | PASS |
| `quicken_helper/controllers/match_session.py` | 150/150 = 100.00% | 161/161 = 100.00% | 43/44 = 97.73% | 45/46 = 97.83% | PASS |

The remaining misses are the Phase 0 misses at shifted positions: the parser (lines 517, 521, 523, 527, 568; ten branches), `match_excel.py` (lines 469-470 in `_txn_amount`; branches 68->72 and 70->69), and `match_session.py` (branch 503->505, Phase 0 437->439).

## `--compare phase0` NEW and REMOVED lines

```text
NEW quicken_helper/controllers/task_runner.py
NEW quicken_helper/utilities/progress.py
REMOVED quicken_helper/controllers/data_session.py: 4 covered lines, 0 executed branches
REMOVED quicken_helper/controllers/match_excel.py: 9 covered lines, 6 executed branches
REMOVED quicken_helper/controllers/match_session.py: 16 covered lines, 9 executed branches
REMOVED quicken_helper/controllers/qif_loader.py: 3 covered lines, 0 executed branches
REMOVED quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py: 4 covered lines, 3 executed branches
FAIL count: 0
```

`REMOVED` counts are covered Phase 0 lines and branches that the diff deletes or rewrites (for example the replaced `auto_match` loop body and the rewritten signatures); their replacements are added lines, all covered per `--changed-lines`.

## `--changed-lines`

```text
NEW-FILE quicken_helper/utilities/progress.py: 32 executed lines, 0 missing
NEW-FILE quicken_helper/controllers/task_runner.py: 66 executed lines, 0 missing
Added lines checked: 361; FAIL count: 0
```

AC-24: met.
