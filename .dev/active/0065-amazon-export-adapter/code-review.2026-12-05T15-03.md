# Code Review: Amazon Export Adapter (#65)

---

**Review Date:** 2026-12-05
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0065-amazon-export-adapter`
**Base Branch:** `origin/epic/all-in-one-helper-integration` at merge base `31e0ea028d6401993e8132d82cf971756691e0bc`
**Head Branch:** `feature/amazon-export-adapter-65-exec-r2` at `cc75526a4f47fe90d3acfbfffe20df8b66bbffac`
**Review Type:** First full review (epic #62 child 4, fast mode, `child_ci: integration_only`; no pull request and no workflow run)

---

## Executive Summary

`git diff 31e0ea0..cc75526` lists 86 files, 8113 insertions, and 138 deletions: 11 new and 2 modified Python production files, 3 new and 3 modified TypeScript production files, 4 new and 1 modified contract JSON files, tests, evidence, and agent-memory notes.

The reviewer read `adapter.py`, `source.py`, the order-building half of `mapper.py`, `handlers_orders_amazon.py`, the three renderer panel files, the diffs of every shared file (`context.py`, `dispatcher.py`, `v1-methods.ts`, `useSidecarTask.ts`, `sources.ts`, the handshake example, and the changed existing tests), and the acceptance tests of `test_adapter.py`. The code is typed, documented, and separated into pure modules and one I/O module with injected callables. The import goes through the unchanged `OrderImportService`, and neither the adapter nor the handler opens a transaction, catches a write failure, or emulates atomicity, as OD-24 requires.

One Blocker is recorded, and it is a requirements gap rather than a code defect: the user-story criterion that each imported order shows unit price and item tax is not met by the Orders view, and the change it needs lies in a #64-owned file outside the scope OD-24 permits. It needs an owner decision. The remaining findings are Minor, Nit, Info, or the advisory file-size Warning.

**Top 3 risks:**
1. Every export column is an unverified assumption from third-party sources (spec Constraints); a real export with a different header generation fails fast with `ExportHeaderError`, which is the intended behavior but has not been checked against a real file.
2. `ExportOrderError` on refunds that exceed `line_total + item_tax` (for example refunds that include shipping) fails the whole import; whether real exports contain such rows is unverified (spec PD-15).
3. `v1-methods.ts` is at 755 logical lines; the next child that adds methods can pass the 800-line hard limit.

**PR readiness recommendation:** **Not ready** until the owner decides the unit-price and item-tax display (Blocker below); all other checks pass.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Blocker | `desktop/renderer/orders/OrdersView.tsx` (not in the diff; #64-owned) | line 95, item list of the order detail | `unit-price-and-item-tax-not-shown`. The `user-story.md` criterion "each Amazon order shows its items with description, quantity, unit price, line total, and item tax" is not met: the view renders `${item.description}: ${item.quantity} for ${amountText(item.line_total)}` and omits `unit_price` and `item_tax`, although `orders.get` returns both (`OrdersOrderItem`, `v1-methods.ts` lines 271-279) and the adapter stores both exactly. No plan task covers the display, and editing `OrdersView.tsx` is outside the named edits OD-24 allows on this branch. | Owner decision: authorize an additive change to `OrdersView.tsx` and `OrdersView.test.tsx` (two amount fields per item line) on this branch or in a follow-up item, or amend the criterion. | The criterion is user-visible and remains unmet; the fix itself is small, but the scope rule forbids it without a new decision. | `OrdersView.tsx` line 95; `self-review.2026-12-05T14-57.md` row U2; plan v1.2 P3-T2 ("the only change to a #64 file") |
| Minor | `quicken_helper/orders/adapters/amazon/source.py`, `quicken_helper/sidecar/context.py` | `list_files` (`os.walk`); `amazon_export_source` comment | Non-blocking. `os.walk` ignores errors by default, so a folder path that does not exist or cannot be listed yields an empty listing and then `ExportLayoutError("the export holds no CSV entry")` (-32004), not `OSError` (-32003). The comment in `amazon_export_source` states that a missing folder surfaces as `OSError`. The spec maps `OSError` reading the source to -32003. The ZIP path is unaffected; the panel selects ZIP files only (PD-3), so only direct sidecar callers with a folder path see this. | Pass `onerror` to `walk` that re-raises (or check `Path(root).is_dir()` first and raise `NotADirectoryError`), and add one test with the monkeypatched `walk`. | The message "no CSV entry" for a mistyped path misdirects the user. | `source.py` lines 259-275; `context.py` `amazon_export_source` comment |
| Minor | `quicken_helper/orders/adapters/amazon/adapter.py` | `_result` | Non-blocking. `items_imported`, `charges_imported`, `flags`, and `flagged_order_count` are computed over orders selected by `order_date >= sync_start`, a re-implementation of the import service's filter, not from the orders the service actually processed. The comment states the assumption. If the service's filter changes (for example a time-zone or tolerance rule from PD-8), the counts diverge silently. | Keep as is for now; when the service exposes the processed set or the filter predicate, use it. A test pins the current equality (`test_import_result_counts_flags_ignored_files_and_unrecognized_columns`). | Duplicated rule across a package boundary. | `adapter.py` lines 432-436 |
| Nit | `quicken_helper/orders/adapters/amazon/mapper.py` | `_draft_item` | `Product Name` is stored with `.strip()`; the spec mapping table says "Kept as exported". Leading or trailing whitespace only. | State the trim in the spec, or drop it. | Wording consistency. | `mapper.py` line 269; `spec.md` mapping table row `Product Name` |
| Nit | `quicken_helper/orders/adapters/amazon/adapter.py` | `_read_header` | The whole entry is decoded to read the header and decoded again by `read_rows`. Memory and time are bounded by the 256 MiB limit. | Decode once and pass the text, if profiling shows a need. | Efficiency only. | `adapter.py` lines 156-182 |
| Info | `quicken_helper/orders/adapters/amazon/source.py` | `_read_archive` | The size bound uses the declared `file_size` of each member. `zipfile` stops reading a member at its declared size and fails the CRC check on a mismatch, so an understated size raises `BadZipFile`, which is mapped to `ExportLayoutError`. The bound therefore holds for crafted archives. | None. | Reviewer check of the archive-bomb guard. | `source.py` lines 209-241 |
| Info | `desktop/renderer/orders/amazon/AmazonImportPanel.tsx` | `importExport` | `onImported()` is called after every outcome, including failure and cancellation, so the Orders view refreshes and shows orders saved before the stop (PD-11). This matches the partial-import note. | None. | Confirms OD-24 behavior in the renderer. | `AmazonImportPanel.tsx` lines 57-58 |
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 755 logical lines (750 at the merge base): at or above the 700-line advisory tier. | Split the method map by method family before the next child adds methods. | The next children add methods to the same file and would pass 800 lines. | reviewer logical line count |

One Blocker (requirements gap needing an owner decision). No code defect of Blocker or Major severity.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- The read is complete before any write: `AmazonExportAdapter.read` classifies every entry, validates every order-history header, parses every row, maps, derives charges, and links refunds before returning, and the import service writes only after `read` returns. `test_late_bad_row_raises_export_value_error_before_any_upsert` proves this against a recording subclass of the real `OrderRepository`.
- OD-24 is followed exactly: `import_amazon_export` calls `import_from` once with no surrounding transaction or `try`; the handler catches only `AmazonExportError` to map it to -32004. `test_failed_upsert_keeps_earlier_orders_and_rerun_repairs` and `test_cancel_after_first_order_keeps_it_and_rerun_repairs` prove partial saves and re-run repair against in-memory SQLite.
- Amounts are never altered: an order whose equation does not reconcile gets `total=None` and the `amount_reconciliation` flag; an invariant violation becomes `ExportOrderError` with file, first row, and check name and no cell value.
- `default_import_amazon_export` builds its repository and reads the sync start date on every call, so a `settings.update` that changes storage or the start date takes effect on the next import without an invalidation step. The reviewer checked this path because the #64 review found a stale cached backend.
- Archive handling is bounded (entry count, declared uncompressed size, one nested level) and maps every archive failure type to `ExportLayoutError`.

#### Typing and API notes

- Pyright strict reports 0 errors. No `Any`. The one `assert` in `import_amazon_export` is an internal sanity check that the service called `read`.
- `SidecarServices.import_amazon_export` is a typed callable field with a production default; handler tests inject a fake, so no handler test touches a file.

#### Error handling and logging

- Errors carry names and numbers only; `export_error_data` routes header, value, and order errors to their location fields.
- The two log records in `adapter.py` carry counts only; `test_planted_sentinel_appears_in_no_error_or_log_record` asserts a planted cell value is absent from the error text and every captured record.

### TypeScript implementation audit

#### What changed well

- The panel is three files: a component over `useSidecarTask` and `TaskStatusBar`, a pure reducer, and a pure API module that narrows the `task.finished` result field by field and returns `null` on any wrong type.
- The file filter is `{ name: "Amazon export", extensions: ["zip"] }` through the existing `openFile` bridge; no bridge change.
- The registry change is one `OrderSourceEntry` validated by the existing `validateOrderSources`.

#### Type safety and maintainability

- No `any`, no `as` assertion, no suppression, no new dependency; ESLint strict-type-checked and tsc report 0 findings.

#### Error handling and logging

- A failed or cancelled import shows the described error, the location lines (file, column, row, check, missing and unexpected columns), and the partial-import note; a failed cancel request shows its own alert and keeps the lines.

---

## Test Quality Audit

### Reviewed test and QA artifacts

- `tests/orders/adapters/amazon/test_adapter.py` (lines 1-310 read in full); named acceptance tests of the other test modules located by `grep`.
- Diffs of `tests/sidecar/sidecar_harness.py`, `test_sidecar_main.py`, `tests/desktop/renderer/orders/sources.test.ts`, `OrdersView.test.tsx`.
- `.dev/active/0065-amazon-export-adapter/evidence/qa-gates/final-python-static.2026-12-05T14-53.md`, `final-pytest.2026-12-05T14-53.md`, `final-ts-static.2026-12-05T14-54.md`, `final-jest.2026-12-05T14-54.md`, `privacy-scan.2026-12-05T14-57.md`, `coverage-compare.2026-12-05T14-57.md`, `self-review.2026-12-05T14-57.md`.

### Quality assessment prompts

- **Determinism:** fixed clock; cancellation driven by a recording progress reporter; no wait, timer, or random source.
- **Isolation:** in-memory archives and SQLite; injected filesystem callables; fake sidecar service and renderer bridge.
- **Speed:** pytest 42.06 s for 3173 tests; Jest about 5 s for 768 tests.
- **Diagnostics:** assertions on error attributes and upsert outcomes.
- **Gap noted:** no test covers a nonexistent folder path through the production `list_files` (Minor finding above).

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Reviewer privacy scan in range mode to `cc75526`: PRV001-PRV012 all 0. |
| No unsafe subprocess or command construction | ✅ PASS | No `subprocess` use in the diff. |
| Input validation at boundaries | ✅ PASS | `read_amazon_import_params` (unknown key, missing, non-string, blank path to -32602); header validation; value parsing with typed errors. |
| Archive-bomb protection | ✅ PASS | Entry-count and uncompressed-size bounds; one nested level; declared sizes enforced by `zipfile` CRC checks. |
| Error handling remains explicit | ✅ PASS | No broad `except`; write failures and cancellation surface unchanged. |
| Configuration / path handling is safe | ✅ PASS | Paths are used only to read; entry names are normalized to `/` and never used to write. |
| Money never in binary floating point | ✅ PASS | `Decimal` throughout; the protocol result carries integer counts and names only. |
| Synthetic data only | ✅ PASS | Fixtures are in-memory synthetic bytes; no `.csv`, `.zip`, `.db`, or `.sqlite` file in the diff. |

---

## Research Log

No external research was required. The behavior of `os.walk` error handling (errors ignored unless `onerror` is given) and of `zipfile` member reads (limited to the declared size, CRC checked) is standard-library behavior.

---

## Verdict

The implementation is cohesive, typed, and tested at 100% line coverage per changed production file, and it follows OD-24: per-order transactions of the unchanged import service, no adapter transaction, no atomicity emulation, and no edit to #63 or #64 files beyond the named additive ones. One Blocker remains: the user-story criterion for showing unit price and item tax in the Orders view is unmet, and the change it needs is outside the permitted scope, so it requires an owner decision. The Minor notes are non-blocking.
