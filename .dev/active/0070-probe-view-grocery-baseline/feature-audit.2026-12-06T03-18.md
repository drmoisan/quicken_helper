# Feature Audit: Probe View and Grocery Baseline (#70)

---

**Audit Date:** 2026-12-06
**Feature Folder:** `.dev/active/0070-probe-view-grocery-baseline`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/probe-view-grocery-baseline-70-exec-r2`
**Work Mode:** `full-feature`
**Audit Type:** Delta re-audit (R6, concurrent review mode) of `f634de2..7e660aa` after the PASS at `f634de2b8798628961c84d407ef938e3224e48b6`; evaluation of the re-audit (R5) after remediation cycle 3 carried (epic #62 child, fast mode, `child_ci: integration_only`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` at `ed1222128dbf7eddd84ddfe135d66a0e1b672bc3` (contained in the head through the merge `8adba9c`)
- **Head branch/commit:** `feature/probe-view-grocery-baseline-70-exec-r2` (commit `7e660aad03a5cb4456487923e56fe76fc5ec5b15`; merged code head `8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6`; no pull request and no workflow run)
- **Merge base:** `ed1222128dbf7eddd84ddfe135d66a0e1b672bc3`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (refreshed at `f634de2`, one Markdown-only commit behind the reviewed head), `git diff ed12221..HEAD`, and `git diff f634de2 7e660aa` for the delta
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt` (same head as the summary)
  - Feature evidence: `evidence/baseline/*`, the cycle 3 task checks under `evidence/other/`, `final-qc-python-static.2026-12-06T02-52.md`, `final-qc-typescript-static.2026-12-06T02-52.md`, `final-qc-pytest.2026-12-06T02-53.md`, `final-qc-jest.2026-12-06T02-53.md`, `coverage-comparison.2026-12-06T02-58.md`, `invariants-privacy.2026-12-06T02-58.md`, `ac-recheck.2026-12-06T02-58.md`, `local-final-qc.2026-12-06T02-59.md`, `remediation-plan.2026-12-06T02-25.md`
  - Additional evidence of this delta review: reviewer privacy scans (range mode from `f634de2` and from the merge base to `HEAD`; EXIT 0, all rules 0); the delta file list (four Markdown files)
  - Additional evidence carried from the review at `f634de2` (not repeated): reviewer re-read of both coverage files; reviewer launcher runs of the merged registration selections (1003 pytest tests and 154 Jest tests passed); comparison of every union file with both merge parents (details in `code-review.2026-12-06T03-18.md`)
- **Feature folder used:** `.dev/active/0070-probe-view-grocery-baseline`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (S-1 to S-26) and `user-story.md` `## Acceptance Criteria` (U-1 to U-18)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The `## Definition of Done` checkboxes of `spec.md` are outside the acceptance-criteria section and are not counted.
- **Scope note:** S-25 includes the CI `Privacy scan` job, which runs on the integration pull request (`child_ci: integration_only`). Its local parts pass; the criterion stays unchecked as a non-blocking pending-integration-CI item. `Desktop packaging smoke` and the Postgres apply of the merged provider tuple are also pending integration CI and are not acceptance criteria of this child.
- **Delta carry-over note:** `f634de2..7e660aa` is one commit that adds `policy-audit.2026-12-06T03-12.md`, `code-review.2026-12-06T03-12.md`, and `feature-audit.2026-12-06T03-12.md` and appends one paragraph to one reviewer-memory file. No production, test, contract, configuration, or workflow file and no acceptance-criteria source file is in the delta, so every status in the evaluation table below is the status of the audit at `f634de2` (`feature-audit.2026-12-06T03-12.md`), carried unchanged; the statements "reviewer launcher run", "reviewer script", and "reviewer count" in the table refer to the runs of that audit on the identical code tree. The reviewer privacy scan was run again on `7e660aa`.
- **Carry-over note:** the previous full audit (`feature-audit.2026-12-06T02-10.md`, head `2b84df6`) evaluated every criterion against the delivered code. Since then the only code change is the merge commit `8adba9c`. The production and test files of this branch outside the 22 union files are byte-identical to the pre-merge head, so their evaluation is carried and confirmed by the full final-QC runs on the merged head; the criteria that touch a union file (S-5, S-6, S-7, S-18, S-21, S-23, S-26, U-5, U-18) were evaluated again against the merged tree.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0070-probe-view-grocery-baseline/spec.md` — S-1 to S-26 (numbered in source order)
- `.dev/active/0070-probe-view-grocery-baseline/user-story.md` — U-1 to U-18 (numbered in source order)

### From spec.md

1. S-1: `probe.run` report text equals `run_probe` for a synthetic fixture, with a negative control.
2. S-2: legacy probe tests pass unmodified and `qdx_probe.py` is unchanged.
3. S-3: a missing QDX path returns -32003 `not_found` and starts no task.
4. S-4: finished result paths follow the CLI derivation; `OSError` maps to -32003 and `BadZipFile` to -32603.
5. S-5: each of the six methods has a schema and examples, and every example validates.
6. S-6: contract tests on both sides assert the added names as a subset, and literal counts are updated.
7. S-7: `PROTOCOL_VERSION` is `"1.0"` and no existing method schema is modified.
8. S-8: a listed item is tagged `List`; an item on neither list is classified through `GroceryJudge` and tagged `Judgment`.
9. S-9: deposit inheritance and the orphan deposit rule.
10. S-10: organic, premium brand, and chicken nuggets mappings.
11. S-11: `grocery.lists.correct` writes the list file, records a correction, changes the version, and a later analysis tags `List`.
12. S-12: baseline resolution order: override, BLS value for the purchase month or the latest earlier month, estimated.
13. S-13: BLS API v1 without a key, v2 with a key, no prompt, fallback to the cache and then `estimated`.
14. S-14: unit conversion in `Decimal` and the three estimated reasons.
15. S-15: line arithmetic with one ROUND_HALF_EVEN step and the research example.
16. S-16: per transaction and for the report totals the buckets equal the grocery pre-tax subtotal; a forced mismatch is stored, counted, and returned.
17. S-17: Hypothesis properties in `test_buckets_properties.py`.
18. S-18: results stored through grocery migrations, read back as `Decimal`, identical rows on a repeated run.
19. S-19: disabled setting gives status `disabled` with no judgment request and no price lookup.
20. S-20: a judgment request carries only `description` and `merchant`.
21. S-21: the grocery report view (analysis on open, totals, rows with source tags, mismatch errors, corrections, override status, no export).
22. S-22: the Probe view (three path fields with bridge dialogs, report text, summary lines, inline missing-QDX error, `task.cancel`).
23. S-23: each new or modified production file meets the `CLAUDE.md` coverage thresholds.
24. S-24: no money or price value passes through `float`; protocol decimals are fixed-point.
25. S-25: every fixture, example, list entry, and override table is synthetic, user files are not committed, and the CI `Privacy scan` job passes.
26. S-26: `npm run lint:arch` passes, the preload bridge is unchanged, and no file exceeds the hard file-size limit.

### From user-story.md

1. U-1: Probe path fields with Browse buttons over `openFile` and `saveFile`.
2. U-2: Probe report text equals `run_probe`; CLI tests pass unchanged.
3. U-3: CLI summary lines when an output path is given.
4. U-4: a missing QDX path gives an inline error naming the path, and no task starts.
5. U-5: opening the grocery report view starts `grocery.analysis.run` without a prompt.
6. U-6: each analyzed item shows a classification and a source tag.
7. U-7: a bottle deposit takes the classification of the preceding grocery item.
8. U-8: organic and premium-brand equivalents.
9. U-9: a correction updates the list file, and the next analysis tags the description `List`.
10. U-10: each necessary item shows its baseline source, chosen in the order override, BLS, estimated.
11. U-11: pack sizes are converted; an unreadable size is estimated with a review flag.
12. U-12: bucket definitions.
13. U-13: per transaction and for the report the buckets sum exactly to the grocery pre-tax subtotal, and a mismatch is shown as an error.
14. U-14: turning off the setting stops all analysis, and the view states it.
15. U-15: only the description and the merchant are sent to the LLM.
16. U-16: exact decimal bucket amounts; no export to Quicken.
17. U-17: override prices, the list file, and any BLS key stay local; the repository holds synthetic examples.
18. U-18: `protocol_version` stays `1.0`; schemas, examples, and contract tests on both sides.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| S-1 | Probe report parity | PASS | `tests/sidecar/test_sidecar_probe_parity.py` | `final-qc-pytest.2026-12-06T02-53.md`; reviewer launcher run of `tests/sidecar` | |
| S-2 | Legacy probe unchanged | PASS | `invariants-privacy.2026-12-06T02-58.md` check 3: no file listed | reviewer changed-path list | |
| S-3 | Missing QDX -32003 | PASS | `test_probe_run_missing_qdx_is_32003_not_found` | `final-qc-pytest`; reviewer launcher run | |
| S-4 | Finished paths and error mapping | PASS | `test_probe_run_report_paths_follow_cli_derivation`, `test_probe_run_maps_os_error_to_32003`, `test_probe_run_maps_bad_zip_to_32603` | same | |
| S-5 | Schemas and examples | PASS | 6 schemas and their examples; `test_every_example_validates`, `test_contract_completeness` (63 schema files on the merged tree) | same; reviewer count of the schema files | Re-evaluated on the merged tree |
| S-6 | Subset assertions on both sides; counts updated | PASS | `test_added_methods_are_in_handshake`; `added methods are a subset of METHOD_NAMES`; merged pins 57 method names, 52 allowlist entries, 63 schema files | `final-qc-pytest`, `final-qc-jest`; reviewer launcher runs; reviewer derivation of each count | Pins equal the derived values (code review) |
| S-7 | Protocol version 1.0 | PASS | `test_protocol_version_stays_1_0`; no modified, deleted, or renamed file under `contracts/sidecar-protocol/v1/methods` (check 9), including the schemas of #65, #68, and #69 | reviewer changed-path list | |
| S-8 | `List` and `Judgment` classification | PASS | `test_list_match_precedes_judgment`, `test_run_without_loaded_qif_sends_one_judgment_request`, `test_fallback_line_is_judged_again_by_a_later_run` | `final-qc-pytest` | Carried; files unchanged by the merge |
| S-9 | Deposit inheritance | PASS | deposit tests of `test_grocery_buckets.py`; `test_deposit_after_a_rejudged_item_inherits_the_new_class` | same | Carried |
| S-10 | Organic, premium brand, chicken nuggets | PASS | `test_grocery_normalize.py`; `test_override_lookup_by_baseline_equivalent` | same | Carried |
| S-11 | `grocery.lists.correct` | PASS | `test_correct_saves_list_and_records_correction`, `test_correction_then_run_tags_list` | same | Carried |
| S-12 | Baseline resolution order | PASS | `test_override_wins_over_bls`, `test_cached_earlier_month_does_not_answer_a_later_published_month` | same | Carried |
| S-13 | BLS v1 and v2, fallbacks | PASS | `test_v1_without_key_and_v2_with_key`, `test_failure_falls_back_to_cache_then_none` | same | Carried |
| S-14 | Unit conversion and reasons | PASS | `test_grocery_units.py` | same | Carried |
| S-15 | Line arithmetic and research example | PASS | `test_research_example_buckets`, `test_baseline_line_rounds_half_even_once` | same | Carried |
| S-16 | Partition per transaction and report; mismatch | PASS | `test_transaction_check_reports_ok_and_mismatch`, `test_forced_mismatch_counts_and_reports`, the reconciliation tests | same | Carried |
| S-17 | Hypothesis properties | PASS | `tests/grocery/test_buckets_properties.py` | same | Carried |
| S-18 | Storage through migrations | PASS | `test_grocery_migrations.py` (provider position pin 5 for the merged six-provider tuple), `test_grocery_repository.py`, `test_migration_providers_is_explicit_tuple` | `final-qc-pytest`; reviewer launcher run; reviewer import of `MIGRATION_PROVIDERS` | Re-evaluated; Postgres apply pending integration CI |
| S-19 | Disabled setting | PASS | `test_analysis_disabled_makes_no_judgment_or_price_lookup` | `final-qc-pytest` | Carried |
| S-20 | Judgment payload fields | PASS | `test_judge_payload_carries_only_description_and_merchant` | same | Carried |
| S-21 | Grocery report view | PASS | `tests/desktop/renderer/grocery/`; `app.startup-busy.test.tsx` passes with the merged `App`, whose Orders view mounts the #69 panels | `final-qc-jest.2026-12-06T02-53.md`; reviewer launcher run | Re-evaluated on the merged root |
| S-22 | Probe view | PASS | `tests/desktop/renderer/probe/` (the adapter test's bridge fake holds the two #69 bridge members) | `final-qc-jest`; reviewer launcher run | |
| S-23 | Per-file coverage thresholds | PASS | `coverage-comparison.2026-12-06T02-58.md`: 44 file rows at 100% / 100%; reviewer re-read: no changed production file below 100% | reviewer script over both coverage reports | |
| S-24 | No `float` for money; fixed-point decimals | PASS | `test_decimal_serialized_fixed_point`, `test_grocery_money_fields_reference_decimal`; check 4 lists 6 non-money matches | `final-qc-pytest`; `invariants-privacy.2026-12-06T02-58.md` | Carried |
| S-25 | Synthetic data; CI `Privacy scan` | UNVERIFIED | Local parts pass: reviewer range scan all 0; tree scan all 0 (`invariants-privacy` check 1); only the default list resource is tracked. The CI job has not run for this head | reviewer privacy scan | Non-blocking, pending integration CI; stays unchecked |
| S-26 | `lint:arch`, bridge, file size | PASS | `final-qc-typescript-static.2026-12-06T02-52.md` (0 violations over 122 modules); no file under `desktop/preload`, `desktop/main`, `desktop/shared/ipc` in the diff; largest file 778 lines | reviewer changed-path list and line count | Three advisory-tier Warnings |
| U-1 | Probe fields and Browse buttons | PASS | `ProbeView.test.tsx` | `final-qc-jest` | |
| U-2 | Report text parity; CLI tests unchanged | PASS | S-1, S-2 | same | |
| U-3 | CLI summary lines | PASS | `shows the summary lines when an output path was given` | same | |
| U-4 | Inline missing-QDX error | PASS | `shows the not_found error inline naming the path without progress` | same | |
| U-5 | Analysis starts on open without a prompt | PASS | `invokes grocery.analysis.run once on open across a re-render`; `starts the analysis only after both start-up reads are answered`; `no view shows a busy error after start-up` on the merged `App` | `final-qc-jest`; reviewer launcher run | Re-evaluated on the merged root |
| U-6 | Classification and source tag shown | PASS | `GroceryTransactionRows.test.tsx`; S-8 | `final-qc-jest` | |
| U-7 | Deposit classification | PASS | S-9 | `final-qc-pytest` | |
| U-8 | Organic and premium-brand equivalents | PASS | S-10 | same | |
| U-9 | Correction updates the list file | PASS | S-11 | same | |
| U-10 | Baseline source shown in precedence order | PASS | S-12; `ItemRow` shows the source | `final-qc-pytest`, `final-qc-jest` | |
| U-11 | Pack sizes; unreadable size estimated and flagged | PASS | S-14 | `final-qc-pytest` | |
| U-12 | Bucket definitions | PASS | S-15 | same | |
| U-13 | Exact sums; mismatch shown as an error | PASS | `renders a mismatch row as an error`; S-16 | `final-qc-pytest`, `final-qc-jest` | |
| U-14 | Analysis-off state | PASS | S-19; `shows that analysis is turned off when the finished status is disabled` | `final-qc-jest` | |
| U-15 | Only description and merchant sent | PASS | S-20 | `final-qc-pytest` | |
| U-16 | Exact decimals; no export | PASS | `keeps every decimal a string`; `offers no export control` | `final-qc-jest` | |
| U-17 | User data stays local; synthetic examples | PASS | `grocery_settings.py` resolves paths under the data directory and reads the key from the credential store; reviewer privacy scan | reviewer privacy scan | |
| U-18 | Protocol version 1.0 with contracts | PASS | S-5 to S-7 | `final-qc-pytest`, `final-qc-jest` | Re-evaluated on the merged tree |

---

## Summary

**Overall Feature Readiness:** READY

**Criteria summary:**
- **PASS:** 43 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 1 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None blocking. S-25 is UNVERIFIED only for its CI half: the `Privacy scan` job with owner patterns runs on the integration pull request.

**Closure of the cycle 3 finding:**

1. `fast-mode-merge-conflict`: closed. The integration tip `ed12221` is merged in `8adba9c` with both sides kept in the 12 conflicted files and in the auto-merged files; the count pins equal the values derived from the merged tree; `v1-methods.ts` has 778 lines; the full final QA passed on the merged code tree, and `local-final-qc.2026-12-06T02-59.md` carries `Head: 8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6`.

**Recommended follow-up verification steps:**

1. On the integration pull request, confirm `Privacy scan` and then check S-25.
2. On the integration pull request, confirm `Desktop packaging smoke` and `Postgres integration (Linux)`.
3. At the epic level, decide how the #69 start-up sync and the #70 start-up analysis share the single task slot of the sidecar (code review, Medium hand-off, no criterion of this child).

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files.
- Criteria evaluated as **PARTIAL**, **FAIL**, or **UNVERIFIED** are left unchecked.

No checkbox was changed by this review. `spec.md`, `user-story.md`, and `issue.md` do not differ between `334ac09` and the reviewed head `7e660aa` (reviewer `git diff --stat` in this delta review: no change; 25 checked and 1 unchecked in `spec.md`, 18 checked and 0 unchecked in `user-story.md`). The 43 checked items are confirmed PASS on the merged head. S-25 is unchecked and stays unchecked pending integration CI.

### AC Status Summary

- Source: `.dev/active/0070-probe-view-grocery-baseline/spec.md`, `.dev/active/0070-probe-view-grocery-baseline/user-story.md`
- Total AC items: 44
- Checked off (delivered): 43
- Remaining (unchecked): 1
- Items remaining: S-25 ("Every fixture, example, list entry, and override table in the branch is synthetic, the override table and working list file are not committed, and the CI `Privacy scan` job passes. (pending integration CI)").

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0070-probe-view-grocery-baseline/spec.md` | 26 | 25 | 1 | Checkbox-backed; S-25 pending integration CI |
| `.dev/active/0070-probe-view-grocery-baseline/user-story.md` | 18 | 18 | 0 | Checkbox-backed |
