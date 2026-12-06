# Feature Audit: Probe View and Grocery Baseline (#70)

---

**Audit Date:** 2026-12-06
**Feature Folder:** `.dev/active/0070-probe-view-grocery-baseline`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/probe-view-grocery-baseline-70-exec-r1`
**Work Mode:** `full-feature`
**Audit Type:** Delta review of `548cc8f` against the PASS re-audit at `2b84df6` (epic #62 child, fast mode, `child_ci: integration_only`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` (merge base `337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c`)
- **Head branch/commit:** `feature/probe-view-grocery-baseline-70-exec-r1` (commit `548cc8f863007a13bb4dfe2fc7ecb29b20f13306`; code tree of `cfa66ea5143a2ffc487374c0f0ec989364c89d37`; no pull request and no workflow run)
- **Merge base:** `337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c`
- **Evidence sources:**
  - Primary: `feature-audit.2026-12-06T02-10.md`, the full acceptance-criteria audit at head `2b84df6` (43 PASS, 1 UNVERIFIED pending integration CI), and `git diff 2b84df6 548cc8f` (five Markdown files: the three review artifacts of that audit and two agent-memory notes)
  - Secondary: `artifacts/pr_context.summary.txt` and `artifacts/pr_context.appendix.txt` were generated for head `2b84df6` and are stale by one commit; the repository has no collector script, so `git diff` against the merge base and against `2b84df6` was used
  - Feature evidence: `final-qc-*.2026-12-06T01-52.md`, `coverage-comparison.2026-12-06T01-52.md`, `invariants-privacy.2026-12-06T01-57.md`, `ac-recheck.2026-12-06T01-57.md`, as cited by the earlier audit
- **Feature folder used:** `.dev/active/0070-probe-view-grocery-baseline`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (S-1 to S-26) and `user-story.md` `## Acceptance Criteria` (U-1 to U-18)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources.
- **Scope note:** this document is a delta review. The delta holds no production, test, configuration, or contract file, and neither acceptance-criteria source file is in it (`git diff --stat 2b84df6 548cc8f` over `spec.md` and `user-story.md`: no output). Each verdict below is therefore the verdict of `feature-audit.2026-12-06T02-10.md`, carried to `548cc8f`; the evidence of each criterion is in that document under the same criterion number. No test was re-run. S-25 includes the CI `Privacy scan` job, which runs on the integration pull request and stays a non-blocking pending item.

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

In every row the evidence is the row of the same criterion in `feature-audit.2026-12-06T02-10.md` (head `2b84df6`), which applies to `548cc8f` because the delta changes no file that the criterion or its tests read.

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| S-1 | Probe report parity | PASS | carried: `tests/sidecar/test_sidecar_probe_parity.py` | `final-qc-pytest.2026-12-06T01-52.md` | |
| S-2 | Legacy probe unchanged | PASS | carried: `invariants-privacy.2026-12-06T01-57.md` check 3 | `git diff --name-only 2b84df6 548cc8f` (no legacy file) | |
| S-3 | Missing QDX -32003 | PASS | carried: `test_probe_run_missing_qdx_is_32003_not_found` | `final-qc-pytest` | |
| S-4 | Finished paths and error mapping | PASS | carried: the three `test_probe_run_*` mapping tests | same | |
| S-5 | Schemas and examples | PASS | carried: `test_every_example_validates`, `test_contract_completeness` | same | No contract file in the delta |
| S-6 | Subset assertions on both sides; counts updated | PASS | carried: merged pins 51 method names, 48 allowlist entries, 57 schema files | `final-qc-pytest`, `final-qc-jest` | |
| S-7 | Protocol version 1.0 | PASS | carried: `test_protocol_version_stays_1_0` | same | |
| S-8 | `List` and `Judgment` classification | PASS | carried: `test_run_without_loaded_qif_sends_one_judgment_request`, `test_fallback_line_is_judged_again_by_a_later_run` | `final-qc-pytest` | |
| S-9 | Deposit inheritance | PASS | carried: deposit tests of `test_grocery_buckets.py` | same | |
| S-10 | Organic, premium brand, chicken nuggets | PASS | carried: `test_grocery_normalize.py` | same | |
| S-11 | `grocery.lists.correct` | PASS | carried: `test_correct_saves_list_and_records_correction`, `test_correction_then_run_tags_list` | same | |
| S-12 | Baseline resolution order | PASS | carried: `test_override_wins_over_bls`, `test_cached_earlier_month_does_not_answer_a_later_published_month` | same | |
| S-13 | BLS v1 and v2, fallbacks | PASS | carried: `test_v1_without_key_and_v2_with_key`, `test_failure_falls_back_to_cache_then_none` | same | |
| S-14 | Unit conversion and reasons | PASS | carried: `test_grocery_units.py` | same | |
| S-15 | Line arithmetic and research example | PASS | carried: `test_research_example_buckets` | same | |
| S-16 | Partition per transaction and report; mismatch | PASS | carried: `test_forced_mismatch_counts_and_reports` and the three reconciliation tests | same | |
| S-17 | Hypothesis properties | PASS | carried: `tests/grocery/test_buckets_properties.py` | same | |
| S-18 | Storage through migrations | PASS | carried: `test_grocery_migrations.py`, `test_grocery_repository.py` | same | Postgres apply pending integration CI |
| S-19 | Disabled setting | PASS | carried: `test_analysis_disabled_makes_no_judgment_or_price_lookup` | same | |
| S-20 | Judgment payload fields | PASS | carried: `test_judge_payload_carries_only_description_and_merchant` | same | |
| S-21 | Grocery report view | PASS | carried: `tests/desktop/renderer/grocery/`, `app.startup-busy.test.tsx` | `final-qc-jest.2026-12-06T01-52.md` | |
| S-22 | Probe view | PASS | carried: `tests/desktop/renderer/probe/` | `final-qc-jest` | |
| S-23 | Per-file coverage thresholds | PASS | carried: `coverage-comparison.2026-12-06T01-52.md`, 44 file rows at 100% / 100% | delta holds no measured file | |
| S-24 | No `float` for money; fixed-point decimals | PASS | carried: `test_decimal_serialized_fixed_point` | `final-qc-pytest` | |
| S-25 | Synthetic data; CI `Privacy scan` | UNVERIFIED | Local parts pass at `2b84df6` (range and tree scans all 0); the two memory changes of the delta hold no personal or financial data (reviewer read of the diff). The CI job has not run for this head | `git diff 2b84df6 548cc8f -- .claude/agent-memory` | Non-blocking, pending integration CI; stays unchecked |
| S-26 | `lint:arch`, bridge, file size | PASS | carried: `final-qc-typescript-static.2026-12-06T01-52.md`; largest file 795 lines | delta holds Markdown only | |
| U-1 | Probe fields and Browse buttons | PASS | carried: `ProbeView.test.tsx` | `final-qc-jest` | |
| U-2 | Report text parity; CLI tests unchanged | PASS | carried: S-1, S-2 | same | |
| U-3 | CLI summary lines | PASS | carried | same | |
| U-4 | Inline missing-QDX error | PASS | carried | same | |
| U-5 | Analysis starts on open without a prompt | PASS | carried | same | |
| U-6 | Classification and source tag shown | PASS | carried: `GroceryTransactionRows.test.tsx`; S-8 | same | |
| U-7 | Deposit classification | PASS | carried: S-9 | `final-qc-pytest` | |
| U-8 | Organic and premium-brand equivalents | PASS | carried: S-10 | same | |
| U-9 | Correction updates the list file | PASS | carried: S-11 | same | |
| U-10 | Baseline source shown in precedence order | PASS | carried: S-12 | `final-qc-pytest`, `final-qc-jest` | |
| U-11 | Pack sizes; unreadable size estimated and flagged | PASS | carried: S-14 | `final-qc-pytest` | |
| U-12 | Bucket definitions | PASS | carried: S-15 | same | |
| U-13 | Exact sums; mismatch shown as an error | PASS | carried: S-16; `renders a mismatch row as an error` | `final-qc-pytest`, `final-qc-jest` | |
| U-14 | Analysis-off state | PASS | carried: S-19 | `final-qc-jest` | |
| U-15 | Only description and merchant sent | PASS | carried: S-20 | `final-qc-pytest` | |
| U-16 | Exact decimals; no export | PASS | carried | `final-qc-jest` | |
| U-17 | User data stays local; synthetic examples | PASS | carried; the delta adds no data file | earlier privacy scans; reviewer read of the memory diff | |
| U-18 | Protocol version 1.0 with contracts | PASS | carried: S-5 to S-7 | `final-qc-pytest`, `final-qc-jest` | |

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

**Recommended follow-up verification steps:**

1. On the integration pull request, confirm `Privacy scan` and then check S-25.
2. On the integration pull request, confirm `Desktop packaging smoke` and `Postgres integration (Linux)`.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files.
- Criteria evaluated as **PARTIAL**, **FAIL**, or **UNVERIFIED** are left unchecked.

No checkbox was changed by this review. Neither source file is in the delta, and the reviewer count at `548cc8f` matches the earlier audit: `spec.md` 25 checked and 1 unchecked, `user-story.md` 18 checked and 0 unchecked. S-25 is unchecked and stays unchecked pending integration CI.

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
