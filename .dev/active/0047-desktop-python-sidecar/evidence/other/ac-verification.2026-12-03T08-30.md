Timestamp: 2026-12-03T08-30
Command: mapping of each acceptance criterion of FEATURE/spec.md (S1-S27, in file order) and FEATURE/user-story.md (U1-U12, in file order) to its evidence; check-off per acceptance-criteria tracking
EXIT_CODE: 0
Output Summary:
All evidence paths are under FEATURE/evidence/. Test results are from the final full run (qa-gates/final-qc-pytest.2026-12-03T08-24.md: 1465 passed, 0 failed), which includes every test named below.

## spec.md

| ID | Criterion (abbreviated) | Status | Evidence |
|---|---|---|---|
| S1 | Each D3 request method served with the params and results of the spec | PASS | other/task-check.P3-T1.2026-12-03T08-07.md; tests/sidecar/test_sidecar_dispatcher.py, test_sidecar_handlers_session.py, test_sidecar_handlers_match.py |
| S2 | `task.progress` and `task.finished` emitted with the spec params | PASS | other/task-check.P3-T1.2026-12-03T08-07.md; tests/sidecar/test_sidecar_tasks.py |
| S3 | Contract tree: envelope, errors, common, 16 method schemas, 2 notification schemas, examples, Draft 2020-12 | PASS | other/contract-files.2026-12-03T08-13.md |
| S4 | Contract tests drive every method and notification through the dispatcher and validate with `jsonschema` | PASS | other/task-check.P3-T4.2026-12-03T08-17.md; tests/sidecar/test_sidecar_contract.py |
| S5 | Every example validated; completeness test for methods, notifications, and D4 error examples | PASS | other/task-check.P3-T4.2026-12-03T08-17.md |
| S6 | Differential `convert.run` test with a negative control | PASS | regression-testing/convert-parity.2026-12-03T08-18.md; tests/sidecar/test_sidecar_convert_parity.py |
| S7 | Order: response, progress, single finished, nothing later | PASS | other/task-check.P3-T1.2026-12-03T08-07.md |
| S8 | `fraction` for known total, `null` for unknown; emission on start and integer-percentage change | PASS | other/task-check.P3-T1.2026-12-03T08-07.md; test_sidecar_tasks.py |
| S9 | Mid-run and pre-start cancellation finish `cancelled` with -32006, no real waits | PASS | other/task-check.P3-T1.2026-12-03T08-07.md; test_sidecar_dispatcher.py |
| S10 | Each D4 code produced by a tested path with its D4 name as `message` | PASS | other/task-check.P3-T1.2026-12-03T08-07.md |
| S11 | Busy gate -32007; control methods served during a task | PASS | other/task-check.P3-T1.2026-12-03T08-07.md |
| S12 | Handshake major mismatch -32001, minor difference accepted, malformed -32602 | PASS | other/task-check.P3-T1.2026-12-03T08-07.md |
| S13 | Zero-based `index`; pair/unpair by index; out-of-range -32602; equal-value rows | PASS | other/task-check.P2-T3.2026-12-03T08-03.md |
| S14 | Load drops both match sessions; following list returns -32002 | PASS | other/task-check.P3-T1.2026-12-03T08-07.md; test_sidecar_handlers_session.py |
| S15 | `session.save` both targets through injected services; existing path -32003 before any task | PASS | other/task-check.P2-T2.2026-12-03T07-59.md |
| S16 | `ExcelTransaction.txn_id` with `compare=False`, set to `group.gid` on both paths, equal and hash equal, carried in payloads | PASS | other/task-check.P1-T2.2026-12-03T07-39.md; other/task-check.P1-T4.2026-12-03T07-49.md (`test_serialize_excel_row_carries_txn_id`) |
| S17 | Existing tests of test_excel_transaction.py, test_data_session.py, test_merge_tab.py pass without modification of existing test functions | PASS | qa-gates/final-qc-pytest.2026-12-03T08-24.md (0 failed); qa-gates/scope-check.2026-12-03T08-25.md (test_excel_transaction.py 55 added, 0 removed; tests/controllers and tests/gui_viewers not in the BASE diff) |
| S18 | No network import; in-memory full session test | PASS | other/task-check.P3-T2.2026-12-03T08-11.md; qa-gates/scope-check.2026-12-03T08-25.md (import lister BAD_COUNT=0) |
| S19 | Standard output carries protocol messages only; logs and `print` reach stderr | PASS | other/task-check.P3-T2.2026-12-03T08-11.md |
| S20 | `python -m quicken_helper.sidecar` entry point; `runpy` test; `main()` returns 0 after shutdown and end of input | PASS | other/task-check.P3-T2.2026-12-03T08-11.md |
| S21 | Tk modules and their tests unchanged; tests/gui_viewers pass | PASS | qa-gates/scope-check.2026-12-03T08-25.md (never-edited diff empty for quicken_helper/gui_viewers and tests/gui_viewers); qa-gates/final-qc-pytest.2026-12-03T08-24.md |
| S22 | `jsonschema` in the development group only; lock updated; `poetry check --lock` passes; no import under `quicken_helper/` | PASS | qa-gates/final-qc-python-static.2026-12-03T08-24.md (LOCK_EXIT=0); qa-gates/scope-check.2026-12-03T08-25.md (`pyproject.toml` diff is one line in `[tool.poetry.group.dev.dependencies]`; Grep no match) |
| S23 | Every new or modified production file at 85% line and 75% branch from coverage.json; no exclusion | PASS | qa-gates/coverage-per-file.2026-12-03T08-24.md (all ten files 100%/100%) |
| S24 | Pyright 0 errors strict; Black and Ruff pass; no new suppression | PASS | qa-gates/final-qc-python-static.2026-12-03T08-24.md; qa-gates/scope-check.2026-12-03T08-25.md (0 suppression tokens) |
| S25 | `requires-python` stays `>=3.12`; no feature newer than 3.12 | PASS | qa-gates/scope-check.2026-12-03T08-25.md; Pyright runs with `pythonVersion = "3.12"` and reports 0 errors |
| S26 | New test files under tests/sidecar/, named `test_sidecar_<module>.py`, basenames unique | PASS | qa-gates/scope-check.2026-12-03T08-25.md; the ten test files carry the plan's names (`test_sidecar_contract.py` and `test_sidecar_convert_parity.py` are the plan's cross-module files); `sidecar_harness.py` is a helper module, not a test file |
| S27 | No temporary file, sleep, real timer or event, network connection, or subprocess in tests | PASS | qa-gates/scope-check.2026-12-03T08-25.md (determinism Grep 0 matches) |

## user-story.md

| ID | Criterion (abbreviated) | Status | Evidence |
|---|---|---|---|
| U1 | Start with `python -m quicken_helper.sidecar`; stdio JSON-RPC; no port; logs on stderr | PASS | other/task-check.P3-T2.2026-12-03T08-11.md |
| U2 | Handshake returns versions and sorted methods; major mismatch -32001 | PASS | other/task-check.P3-T1.2026-12-03T08-07.md |
| U3 | Schemas and examples for every method and notification; contract tests with `jsonschema` | PASS | other/contract-files.2026-12-03T08-13.md; other/task-check.P3-T4.2026-12-03T08-17.md |
| U4 | Long-running methods return `task_id`; single `task.finished` after progress; deterministic | PASS | other/task-check.P3-T1.2026-12-03T08-07.md |
| U5 | `task.cancel` ends with `cancelled` and -32006; unknown id -32005 | PASS | other/task-check.P3-T1.2026-12-03T08-07.md |
| U6 | `convert.run` output identical to `run_conversion_pipeline` | PASS | regression-testing/convert-parity.2026-12-03T08-18.md |
| U7 | `convert.run` and `session.save` refuse an existing path unless `overwrite` | PASS | other/task-check.P2-T2.2026-12-03T07-59.md |
| U8 | Zero-based `index`; pairing by index; equal-value rows | PASS | other/task-check.P2-T3.2026-12-03T08-03.md |
| U9 | Excel rows carry `txn_id` equal to the group identifier | PASS | other/task-check.P1-T2.2026-12-03T07-39.md; other/task-check.P1-T4.2026-12-03T07-49.md |
| U10 | Each D4 code produced by a tested path | PASS | other/task-check.P3-T1.2026-12-03T08-07.md |
| U11 | Tk modules and their tests unchanged and pass | PASS | qa-gates/scope-check.2026-12-03T08-25.md; qa-gates/final-qc-pytest.2026-12-03T08-24.md |
| U12 | Per-file coverage thresholds; Pyright strict 0 errors; 3.12 floor unchanged | PASS | qa-gates/coverage-per-file.2026-12-03T08-24.md; qa-gates/final-qc-python-static.2026-12-03T08-24.md; qa-gates/scope-check.2026-12-03T08-25.md |

## AC Status Summary

| Source file | Total AC | Checked (PASS) | Unchecked | Notes |
|---|---|---|---|---|
| FEATURE/spec.md | 27 | 27 | 0 | S17 and S21-S27 checked off in this task |
| FEATURE/user-story.md | 12 | 12 | 0 | U11 and U12 checked off in this task |

Items remaining: none.
