# Deviation: Handler Test Split and Final-QA Corrections ([P6-T2], [P6-T5])

Timestamp: 2026-12-05T12-54

Command: `python SCRATCH/issue-66-scope.py BASE` (logical line counts); `python SCRATCH/issue-66-split-handler-test.py` (the split)

EXIT_CODE: 0

Output Summary: three corrections were made inside the final QA loop. None changes a production statement or an assertion. Each restarted the loop at [P6-T1]; pass 3 is the clean pass.

## Corrections

- Coverage (found by [P6-T2] in pass 1): `--compare phase0` reported `quicken_helper/sidecar/context.py` line coverage 100.00 to 98.41, because the two lazy accessors inside `default_categorization_service` were not called by any test. `test_default_categorizer_accessors_read_the_foundation_on_use` was added to `tests/sidecar/test_sidecar_context.py`. `test_production_defaults_give_a_utc_time_and_a_hex_identifier` was added to `tests/categorization/test_service.py` for the two uncovered default sources of `quicken_helper/categorization/service.py` (file at 98% before, 100% after).
- File size (found by [P6-T5] in pass 2): the new file `tests/sidecar/test_sidecar_handlers_categorize.py` had 597 logical lines; the plan requires every new file below 500. It was split into:
  - `tests/sidecar/test_sidecar_handlers_categorize.py` (368 lines): run, result, malformed-parameter, and error tests;
  - `tests/sidecar/test_sidecar_handlers_categorize_rules.py` (235 lines): correction, learned-rule, and cost-summary tests;
  - `tests/sidecar/categorize_handler_support.py` (69 lines): the rig builder generator and the three helper functions both modules use.
  The 18 test functions are unchanged in text and count (12 and 6). The plan names one handler test file; the criteria that cite `tests/sidecar/test_sidecar_handlers_categorize.py` for corrections, rules, and the cost summary (S-23, S-27, S-28) are proven by the same tests in the `_rules` module.
- Commenting rule (found by the self-review scan before pass 3): intent comments were added above five comprehensions in `quicken_helper/categorization/repository.py`, `quicken_helper/categorization/pipeline.py`, and `quicken_helper/sidecar/handlers_categorize.py`. Comment lines only.

## Files at or above 500 logical lines after the corrections

No new file. Four modified files, each required by the plan to change in place:

| File | BASE | Now | Tier |
|---|---|---|---|
| `desktop/shared/protocol/v1-methods.ts` | 615 | 750 | 700-line advisory (non-blocking Warning); the method map and the settings type of [P1-T3] and [P4-T3] are defined in this file |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` | 626 | 647 | 500-line guidance; the six fixtures are in `categorize-fixtures.ts` |
| `tests/sidecar/sidecar_harness.py` | 508 | 511 | 500-line guidance; contingency of [P4-T3] applied |
| `tests/sidecar/test_sidecar_dispatcher.py` | 495 | 516 | 500-line guidance; [P4-T3] names this file for `test_handshake_lists_categorize_methods` |

No file is above the 800-line hard limit.
