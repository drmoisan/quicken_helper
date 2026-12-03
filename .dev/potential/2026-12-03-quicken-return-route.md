# quicken-return-route

- Date captured: 2026-12-03
- Author: repository owner
- Status: Potential (held)
- Epic: `.dev/epics/all-in-one-helper/epic.md` (child 9, held)

## Problem / Why

Approved splits built by the all-in-one-helper epic stay in the application's database. They
must reach Quicken for Windows, which imports QIF by adding transactions and does not update
existing ones.

## Proposed Behavior

- Default route: export the affected transactions from Quicken, write enriched QIF with the
  approved splits, and replace the originals.
- Fallback if replace proves unsafe: UI automation of Quicken.
- The route sits behind an interface so the choice follows the import test result.

## Hold Condition

Not prepared or executed until the owner has run a QIF split-import test in their Quicken for
Windows version and reported the result.

## Next Step

- [ ] Owner runs the QIF split-import test.
- [ ] Promote to GitHub issue (feature) after the test result is known.
