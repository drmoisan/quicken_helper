# `desktop-merge-views` — User Story

- Issue: #49
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-03T06-30
- Spec: `.dev/active/0049-desktop-merge-views/spec.md`

## Story Statement

- As a user reconciling a Quicken QIF export with an Excel split workbook, I want to load both files, auto-match them, and review matched and unmatched rows in the desktop application, so that I can apply the Excel splits without the Tk interface.
- As a user whose bank export contains value-equal transactions, I want pairing, unpairing, and "Why not matched?" to act on the row I selected, so that an action never changes a different transaction.
- As a user, I want to see progress for long operations and cancel them, so that a slow load or match does not block me.
- As a user, I want to match QIF categories to the workbook's categories and save a normalized workbook, so that category names are consistent.
- As a user, I want errors shown inline with a clear message, so that I can correct the cause and continue.

## Problem / Why

The Tk Merge tab (`quicken_helper/gui_viewers/merge_tab.py`) recovers a selected transaction's position with a value comparison, so selecting the second of two value-equal transactions acts on the first. The new interface needs Merge views that address rows by the protocol `index` (epic decision D3).

## Personas & Scenarios

- Persona: household bookkeeper
  - Maintains Quicken records and a spreadsheet of itemized splits per purchase.
  - Cares that each bank transaction receives the correct splits.
  - Often has repeated identical charges (same date, payee, amount) in one export.
  - Uses Windows; does not edit files by hand.
- Scenario: pairing a repeated charge
  - The user chooses the input QIF and the Excel workbook with Browse, then presses Load; a progress bar shows each load and the status line reports counts and parse statistics.
  - The user presses Auto-match; the tables show pairs and unmatched rows, and two identical unmatched charges appear as separate rows.
  - The user selects the second identical charge and an Excel row, presses Pair, and the second charge moves into the pairs table; the first stays unmatched.
  - The user selects that pair and presses Unpair; only that pair is removed.
  - The user presses Save, accepts the default `<stem>_updated.qif` in the save dialog, and the status line reports the written path.
- Scenario: normalizing categories
  - After at least one pair exists, the user opens the Categories tab and presses Run; a summary line reports category counts and pairs.
  - The user pairs or unpairs categories by selection and saves the normalized workbook through the save dialog.

## Acceptance Criteria

- [x] Selecting the second of two value-equal unmatched transactions and pressing Pair, Unpair, or "Why not matched?" sends that transaction's own index, verified by a regression component test with a fake API client.
- [x] Load, auto-match, list display, manual pair, manual unpair, and reason display work through the transaction view, verified by component tests with a fake API client.
- [x] Category run, list, pair, unpair, and normalized workbook save work through the category view, which is enabled once a transaction pair exists, verified by component tests.
- [x] Saving the QIF writes all items or matched items only to the dialog-chosen path, verified by component tests.
- [x] Long operations show progress and can be cancelled, and actions are disabled while a task runs, verified by component and hook tests.
- [x] Each handled D4 error code produces an inline message, verified by unit and component tests.
- [x] The spec's `## Parity Table` maps every Tk Merge tab and category pop-out control and behavior to the views, with intentional differences recorded.
- [x] Every new or modified TypeScript production file meets the coverage thresholds stated in `CLAUDE.md`.
- [x] The Tk interface and its tests are unchanged and pass.

## Non-Goals

- Persistence of pairings across a reload of the same files (D9).
- Export of list contents to files.
- Threshold controls for transaction or category matching.
- Any Python or sidecar change, and any edit to `merge_tab.py`, `convert_tab.py`, `app.py`, or `scaling.py`.
