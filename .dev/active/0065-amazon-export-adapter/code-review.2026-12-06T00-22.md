# Code Review: Amazon Export Adapter (#65), remediation cycle 1 re-audit

---

**Review Date:** 2026-12-06
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0065-amazon-export-adapter`
**Base Branch:** `origin/epic/all-in-one-helper-integration` at merge base `31e0ea028d6401993e8132d82cf971756691e0bc`
**Head Branch:** `feature/amazon-export-adapter-65-exec-r3` at `b9e2a9425fb3c8972298d66367b76df5304cd2f5`
**Review Type:** Remediation re-audit (cycle 1 exit; fast mode, `child_ci: integration_only`)

---

## Executive Summary

Since the previous reviewed head (`62c2aed`, code identical to `cc75526`), the code changed in two files only: `desktop/renderer/orders/OrdersView.tsx` (+1 line) and `tests/desktop/renderer/orders/OrdersView.test.tsx` (+51 lines). Both are the #64 files OD-26 permitted. The change adds the unit price and item tax to each item line of the order detail through the existing `amountText` helper, inside a new child `<span>`, and leaves the existing text node and every existing assertion unchanged. The remaining branch content was reviewed in the previous cycle and is unchanged (`git diff cc75526..HEAD` lists no Python, contract, or other renderer file).

The previous Blocker (U2) is resolved. No new finding of Blocker or Major severity. The previous Minor, Nit, Info, and Warning rows remain valid and non-blocking.

**Top 3 risks:**
1. Every export column is an unverified assumption from third-party sources (spec Constraints); unchanged from the previous review.
2. `ExportOrderError` on refunds that exceed `line_total + item_tax` fails the whole import; unchanged.
3. `v1-methods.ts` is at 755 logical lines; the next child that adds methods can pass the 800-line hard limit.

**PR readiness recommendation:** Ready for integration CI; AC15 is pending integration CI.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Info | `desktop/renderer/orders/OrdersView.tsx` | line 96, `OrderDetail` item `li` | Resolved: the former Blocker `unit-price-and-item-tax-not-shown`. The `li` keeps its text node and gains `<span>` ` unit price ${amountText(item.unit_price)}, item tax ${amountText(item.item_tax)}`. Amounts are shown as the strings the sidecar returns, so they stay exact to the cent; a null value shows `Not stated`. | None. | Confirms U2 on the display side. | `OrdersView.tsx` lines 93-98; `ordersFormat.ts` `amountText`; `v1-methods.ts` `OrdersOrderItem` |
| Info | `tests/desktop/renderer/orders/OrdersView.test.tsx` | two added tests | The tests follow Arrange-Act-Assert, use the fake bridge and the existing helpers, cover values and the null branch, and also assert the unchanged item text. No timer, file, or network use. | None. | Test quality check of the cycle change. | test diff `62c2aed..HEAD` |
| Minor | `quicken_helper/orders/adapters/amazon/source.py`, `quicken_helper/sidecar/context.py` | `list_files` (`os.walk`) | Non-blocking, carried over: a nonexistent folder path yields an empty listing and then a layout error (-32004), not `OSError` (-32003). Only direct sidecar callers are affected. | Pass `onerror` to `walk` and add one test. | Misleading message for a mistyped path. | previous review |
| Minor | `quicken_helper/orders/adapters/amazon/adapter.py` | `_result` | Non-blocking, carried over: result counts re-derive the imported set from the start date. | Use the service's processed set when exposed. | Duplicated rule across a package boundary. | previous review |
| Nit | `quicken_helper/orders/adapters/amazon/mapper.py` | `_draft_item` | Carried over: `Product Name` is trimmed; the spec says "Kept as exported". | State the trim in the spec or drop it. | Wording consistency. | previous review |
| Nit | `quicken_helper/orders/adapters/amazon/adapter.py` | `_read_header` | Carried over: the entry is decoded twice. | Decode once if profiling shows a need. | Efficiency only. | previous review |
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 755 logical lines: at or above the 700-line advisory tier; unchanged this cycle. | Split the method map by family before the next child adds methods. | The next children add methods to the same file. | logical line count |

No Blocker or Major finding. Logical line counts of the two files changed this cycle: `OrdersView.tsx` 343, `OrdersView.test.tsx` 332.

---

## Implementation Audit

### TypeScript implementation audit

#### What changed well

- The change is one line of JSX plus two tests, confined to the two files OD-26 permitted; `OrdersView.tsx` keeps its existing structure and exports.
- It reuses `amountText`, so null amounts follow the existing `Not stated` convention and no new formatting code exists.
- No `any`, `as` assertion, suppression, or new dependency; `final-ts-static.2026-12-06T00-27.md` records format, lint, typecheck, `lint:arch`, and renderer build at exit 0.

#### Python implementation audit

No Python file changed since the previous review; the findings of the previous code review stand (read-complete-before-write, OD-24 per-order transactions with no atomicity emulation, bounded archive handling, counts-only logging).

---

## Test Quality Audit

- Reviewed: `tests/desktop/renderer/orders/OrdersView.test.tsx` (added tests read in full), `final-jest.2026-12-06T00-28.md` (78 suites, 770 passed, 0 failed), `coverage-compare.2026-12-06T00-29.md`, `self-review.2026-12-06T00-31.md`.
- Determinism and isolation: fake merge bridge; no wall-clock wait; no temporary file.
- Coverage: `OrdersView.tsx` 76/76 lines and 25/25 branches in the re-read `coverage-summary.json`; repository 2000/2000 lines and 1111/1111 branches.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | The change adds no literal other than synthetic test values `12.34` and `0.99`. |
| Money never in binary floating point | ✅ PASS | The added line renders strings through `amountText`; no `Number` conversion. |
| Synthetic data only | ✅ PASS | Test data are synthetic fixtures. |
| Architecture boundaries | ✅ PASS | `lint:arch` exit 0 in `final-ts-static.2026-12-06T00-27.md`. |

---

## Research Log

No external research was required.

---

## Verdict

The cycle change is additive, minimal, confined to the two permitted #64 files, and covered at 100% line and branch in `OrdersView.tsx`. The U2 Blocker of the previous review is resolved and no new blocking finding exists. The remaining notes are non-blocking.
