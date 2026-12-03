# all-in-one-helper (Issue #62)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0062-all-in-one-helper/ (Issue #62)
- Epic manifest: `.dev/epics/all-in-one-helper/epic.md`
- Integration branch: `epic/all-in-one-helper-integration`

- Issue: #62
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/62
- Last Updated: 2026-12-03
## Problem / Why

Purchases at multi-category merchants (Amazon, Target, Walmart) arrive in Quicken as one
transaction in one category. The item-level detail needed for correct categories exists only in
the retailers' order histories, so categorizing and splitting these transactions is manual work.

## Proposed Behavior

- Export from Quicken to QIF as today.
- Sync itemized orders from Amazon (official export), Target, and Walmart (session-based sync in
  the desktop application), plus receipts as pasted text or PDF, from 2025-01-01 onward.
- Match orders to Quicken transactions (exact amount, date within 5 days after the order, one
  order may match several per-shipment charges).
- Categorize items with the Claude API against a user-editable, validated, versioned category
  definition, with manual corrections, learned rules, and date rules taking precedence.
- Build one split per category and Quicken tag combination with item names in the memo, and show
  a review screen with flagged items first and an approve-all-unflagged action.
- Add a Probe view with the command line's function, and an automatic grocery baseline report.

## Child Features

1. storage-settings-foundation (wave 0)
2. category-configuration (wave 1)
3. order-model-matcher (wave 1)
4. amazon-export-adapter (wave 2)
5. llm-categorizer-rules (wave 2)
6. split-builder-review-screen (wave 3)
7. target-walmart-sync-receipts (wave 2)
8. probe-view-grocery-baseline (wave 3)

Held: return route to Quicken, pending the owner's QIF split-import test.

## Acceptance Criteria (early draft)

- [ ] Every child feature is merged into the integration branch with green CI.
- [ ] The integration branch merges into `main` with green CI on Windows.
- [ ] No personal data is committed; the privacy scan passes on every pull request.
- [ ] Python and TypeScript production files meet the coverage thresholds stated in `CLAUDE.md`.

## Next Step

- [ ] Promote to GitHub issue (epic)
