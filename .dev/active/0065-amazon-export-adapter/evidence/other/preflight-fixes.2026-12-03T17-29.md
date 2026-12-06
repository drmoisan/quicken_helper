Timestamp: 2026-12-03T17-29
Plan: .dev/active/0065-amazon-export-adapter/plan.2026-12-03T12-08.md

- P2-T3: `test_contract_completeness` in `tests/sidecar/test_sidecar_contract.py` asserts a schema-file count of 21 and fails once the new schema is added; named the test with its updated disposition (22).
- P3-T1: named the exact test `METHOD_NAMES lists the sixteen v1 methods` in `tests/desktop/shared/protocol/v1-methods.test.ts` with its updated disposition (expectedCount 17, title seventeen).
- P2-T2: resolved the conditional disposition of `test_services_default_to_the_module_functions` in `tests/sidecar/test_sidecar_context.py` (unchanged; it asserts three named fields and does not enumerate fields).
