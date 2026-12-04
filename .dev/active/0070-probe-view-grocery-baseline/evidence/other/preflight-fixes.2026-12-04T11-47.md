# Preflight Fixes

Timestamp: 2026-12-04T11-47
Plan: .dev/active/0070-probe-view-grocery-baseline/plan.2026-12-03T12-09.md
Preflight round: 5 (single pass)

## Fixes

1. [P1-T6] | validator-blind cross-task constraint (wording; no assertion changed) | Added to the `baseline.py` description that it receives its price sources as injected `BaselinePriceSource` ports and imports neither `overrides` nor `bls`, because `test_pure_grocery_modules_import_no_io_module` (P3-T4) rejects that import. Without the sentence, an implementation of P1-T6 that imports `overrides` passes its own task check and then fails P3-T4, whose file set excludes `baseline.py`.

## Round-4 Fix Confirmation

- P4-T2 `test_grocery_sync_method_is_busy_while_task_runs`: present. `make_dispatch_harness`, `QueuedExecutor`, `TaskManager.is_busy`, and the dispatcher busy check (`CONTROL_METHODS`, `BUSY` -32007, message `busy`) exist in the tree.
- P1-T9 `test_analysis_run_passes_date_range_to_item_source`: present, and mapped under FR-26.
- P4-T1 `test_analysis_run_forwards_reanalyze_true`: present, and mapped under FR-26.
- P2-T1 `test_probe_run_overwrites_existing_output`: present. `run_probe` calls the module-level seams `read_bytes`, `ensure_dir`, `write_bytes`, and `write_text`, and `_ProbeIoRecorder` exists in `tests/legacy/test_qdx_probe.py`.
- `## Acceptance Traceability`: present, with one row per FR, NFR, and recorded-decision group.
