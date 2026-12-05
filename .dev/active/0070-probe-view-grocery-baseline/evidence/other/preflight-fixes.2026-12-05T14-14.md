# Preflight Fixes - issue #70 (plan version 1.6)

Timestamp: 2026-12-05T14-14
Plan: `.dev/active/0070-probe-view-grocery-baseline/plan.2026-12-03T12-09.md`

## Fixes

1. Task: [P5-T4]
   - Defect class: citation correction (existing-test disposition stated incorrectly).
   - Finding: the task text stated that no existing test asserts the `package:sidecar` script. The test `package:sidecar collects the categories package data` in `tests/desktop/contracts/package-desktop-entry.contract.test.ts` asserts that the script contains `--collect-data quicken_helper.categories` immediately followed by `quicken_helper/sidecar/__main__.py`. A grocery option placed after the categories option would fail that test.
   - Change: removed the incorrect statement; the task text now names the existing test, states its disposition (unchanged, because the grocery option is inserted directly before the categories option), states the placement, and adds the test file to the task acceptance. The asserted token of the new test (`--collect-data quicken_helper.grocery`) is unchanged. No task was added, removed, or reordered, and the file set of the task is unchanged.

## Verification Performed in This Pass (no plan change)

- (a) Two charge targets of one order: a read-only script under `SCRATCH` stored one synthetic order through `OrderRepository.upsert` and pinned charge targets at positions 1 and 0 to two transaction keys through `MatchRepository.pin`; `list_matches` returned both rows, and `matched_items` assigned every item to the key of the position 0 target. EXIT_CODE: 0.
- (b) `None` item `line_total`: the same script constructed an `Order` whose first item has `unit_price` and `line_total` `None`; construction succeeded with `item_line_total` and `items_subtotal` in `unverified_checks`, the order was stored, and `list_orders` returned `None` for that line total.
- (c) Existing-test dispositions: searches of `tests/` for the `grocery` settings key set, `MIGRATION_PROVIDERS`, `SchemaVersion(`, `schema_versions`, `get_table_names`, the method and allowlist counts, the schema file count, the sidecar module count, and `statusListeners.size` found no pinned assertion that the plan does not name, apart from fix 1.
- Validator: `mcp__drm-copilot__validate_orchestration_artifacts` with `artifact_type: "plan"` reported `ok: true` after the fix.
