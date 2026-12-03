# Fail-Before Exception Dossier: F5 ([P3-T3])

Timestamp: 2026-12-03T00-06
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/excel/test_excel_transaction.py -rA --cov=quicken_helper.data_model.excel.excel_transaction --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: on the pre-fix tree, `test_extract_string_field_from_rows_keeps_first_seen_order` passed (9 passed, 0 failed): the hash-seed order of that run happened to equal the first-seen order `Zeta | Alpha | Mid`. A scratch probe of the same pre-fix function under fixed hash seeds shows that the result depends on the seed, so the defect is confirmed and the test fails for most seeds.

WhyFailingRunImpossible: the pre-fix function joins a `set`, whose iteration order depends on the per-process string hash seed. A single launcher run cannot select a failing seed, and the recorded run happened to produce the first-seen order, so it passed. The plan directs this dossier when the pre-fix run passes by hash-seed order.

## Passing run (pre-fix)

- Node ID: tests/data_model/excel/test_excel_transaction.py::test_extract_string_field_from_rows_keeps_first_seen_order — PASSED.
- Selection result: 9 passed in 3.54s; excel_transaction.py 90/90 lines, 38/38 branches.

## Alternative proof (pre-fix seed dependence)

Command: sh SCRATCH/issue-34-f5-probe.sh (runs `extract_string_field_from_rows` over rows with payees `Zeta`, `Alpha`, `Mid`, `Alpha` with `PYTHONHASHSEED` fixed to 0 through 7; no test file involved)
EXIT_CODE: 0

| PYTHONHASHSEED | Joined value | Equals `Zeta \| Alpha \| Mid` |
|---|---|---|
| 0 | Zeta \| Alpha \| Mid | yes |
| 1 | Alpha \| Zeta \| Mid | no |
| 2 | Mid \| Alpha \| Zeta | no |
| 3 | Zeta \| Mid \| Alpha | no |
| 4 | Mid \| Zeta \| Alpha | no |
| 5 | Zeta \| Mid \| Alpha | no |
| 6 | Alpha \| Mid \| Zeta | no |
| 7 | Zeta \| Alpha \| Mid | yes |

Six of eight seeds produce an order other than first-seen; the regression test asserts `Zeta | Alpha | Mid` and would fail under those seeds. After the [P3-T4] fix the result no longer depends on the seed.
