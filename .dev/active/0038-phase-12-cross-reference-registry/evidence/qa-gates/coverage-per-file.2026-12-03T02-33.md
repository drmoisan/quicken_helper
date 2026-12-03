# Per-File Coverage ([P4-T3])

Timestamp: 2026-12-03T02-33
Command: sh SCRATCH/issue-38-p4t3.sh (git diff -U0 BASE -- quicken_helper/controllers/match_session.py quicken_helper/controllers/category_match_session.py > SCRATCH/issue-38-modified.diff; env -u VIRTUAL_ENV poetry run python SCRATCH/issue-38-coverage.py --files; --pct phase0; --compare phase0 SCRATCH/issue-38-modified.diff; --changed-lines SCRATCH/issue-38-modified.diff --new quicken_helper/controllers/cross_reference_registry.py)
EXIT_CODE: 0
Output Summary: `--files` PASS for all three production files (exit 0); `--pct phase0` FAIL count 0 (exit 0); `--compare phase0` FAIL count 0 (exit 0); `--changed-lines` 239 added lines checked plus every line of the new module, FAIL count 0 (exit 0). Consumed report: the coverage run of `evidence/qa-gates/final-qc-pytest.2026-12-03T02-32.md` (saved as SCRATCH/issue-38-cov-final.json; current `artifacts/python/coverage.json`). BASE is `git merge-base origin/main HEAD`.

## Per-File Table (thresholds 85% line, 75% branch)

| File | Phase 0 line | Final line | Phase 0 branch | Final branch | Verdict |
|---|---|---|---|---|---|
| quicken_helper/controllers/cross_reference_registry.py | no pre-change run | 63/63 = 100.00% | no pre-change run | 24/24 = 100.00% | PASS |
| quicken_helper/controllers/match_session.py | 160/161 = 99.38% | 150/150 = 100.00% | 59/62 = 95.16% | 43/44 = 97.73% | PASS |
| quicken_helper/controllers/category_match_session.py | 54/54 = 100.00% | 58/58 = 100.00% | 18/18 = 100.00% | 14/14 = 100.00% | PASS |

## `--files`

```text
PASS quicken_helper/controllers/cross_reference_registry.py | line 63/63 = 100.00% | branch 24/24 = 100.00%
PASS quicken_helper/controllers/match_session.py | line 150/150 = 100.00% | branch 43/44 = 97.73%
PASS quicken_helper/controllers/category_match_session.py | line 58/58 = 100.00% | branch 14/14 = 100.00%
```

## `--pct phase0`

```text
OK quicken_helper/controllers/match_session.py line 99.38% -> 100.00%
OK quicken_helper/controllers/match_session.py branch 95.16% -> 97.73%
OK quicken_helper/controllers/category_match_session.py line 100.00% -> 100.00%
OK quicken_helper/controllers/category_match_session.py branch 100.00% -> 100.00%
FAIL count: 0
```

## `--compare phase0 SCRATCH/issue-38-modified.diff`

```text
NEW quicken_helper/controllers/cross_reference_registry.py
REMOVED quicken_helper/controllers/category_match_session.py: 12 covered lines, 6 executed branches
OK quicken_helper/controllers/category_match_session.py | line 54/54=100.00% -> 58/58=100.00% | branch 18/18=100.00% -> 14/14=100.00%
REMOVED quicken_helper/controllers/match_session.py: 37 covered lines, 24 executed branches
OK quicken_helper/controllers/match_session.py | line 160/161=99.38% -> 150/150=100.00% | branch 59/62=95.16% -> 43/44=97.73%
FAIL count: 0
```

No unmodified `quicken_helper/` file lost a covered line or branch (the compare prints a FAIL for any such drop; none printed).

## `--changed-lines SCRATCH/issue-38-modified.diff --new quicken_helper/controllers/cross_reference_registry.py`

```text
NEW-FILE quicken_helper/controllers/cross_reference_registry.py: 65 executed lines, 0 missing
Added lines checked: 239; FAIL count: 0
```
