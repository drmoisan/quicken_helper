# desktop-merge-views (Issue #49)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0049-desktop-merge-views/ (Issue #49)
- Epic: gui-modernization (`.dev/epics/gui-modernization/epic.md`), wave 2, complexity C3
- Depends on: desktop-python-sidecar (`session.load_*`, `match.transactions.*`, `match.categories.*`, `session.save`, `task.*`), desktop-electron-shell (preload bridge and API client)
- Supersedes: `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md`

- Issue: #49
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/49
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The Tk Merge tab (`quicken_helper/gui_viewers/merge_tab.py`) recovers a selected transaction's position with a value comparison, so selecting the second of two value-equal transactions acts on the first. The new interface needs Merge views that do not have this defect.

## Proposed Behavior

- React views under `desktop/renderer/` for transaction matching and category matching at parity with the Tk Merge tab and its category pop-out: loading QIF and Excel inputs, running the match, listing matched and unmatched rows, manual pairing and unpairing, reasons, and saving.
- Rows are selected and addressed by the protocol `index` (epic decision D3); no lookup by value.
- Pairings live in the sidecar session for the loaded files; persistence across reload is a non-goal (epic decision D9).

## Acceptance Criteria (early draft)

- [ ] A component test with two value-equal transactions shows that selecting the second sends the second index in pair and unpair requests.
- [ ] Component tests in `jsdom` with a fake API client cover load, run, list, pair, unpair, category pairing, save, progress, cancel, and handled error codes.
- [ ] A parity table in the spec maps every Tk Merge tab and category pop-out control and behavior to the views, with documented intentional differences.
- [ ] New TypeScript production files meet the coverage thresholds stated in `CLAUDE.md`.
- [ ] The Tk interface and its tests are unchanged and pass.

## Next Step

- [ ] Promote to GitHub issue (feature)
