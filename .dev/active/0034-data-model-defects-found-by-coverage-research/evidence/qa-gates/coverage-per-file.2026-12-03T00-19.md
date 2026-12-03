# Per-File Coverage Check ([P5-T3])

Timestamp: 2026-12-03T00-19
Command: sh SCRATCH/issue-34-p5t3.sh — git diff -U0 BASE -- <eight modified production files> > SCRATCH/issue-34-modified.diff; env -u VIRTUAL_ENV poetry run python SCRATCH/issue-34-coverage.py --files; --compare phase0 SCRATCH/issue-34-modified.diff; --changed-lines SCRATCH/issue-34-modified.diff
EXIT_CODE: 0
Output Summary: `--files` prints PASS for all eight files (exit 0); `--compare phase0` prints no FAIL line (FAIL count: 0; exit 0), and every percentage decrease is a named EXPECTED outcome (EXPECTED F4, EXPECTED D2, EXPECTED F11) or DELETED; `--changed-lines` checked 192 added lines with FAIL count 0 (exit 0).

Consumed final run artifact: `final-qc-pytest.2026-12-03T00-18.md` (saved report SCRATCH/issue-34-cov-final.json); Phase 0 report: SCRATCH/issue-34-cov-phase0.json (`pytest-coverage-baseline.2026-12-02T23-45.md`). BASE = 3d3db3fe44ab4528d6b00013d88723149f6d2a79. Diff: 410 lines.

## Per-file table (`--files`, threshold 85% line, 75% branch)

| File | Line | Branch | Result |
|---|---|---|---|
| quicken_helper/controllers/match_excel.py | 155/157 = 98.73% | 54/56 = 96.43% | PASS |
| quicken_helper/data_model/excel/excel_transaction.py | 90/90 = 100.00% | 38/38 = 100.00% | PASS |
| quicken_helper/data_model/q_wrapper/q_account.py | 45/45 = 100.00% | 12/12 = 100.00% | PASS |
| quicken_helper/data_model/q_wrapper/q_transaction.py | 115/115 = 100.00% | 56/56 = 100.00% | PASS |
| quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | 264/269 = 98.14% | 102/112 = 91.07% | PASS |
| quicken_helper/gui_viewers/category_popout.py | 43/43 = 100.00% | 13/14 = 92.86% | PASS |
| quicken_helper/gui_viewers/helpers.py | 172/172 = 100.00% | 78/78 = 100.00% | PASS |
| quicken_helper/utilities/core_util.py | 137/139 = 98.56% | 68/70 = 97.14% | PASS |

## Compare output (`--compare phase0`), verbatim

```
REMOVED quicken_helper/controllers/match_excel.py: 16 covered lines, 8 executed branches
EXPECTED F4 quicken_helper/controllers/match_excel.py | line 169/171=98.83% -> 155/157=98.73% | branch 62/64=96.88% -> 54/56=96.43%
REMOVED quicken_helper/data_model/excel/excel_transaction.py: 2 covered lines, 0 executed branches
OK quicken_helper/data_model/excel/excel_transaction.py | line 90/90=100.00% -> 90/90=100.00% | branch 38/38=100.00% -> 38/38=100.00%
REMOVED quicken_helper/data_model/q_wrapper/q_account.py: 1 covered lines, 0 executed branches
OK quicken_helper/data_model/q_wrapper/q_account.py | line 38/38=100.00% -> 45/45=100.00% | branch 6/6=100.00% -> 12/12=100.00%
REMOVED quicken_helper/data_model/q_wrapper/q_transaction.py: 27 covered lines, 4 executed branches
OK quicken_helper/data_model/q_wrapper/q_transaction.py | line 108/108=100.00% -> 115/115=100.00% | branch 38/38=100.00% -> 56/56=100.00%
REMOVED quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py: 1 covered lines, 0 executed branches
OK quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | line 261/269=97.03% -> 264/269=98.14% | branch 102/112=91.07% -> 102/112=91.07%
REMOVED quicken_helper/gui_viewers/category_popout.py: 4 covered lines, 2 executed branches
EXPECTED D2 quicken_helper/gui_viewers/category_popout.py | line 46/46=100.00% -> 43/43=100.00% | branch 15/16=93.75% -> 13/14=92.86%
REMOVED quicken_helper/gui_viewers/helpers.py: 1 covered lines, 1 executed branches
OK quicken_helper/gui_viewers/helpers.py | line 171/171=100.00% -> 172/172=100.00% | branch 78/78=100.00% -> 78/78=100.00%
EXPECTED F11 quicken_helper/gui_viewers/scaling.py (lines 36->28, branches 5->3)
DELETED quicken_helper/gui_viewers/utils.py
REMOVED quicken_helper/utilities/core_util.py: 3 covered lines, 3 executed branches
OK quicken_helper/utilities/core_util.py | line 132/151=87.42% -> 137/139=98.56% | branch 67/76=88.16% -> 68/70=97.14%
FAIL count: 0
```

Interpretation: `match_excel.py` decreases only because covered lines and branches of the removed `emit_qif_transactions` are deleted (EXPECTED F4); `category_popout.py` branch percentage decreases only because the covered `mex is None` branch pair is deleted while the pre-existing partial branch remains (EXPECTED D2); `scaling.py` loses the lines that `test_app_init_builds_tabs` reached through the real `detect_system_font_scale` before F11 stubbed it (EXPECTED F11; `scaling.py` is not edited); `utils.py` is deleted (D1). No surviving line or branch lost coverage.

Per-file JSON for AC-23: `evidence/qa-gates/coverage-per-file.2026-12-03T00-19.json` (the plan's `EVIDENCE_LOCATION_OVERRIDE_REJECTED: FEATURE/evidence/coverage/ replaced with FEATURE/evidence/qa-gates/` applies) holds the coverage.py `summary` of each of the eight files and the run totals, taken from SCRATCH/issue-34-cov-final.json.

## Changed lines (`--changed-lines`)

```
Added lines checked: 192; FAIL count: 0
```
