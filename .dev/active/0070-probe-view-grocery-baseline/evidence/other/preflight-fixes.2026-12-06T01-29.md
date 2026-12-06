# Preflight Fixes: remediation cycle 2 (#70)

Timestamp: 2026-12-06T01-29
Plan: .dev/active/0070-probe-view-grocery-baseline/remediation-plan.2026-12-06T01-18.md

## Validator

- `mcp__drm-copilot__validate_orchestration_artifacts` with `artifact_type: "plan"`: ok.

## Fixes

1. Task: [P1-T2], asserting tests and dispositions.
   - Defect class: trivial (citation correction; the file named for three tests was wrong, and the intent is unambiguous).
   - Finding: `test_handshake_lists_categorize_methods`, `test_busy_rejects_long_running_and_session_methods`, and `test_control_methods_served_while_busy` were cited in `tests/sidecar/test_sidecar_main.py`. They are defined in `tests/sidecar/test_sidecar_dispatcher.py`; only `test_entry_module_import_chain_loads_anthropic_adapter` is in `tests/sidecar/test_sidecar_main.py`.
   - Change made: the sentence now names `tests/sidecar/test_sidecar_dispatcher.py` for the three tests and `tests/sidecar/test_sidecar_main.py` for the fourth. The dispositions and the acceptance condition are unchanged. No task was added, removed, or reordered.

## Tree observations (no change required)

- The fetched integration tip is the commit the inputs file names; the merge base equals the base the inputs file names.
- Every other test name the plan cites was found in the file the plan names. The pins 6, 5, and 8 of `tests/sidecar/test_sidecar_contract.py` are present with those values.
- The review templates are present under `SCRATCH/templates/`.
- `desktop/shared/protocol/v1-methods.ts` holds 784 lines on this branch and the integration tip adds a net 12 lines to it, so the file-size rule of Binding Decisions can apply in P1-T4.

## Design check

The one finding of the inputs file has implementing tasks and failing tests for each of its rules: keep both sides in the 15 files (P1-T2 to P1-T8; the registration-table and contract tests named in those tasks and the derived pins of P1-T9), the sync check (P1-T11), the full final QA with coverage against the `Phase 0 baseline` (P2-T1 to P2-T5), the start-up busy re-run (P2-T3), the acceptance-criteria recheck (P2-T6), and the rewritten self-review (P2-T7). No substantive defect was found.
