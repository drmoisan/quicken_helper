# Feature Audit: Probe View and Grocery Baseline (#70)

---

**Audit Date:** 2026-12-06
**Feature Folder:** `.dev/active/0070-probe-view-grocery-baseline`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/probe-view-grocery-baseline-70-exec-r1`
**Work Mode:** `full-feature`
**Audit Type:** Initial acceptance review (epic #62 child, fast mode, `child_ci: integration_only`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` (merge base `31e0ea028d6401993e8132d82cf971756691e0bc`)
- **Head branch/commit:** `feature/probe-view-grocery-baseline-70-exec-r1` (commit `6cb664db43bae4c7db3b4328f7820f8a1377f6dc`; code head `87c168720380a163435b4ec2fc5fa786798802ff`; no pull request and no workflow run)
- **Merge base:** `31e0ea028d6401993e8132d82cf971756691e0bc`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-05 23:57:41 UTC, head `6cb664d`, current) and `git diff 31e0ea02..HEAD`
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt` (same head)
  - Feature evidence: `evidence/baseline/*`, task checks under `evidence/other/`, phase gates P1 to P5, final-QC artifacts at 2026-12-05T23-52, `coverage-comparison.2026-12-05T23-52.md`, `invariants-privacy.2026-12-05T23-52.md`, `self-review.2026-12-05T23-53.md`, `evidence/other/plan-revision-decisions.2026-12-05T13-55.md`, `upstream-reconciliation.2026-12-05T13-46.md`
  - Additional evidence: reviewer privacy scans (range mode from the merge base to `HEAD`, and tree mode; EXIT 0, all rules 0); reviewer re-read of `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json`; direct inspection of the grocery, sidecar, settings, and renderer modules; four reviewer reproductions described in `code-review.2026-12-06T00-08.md`
- **Feature folder used:** `.dev/active/0070-probe-view-grocery-baseline`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (S-1 to S-26) and `user-story.md` `## Acceptance Criteria` (U-1 to U-18)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The `## Definition of Done` checkboxes of `spec.md` are outside the acceptance-criteria section and are not counted.
- **Scope note:** S-25 includes the CI `Privacy scan` job, which runs on the integration pull request (`child_ci: integration_only`). Its local parts pass; the criterion stays unchecked as a non-blocking pending-integration-CI item. `Desktop packaging smoke` (the grocery data file in the frozen sidecar) and the Postgres apply of the grocery migrations are also pending integration CI and are not acceptance criteria of this child.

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
| S-1 | Probe report parity | PASS | `tests/sidecar/test_sidecar_probe_parity.py` | `final-qc-pytest.2026-12-05T23-52.md` | |
| S-2 | Legacy probe unchanged | PASS | `git diff --stat` over `quicken_helper/legacy` and `tests/legacy`: no file | reviewer diff | |
| S-3 | Missing QDX -32003 | PASS | `test_probe_run_missing_qdx_is_32003_not_found`; `handlers_probe.py` lines 121-124 | `final-qc-pytest` | |
| S-4 | Finished paths and error mapping | PASS | `test_probe_run_report_paths_follow_cli_derivation`, `test_probe_run_maps_os_error_to_32003`, `test_probe_run_maps_bad_zip_to_32603` | same | |
| S-5 | Schemas and examples | PASS | 6 schemas and 14 examples added; `test_every_example_validates`, `test_contract_completeness` | same | |
| S-6 | Subset assertions on both sides | PASS | `test_added_methods_are_in_handshake`; `protocol-v1.contract.test.ts` | `final-qc-pytest`, `final-qc-jest` | |
| S-7 | Protocol version 1.0 | PASS | `test_protocol_version_stays_1_0`; no modified or deleted file under `contracts/sidecar-protocol/v1/methods` | reviewer diff | |
| S-8 | `List` and `Judgment` classification | PARTIAL | `test_list_match_precedes_judgment`, `test_unlisted_item_is_judged_and_tagged_judgment` pass against a fake judge. In the composed application the judge never sends a request: the single run on open has no loaded QIF, the fallback line is stored and reused (reviewer `probe1.py`) | `final-qc-pytest`; reviewer reproduction | Blocking finding 1 `grocery-judgment-unreachable-in-app` |
| S-9 | Deposit inheritance | PASS | deposit tests of `test_grocery_buckets.py`; `inherit_deposit_classes` | `final-qc-pytest` | |
| S-10 | Organic, premium brand, chicken nuggets | PASS | `test_grocery_normalize.py`; `test_override_lookup_by_baseline_equivalent` | same | |
| S-11 | `grocery.lists.correct` | PASS | `test_correct_saves_list_and_records_correction`, `test_correction_then_run_tags_list` | same | Non-blocking: a correction while the working file is invalid overwrites it (code review) |
| S-12 | Baseline resolution order | PARTIAL | `test_override_wins_over_bls`, `test_bls_used_without_override`, `test_estimated_when_no_price` pass. A cached earlier month answers a later purchase month whose value is published (reviewer `probe1.py`: March purchase priced with `2026-01`) | `final-qc-pytest`; reviewer reproduction | Blocking finding 2 `bls-cache-returns-earlier-month` |
| S-13 | BLS v1 and v2, fallbacks | PASS | `test_v1_without_key_and_v2_with_key`, `test_failure_falls_back_to_cache_then_none` | `final-qc-pytest` | |
| S-14 | Unit conversion and reasons | PASS | `test_grocery_units.py`; `test_unit_fallback_line_is_estimated_flagged_with_reason` | same | |
| S-15 | Line arithmetic and research example | PASS | `test_research_example_buckets`, `test_baseline_line_rounds_half_even_once` | same | |
| S-16 | Partition per transaction and report; mismatch | PARTIAL | `test_transaction_check_reports_ok_and_mismatch`, `test_forced_mismatch_counts_and_reports` pass. After the item set changes, the report keeps rows no current grocery item supports: a false `mismatch` and doubled totals (reviewer `probe3.py`) | `final-qc-pytest`; reviewer reproduction | Blocking finding 3 `stale-grocery-rows-in-report` |
| S-17 | Hypothesis properties | PASS | `tests/grocery/test_buckets_properties.py` | `final-qc-pytest` | |
| S-18 | Storage through migrations | PASS | `test_grocery_migrations.py`, `test_grocery_repository.py` | same | Postgres apply pending integration CI |
| S-19 | Disabled setting | PASS | `test_analysis_disabled_makes_no_judgment_or_price_lookup`; `analysis.py` lines 212-214 | same | |
| S-20 | Judgment payload fields | PASS | `test_judge_payload_carries_only_description_and_merchant` | same | |
| S-21 | Grocery report view | PASS | `tests/desktop/renderer/grocery/` (view, rows, panel, reducer, adapter tests) | `final-qc-jest.2026-12-05T23-52.md` | The view meets its own criterion; its automatic start affects the Orders view (blocking finding 4) |
| S-22 | Probe view | PASS | `tests/desktop/renderer/probe/` | same | |
| S-23 | Per-file coverage thresholds | PASS | `coverage-comparison.2026-12-05T23-52.md`; reviewer re-read: no changed production file below 100% | reviewer `cov.py` | |
| S-24 | No `float` for money; fixed-point decimals | PASS | `test_decimal_serialized_fixed_point`, `test_grocery_money_fields_reference_decimal`; the 6 `float` matches in `quicken_helper/grocery/` are a timeout type and prose | reviewer grep | The recorded count of 0 matches is inaccurate (Minor) |
| S-25 | Synthetic data; CI `Privacy scan` | UNVERIFIED | Local parts pass: reviewer range and tree scans all 0; only the default list resource is tracked. The CI job has not run for this head | reviewer privacy scans | Non-blocking, pending integration CI; stays unchecked |
| S-26 | `lint:arch`, bridge, file size | PASS | `final-qc-typescript-static.2026-12-05T23-52.md`; no file under `desktop/preload`, `desktop/main`, `desktop/shared/ipc` in the diff; largest file 784 lines | reviewer diff and line count | |
| U-1 | Probe fields and Browse buttons | PASS | `ProbeView.test.tsx` | `final-qc-jest` | |
| U-2 | Report text parity; CLI tests unchanged | PASS | S-1, S-2 | same | |
| U-3 | CLI summary lines | PASS | `shows the summary lines when an output path was given` | same | |
| U-4 | Inline missing-QDX error | PASS | `shows the not_found error inline naming the path without progress` | same | |
| U-5 | Analysis starts on open without a prompt | PASS | `invokes grocery.analysis.run once on open across a re-render` | same | |
| U-6 | Classification and source tag shown | PASS | `GroceryTransactionRows.test.tsx` | same | The tag is shown; see S-8 for how `Judgment` lines are produced |
| U-7 | Deposit classification | PASS | S-9 | `final-qc-pytest` | |
| U-8 | Organic and premium-brand equivalents | PASS | S-10 | same | |
| U-9 | Correction updates the list file | PASS | S-11 | same | |
| U-10 | Baseline source shown in precedence order | PASS | S-12 precedence tests; `ItemRow` shows the source | `final-qc-pytest`, `final-qc-jest` | The month selection defect is counted under S-12 |
| U-11 | Pack sizes; unreadable size estimated and flagged | PASS | S-14 | `final-qc-pytest` | |
| U-12 | Bucket definitions | PASS | S-15 | same | |
| U-13 | Exact sums; mismatch shown as an error | PARTIAL | `renders a mismatch row as an error` passes. A correct transaction can be shown as a mismatch, and totals can exceed the current grocery subtotal (finding 3) | reviewer reproduction | Blocking finding 3 |
| U-14 | Analysis-off state | PASS | S-19; `shows that analysis is turned off when the finished status is disabled` | `final-qc-jest` | |
| U-15 | Only description and merchant sent | PASS | S-20 | `final-qc-pytest` | |
| U-16 | Exact decimals; no export | PASS | `keeps every decimal a string`; `offers no export control` | `final-qc-jest` | |
| U-17 | User data stays local; synthetic examples | PASS | `grocery_settings.py` resolves paths under the data directory and reads the key from the credential store; reviewer privacy scans | reviewer privacy scans | |
| U-18 | Protocol version 1.0 with contracts | PASS | S-5 to S-7 | `final-qc-pytest`, `final-qc-jest` | |

---

## Summary

**Overall Feature Readiness:** NEEDS REVISION

**Criteria summary:**
- **PASS:** 39 criteria
- **PARTIAL:** 4 criteria
- **UNVERIFIED:** 1 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. `grocery-judgment-unreachable-in-app` (S-8): the analysis runs once when the application starts, without a loaded QIF, so no judgment request is ever sent, and the stored fallback line is reused by later runs.
2. `bls-cache-returns-earlier-month` (S-12): a cached earlier month is returned for a later purchase month.
3. `stale-grocery-rows-in-report` (S-16, U-13): stored rows are never removed, so the report can show a false mismatch or count a purchase twice.
4. `startup-analysis-busies-sidecar` (no criterion; regression of the Orders view): the automatic analysis task answers -32007 to the second start-up request of the Orders view; likely, not observed in a running application.

**Recommended follow-up verification steps:**

1. After the fixes, run the grocery, sidecar, and renderer test selections through the launcher and confirm one new failing-before test per finding.
2. Re-run the reviewer reproductions described in `code-review.2026-12-06T00-08.md`.
3. On the integration pull request, confirm `Privacy scan` (S-25), `Desktop packaging smoke`, and `Postgres integration (Linux)`.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files.
- Criteria evaluated as **PARTIAL**, **FAIL**, or **UNVERIFIED** are left unchecked.

No item was newly checked off by this review. The executor had checked S-8, S-12, S-16, and U-13; this review evaluates them as PARTIAL and unchecked them in `spec.md` and `user-story.md` (four uncommitted checkbox edits in the worktree, for the orchestrator to commit with the review artifacts). S-25 was already unchecked and stays unchecked pending integration CI. The other 39 items were already checked by the executor and are confirmed PASS.

### AC Status Summary

- Source: `.dev/active/0070-probe-view-grocery-baseline/spec.md`, `.dev/active/0070-probe-view-grocery-baseline/user-story.md`
- Total AC items: 44
- Checked off (delivered): 39
- Remaining (unchecked): 5
- Items remaining: S-8 ("An item that matches a necessary or discretionary list entry is classified from the list with source tag `List`, and an item on neither list is classified through `GroceryJudge` with source tag `Judgment`."); S-12 ("Baseline resolution returns the override table price when an entry exists, otherwise the mapped BLS value for the purchase month or the latest earlier month, otherwise price paid marked `estimated` with zero premium, and each line records its baseline source."); S-16 ("For every analyzed transaction and for the report totals, necessary plus premium plus discretionary equals the grocery pre-tax subtotal exactly, and a forced mismatch stores status `mismatch`, increments `mismatch_count`, and is returned by `grocery.report.get`."); S-25 ("Every fixture, example, list entry, and override table in the branch is synthetic, the override table and working list file are not committed, and the CI `Privacy scan` job passes. (pending integration CI)"); U-13 ("For each transaction and for the report, necessary, premium, and discretionary sum exactly to the grocery pre-tax subtotal, and a mismatch is shown as an error.").

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0070-probe-view-grocery-baseline/spec.md` | 26 | 22 | 4 | Checkbox-backed; S-8, S-12, S-16 unchecked by this review; S-25 pending integration CI |
| `.dev/active/0070-probe-view-grocery-baseline/user-story.md` | 18 | 17 | 1 | Checkbox-backed; U-13 unchecked by this review |
