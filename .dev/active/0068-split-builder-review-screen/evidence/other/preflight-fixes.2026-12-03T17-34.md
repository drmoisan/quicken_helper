# Preflight Fixes

Timestamp: 2026-12-03T17-34
Plan: .dev/active/0068-split-builder-review-screen/plan.2026-12-03T12-08.md
Signal: PREFLIGHT: REVISIONS REQUIRED (substantive defects returned separately; the fixes below are trivial and were applied in task text only)

## Fixes

1. [P0-T1] | missing input for a later citation | P3-T2 pins schema hashes "computed from the integration-branch base at P0-T1", but P0-T1 did not list that computation. Added to the P0-T1 content: the SHA-256 of the LF-normalized text of each pre-existing `methods/*.schema.json` file and of `common.schema.json` `$defs/split`.
2. [P3-T2] | stale count wording in touched test files | `tests/sidecar/test_sidecar_contract.py` states "16" in its module docstring and in the `drive_all_methods` and `test_dispatcher_messages_validate` docstrings, and `tests/sidecar/sidecar_harness.py` states "16" in the `D3_METHODS` comment. Added these wording updates to the P3-T2 file list, and stated that each review method in `drive_all_methods` must answer with a result (required by `answered == set(D3_METHODS)`).
3. [P4-T2] | existing-test disposition rationale (validator-blind class) | The disposition "the union change alters no runtime behavior" omitted that mounting `ReviewView` in `app.tsx` changes the App render. Stated the conditions under which `app.test.tsx`, `app.convert.test.tsx`, and `app.status-banner.test.tsx` stay unchanged: no role `status` element (`getByRole("status")` and `queryByRole("status")`), no `Transactions` tab, no `Input file` label, and no throw on the fake client's default `{task_id}` result for `review.rows.list`.
4. [P2-T1] | existing-test disposition missing (validator-blind class) | `tests/test_import_side_effects.py` re-executes every module body under `quicken_helper`, including the new `quicken_helper/splits/` modules. Added its disposition (unchanged) and the condition that no module body performs a registration that fails on a second execution.
5. [P5-T5] | search against files the plan creates (validator-blind class) | `scripts.privacy.check_private_data --mode tree` reads `git ls-files` and index blobs, so new untracked files would not be scanned. Added a precondition to stage new and modified files with `git add` before the scan.
