---
name: plan-design-traps
description: Planning traps seen in quicken_helper plans - percentage non-regression with shrinking files, Pyright errors in tests-first tasks for new APIs, Grep purity tokens in docstrings
metadata:
  type: feedback
---

Check these when writing atomic plans in this repository (observed while planning issue #38, 2026-12-02).

- Per-file coverage ACs here compare percentages with the Phase 0 baseline. A refactor that removes covered statements while an uncovered statement remains lowers the percentage. Read the Phase 0 missing lines (term-missing log of the previous issue's scratch run) and plan to remove or cover them through the public API.
- A tests-first `[expect-fail]` task that calls a not-yet-existing method or imports a not-yet-existing module produces Pyright strict errors in its task check. Either combine tests and module in one task (new module), or state the exact expected Pyright findings in the acceptance.
- Validator G11 reads "line" followed by digits as a line-number citation, so a coverage figure written as `line 99.42%` fails the plan gate; write "99.42% for lines" instead (seen on #67 remediation, 2026-12-05).
- A purity Grep (for example `logging`, `open(`) over a new module also matches docstrings and comments; tell the implementer to keep those tokens out of prose.
- Epic children that add tables (issue #64, 2026-12-04): child 1 storage registers package migrations only through the `MIGRATION_PROVIDERS` tuple of `quicken_helper/storage/catalog.py`. A "never edit child 1 files" rule blocks this; plan the one-element append and give dispositions to the tests that pin the tuple or the registry versions (storage catalog, selection `schema_versions`, and the integration-lane Postgres migration test).
- Fan-in merge plans (issue #64 vs #67, 2026-12-05): two children that each add N items change the same count pin from the same base value to the same new value, so git merges it cleanly and the merged value is wrong. Search every count pin, not only the conflict list: `test_contract_completeness` schema-file count, `test_sidecar_modules_import_no_network_or_schema_module` file count, `channels.test.ts` allowlist length, `v1-methods.test.ts` `expectedCount`. State the merged value as a derivation from the merged tree.
- Order model (issue #69 revision, 2026-12-05): the merged #64 `Order` raises `OrderInvariantError` at construction for `items_subtotal`/`order_total` mismatches and has no review-flag field; owner directive OD-25 set the rule "an order that does not reconcile is reported (reason, stated amounts) and not stored". Map tips, bag fees, and deposits into scalar `Order.fees`; `subtotal` is the gross item sum before `discounts`.
- Repo-wide no-drop (issue #68, 2026-12-05): Jest baseline is 100% on every metric and pytest about 99.6%, so the contract's "no repo-wide drop" rule effectively requires new files near 100%, not 85%; state that in the final-QA coverage tasks. Also `test_build_registry_registers_core_v1` pins the downstream package set.
- Plans written before upstream children merge carry stale count pins and stale default-list tests (issue #65 revision, 2026-12-05: method counts 16 vs 31, `ORDER_SOURCES ships empty`, OrdersView empty-registry test rendering the default list). On every revision after a merge, re-grep each pinned count and every test that reads a registry default before keeping a disposition.
- Order model invariants of #64 (`quicken_helper/orders/invariants.py`) are exact-equality with zero tolerance; a retailer adapter must map amounts so evaluated checks hold by construction or leave operands `None`, and must not map a tax-inclusive column (Amazon `Total Owed`) to `OrderItem.line_total`.
- Integration-sync merge plans (issue #70, 2026-12-06): while unmerged paths remain, conflicted modules cannot be imported or type-checked, so per-task test selections are deferred to one task after the last resolution; name a split in advance for a shared table file near 800 lines (`v1-methods.ts`), because both children add entries; and judge merged-head coverage separately for this branch's code and the integration tip's code, since the `Phase 0 baseline` never measured the other children's files.
- Owner-directive decision file (issue #70 cycle 3, 2026-12-06): the `<agent_id>` folder is not the worktree name. Write the decision file first, before the plan; the pass-down hook's deny message states the exact path and the clock value to use, and it blocks every other Write until the file exists.

**Why:** each of these makes an acceptance condition unsatisfiable or a task check fail for reasons outside the task.
**How to apply:** run through these during the adversarial self-review of every plan here.
