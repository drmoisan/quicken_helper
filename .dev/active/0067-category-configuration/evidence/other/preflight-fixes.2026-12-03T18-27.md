# Preflight Fixes (round 2)

Timestamp: 2026-12-03T18-27
Plan: .dev/active/0067-category-configuration/plan.2026-12-03T12-08.md

Trivial defects fixed in place in task text only. No task was added, removed, or reordered, and no acceptance condition changed meaning.

1. [P4-T1] | validator-blind (changed behavior with an asserting test outside the task text) | Added the disposition for `tests/sidecar/test_sidecar_main.py::test_sidecar_modules_import_no_network_or_schema_module`: its count of `quicken_helper/sidecar/*.py` files is updated from 9 to 11, and the two new modules carry none of its denied direct imports. Reason: the test asserts `len(files) == 9`; [P4-T1] adds `handlers_categories.py` and `payloads_categories.py`, so the unchanged test would fail in the [P6-T1] full run. The `## Test Plan` updated-test list now names `test_sidecar_main.py`.
2. [P3-T2], [P3-T3] | stale symbol placement, unambiguous intent | `DefinitionSource` is defined in `versions.py` in [P3-T2] and imported and re-exported through `__all__` in `working_copy.py` in [P3-T3]. Reason: `VersionRecord.source` and `CategoryVersionRepository` need the enum in [P3-T2], before `working_copy.py` exists, and `working_copy.py` imports `versions`, so a definition in `working_copy.py` would make [P3-T2] fail Pyright and create an import cycle. The spec's public interface `working_copy.DefinitionSource` still resolves, and `__init__.py` re-exports it as before.

Round 1 resolutions verified against the plan and the tree:

- [P4-T2] holds the schemas, dispatcher wiring, `v1-methods.ts` entries, and the `v1-methods.test.ts`, `channels.test.ts`, and `protocol-v1.contract.test.ts` updates; the phase gate is [P4-T3].
- [P3-T2] `test_list_versions_newest_first` covers the `recorded_at` tie broken by `id` descending.
- [P3-T3] `test_w2_reload_keeps_first_recorded_at` and the `recorded_at` assertion of `test_w4_history_fallback`; [P3-T4] exact saved bytes in `test_save_writes_only_through_store`.
- [P1-T2] `test_unresolved_reference_issue` over `rule` and `description`, and `test_attribute_values_stripped_into_model`.

Validator results:

- MCP `validate_orchestration_artifacts` (artifact_type plan): see the preflight return.
- Python CLI `scripts/dev_tools/validate_orchestration_artifacts.py`: not present in this repository. G10 to G13 checked by reading: `SCRATCH` is namespaced by issue number (G10); no line-number or commit-SHA citation (G11, G12); 28 tasks and a non-empty `## Size Justification` section (G13).
