# Feature Audit: Amazon Export Adapter (#65), remediation cycle 1 re-audit

---

**Audit Date:** 2026-12-06
**Feature Folder:** `.dev/active/0065-amazon-export-adapter`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/amazon-export-adapter-65-exec-r3`
**Work Mode:** `full-feature`
**Audit Type:** Remediation re-audit (cycle 1 exit; epic #62 child 4, fast mode, `child_ci: integration_only`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration`; merge base `31e0ea028d6401993e8132d82cf971756691e0bc` (unchanged since the previous review).
- **Head:** `b9e2a9425fb3c8972298d66367b76df5304cd2f5` (feature change at `83f74bca3fa9821b042c7a0ede06a4d08fa3af17`). No pull request and no workflow run exist.
- **Previous review:** head `cc75526`; `feature-audit.2026-12-05T15-03.md` (24 PASS, U2 PARTIAL, AC15 UNVERIFIED).
- **Evidence sources:** `git diff 62c2aed..HEAD` (code and test files), direct reading of `desktop/renderer/orders/OrdersView.tsx` and `tests/desktop/renderer/orders/OrdersView.test.tsx`, `desktop/renderer/orders/ordersFormat.ts` (`amountText`), `desktop/shared/protocol/v1-methods.ts` (`OrdersOrderItem`), reviewer re-read of `artifacts/typescript/coverage/coverage-summary.json`, and the cycle artifacts `evidence/qa-gates/final-ts-static.2026-12-06T00-27.md`, `final-jest.2026-12-06T00-28.md`, `coverage-compare.2026-12-06T00-29.md`, `self-review.2026-12-06T00-31.md`, `evidence/other/ac-tracking.U2.2026-12-06T00-30.md`.
- **Requirements source:** `spec.md` `## Acceptance Criteria` (AC1 to AC15) and `user-story.md` `## Acceptance Criteria` (U1 to U11).
- **Scope note:** AC15 includes the `Privacy scan` job and the CI toolchains, which no workflow run has produced; it is pending integration CI and is not a finding under `child_ci: integration_only`. OD-24 stays in force; OD-26 permitted one additive edit to two #64 files. The reviewer did not re-run format, lint, type checks, or tests; results are read from the final-QC artifacts, and the coverage file freshness is tied to the head by the file contents below.

### Verification of the cycle change

- `git diff 62c2aed..HEAD` outside `.dev/`: exactly two files, `desktop/renderer/orders/OrdersView.tsx` (+1 line) and `tests/desktop/renderer/orders/OrdersView.test.tsx` (+51 lines). No deletion; no other source, contract, config, or Python file changed since the prior head (the commit `62c2aed` itself changed only review records and agent memory).
- Additive: the existing item text node `${item.description}: ${item.quantity} for ${amountText(item.line_total)}` is unchanged; the new text is a child `<span>` ` unit price ${amountText(item.unit_price)}, item tax ${amountText(item.item_tax)}`. Existing assertions are unchanged (the test diff holds only added lines), and the existing exact-text query `Synthetic widget: 1 for 40.00` still matches the `li` own text.
- `amountText` returns the exact string from `orders.get` or `Not stated` for null; `OrdersOrderItem.unit_price` and `item_tax` are `string | null`. No numeric conversion occurs, so amounts stay exact to the cent.
- Two tests were added: `shows unit price and item tax on each item line` (values `12.34` and `0.99`, plus the unchanged item text) and `shows Not stated for a null unit price and item tax` (both branches of `amountText` on the item line).
- Coverage of `OrdersView.tsx` re-read from `coverage-summary.json`: 76/76 lines, 25/25 branches (100% / 100%); repository total 2000/2000 lines and 1111/1111 branches. Test file and production file sizes: 332 and 343 logical lines (below 500).

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0065-amazon-export-adapter/spec.md` — AC1 to AC15
- `.dev/active/0065-amazon-export-adapter/user-story.md` — U1 to U11

The criteria texts are unchanged from the previous review (`feature-audit.2026-12-05T15-03.md`, section Acceptance Criteria Inventory).

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| AC1 | Adapter; ZIP, nested ZIP, folder | PASS | Unchanged since `cc75526`; `final-pytest.2026-12-05T14-53.md` (3173 passed) | `git diff cc75526..HEAD -- quicken_helper tests/orders tests/sidecar contracts` (no path) | |
| AC2 | Header classification and errors | PASS | Same as AC1 | same | |
| AC3 | Decimal parsing and amount mapping | PASS | Same as AC1 | same | |
| AC4 | Non-USD skipped and counted | PASS | Same as AC1 | same | |
| AC5 | Per-shipment charges | PASS | Same as AC1 | same | |
| AC6 | Returns and refunds | PASS | Same as AC1 | same | |
| AC7 | Start date and cancelled rows | PASS | Same as AC1 | same | |
| AC8 | Idempotent re-import | PASS | Same as AC1 | same | |
| AC9 | Typed errors; no cell value; partial import and repair | PASS | Same as AC1; OD-24 behavior unchanged | same | |
| AC10 | Sidecar method | PASS | Same as AC1 | same | |
| AC11 | Python contract files | PASS | Same as AC1; no contract file changed | same | |
| AC12 | TypeScript contract and allowlist | PASS | `final-jest.2026-12-06T00-28.md` (78 suites, 770 passed); contract files unchanged | `final-jest` | |
| AC13 | Panel | PASS | Panel files unchanged; `AmazonImportPanel.test.tsx` passes in the 770-test run | `final-jest` | |
| AC14 | Per-file coverage and fixture rules | PASS | Changed TypeScript production files remain at 100% / 100%; `OrdersView.tsx` 100% / 100% (re-read) | `coverage-summary.json` re-read | |
| AC15 | Toolchains and `Privacy scan` job | UNVERIFIED | Local part verified: `final-ts-static.2026-12-06T00-27.md` all five steps exit 0; Python artifacts unchanged since `cc75526`. CI jobs not run | `final-*` artifacts | Pending integration CI; non-blocking; stays unchecked |
| U1 | ZIP in the panel; nested ZIP and folder via sidecar | PASS | AC1, AC13 | `final-pytest`, `final-jest` | |
| U2 | Items show description, quantity, unit price, line total, item tax | PASS | `OrdersView.tsx` line 95 (description, quantity, line total) and line 96 (unit price, item tax through `amountText`); tests `shows unit price and item tax on each item line` and `shows Not stated for a null unit price and item tax` pass in `final-jest.2026-12-06T00-28.md` (770 passed); the data side was verified in the previous review (AC3, `OrdersOrderItem`) | reviewer read of `OrdersView.tsx`, `ordersFormat.ts`, `OrdersView.test.tsx`; `final-jest` | Newly verified; the box in `user-story.md` is checked (`[x]`) and is correct |
| U3 | One charge per shipment; unshipped flagged | PASS | AC5 | `final-pytest` | |
| U4 | Non-USD not imported; count reported | PASS | AC4 | `final-pytest`, `final-jest` | |
| U5 | Returns and refunds | PASS | AC6 | `final-pytest` | |
| U6 | Start date and cancelled lines | PASS | AC7 | `final-pytest` | |
| U7 | No duplicates on re-import | PASS | AC8 | `final-pytest` | |
| U8 | Damaged export stops with file, column, row; nothing saved | PASS | AC2, AC9 | `final-pytest`, `final-jest` | |
| U9 | Progress, cancel, re-import completes | PASS | AC9, AC13 | `final-pytest`, `final-jest` | |
| U10 | Line total rule; reconciliation flag; inconsistent order stops | PASS | AC3 | `final-pytest` | |
| U11 | Ignored files and unrecognized columns; no address or payment detail | PASS | Unchanged since `cc75526` | `final-pytest` | |

---

## Summary

**Overall Feature Readiness:** READY for integration CI (all locally verifiable criteria PASS; AC15 CI part pending)

**Criteria summary:**
- **PASS:** 25 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 1 criterion (AC15; local part verified, CI part pending integration CI and non-blocking)
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. AC15: the CI job `Privacy scan` with owner patterns and the CI toolchains have not run.

**Recommended follow-up verification steps:**

1. On the integration branch, confirm `Privacy scan`, `quality-checks7`, `desktop / TypeScript toolchain`, `Desktop packaging smoke`, and `CI Required Gate`; then check off AC15.
2. Consider the non-blocking notes of the previous code review (folder-path error mapping; `v1-methods.ts` size advisory).

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files.
- Criteria evaluated as **UNVERIFIED** stay unchecked with the reason recorded above.

U2 is newly verified by this review. The executor checked the box in `user-story.md` at `83f74bc`/`b9e2a94` after the final Jest gate; the reviewer confirmed the evidence (code, tests, and gate) and left the checkbox as it is, since only the `- [ ]` to `- [x]` change was made and the criterion text is unchanged. The 24 other PASS items were already checked and are confirmed. AC15 in `spec.md` remains unchecked. No source file was edited by this review.

### AC Status Summary

- Source: `.dev/active/0065-amazon-export-adapter/spec.md`, `.dev/active/0065-amazon-export-adapter/user-story.md`
- Total AC items: 26
- Checked off (delivered): 25
- Remaining (unchecked): 1
- Items remaining: AC15 "The Python toolchain (Black, Ruff, Pyright strict) and the TypeScript toolchain (format, lint, typecheck, `lint:arch`, Jest, renderer build) pass, and the `Privacy scan` over the branch is green with only synthetic content. (pending integration CI)"

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0065-amazon-export-adapter/spec.md` | 15 | 14 | 1 | AC15 pending integration CI |
| `.dev/active/0065-amazon-export-adapter/user-story.md` | 11 | 11 | 0 | U2 newly verified and checked |
