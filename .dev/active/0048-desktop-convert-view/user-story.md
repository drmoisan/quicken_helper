# `desktop-convert-view` — User Story

- Issue: #48
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-03T06-30

## Story Statement

- As a Quicken user converting QIF or QFX files, I want a Convert view in the desktop application with the same options and checks as the Tk Convert tab, so that I can produce CSV or QIF output without the old interface.
- As a Quicken user converting a large file, I want to see progress and cancel the conversion, so that the window stays usable and I can stop a run I started by mistake.
- As a maintainer, I want the view built from pure, tested modules behind a narrow API interface, so that it is testable without Electron or a live sidecar.

## Problem / Why

The Tk Convert tab (`quicken_helper/gui_viewers/convert_tab.py`) is the only interface to the QIF and QFX conversion flow, and it blocks while it runs. The new desktop interface needs an equivalent view, built on the sidecar protocol of epic gui-modernization.

## Personas & Scenarios

- Persona: Quicken user
  - Exports transactions from Quicken, filters them by payee or date range, and imports the result elsewhere.
  - Needs the same options and messages as the Tk tab.
- Scenario: filtered CSV export
  - The user chooses an input QIF file, changes the format to CSV, and sees the output path filled with the `.csv` extension.
  - The user enters payee filters and a date range, then runs the conversion.
  - The view shows progress, then a success line naming the written file and a log of the parse summary and filter count.
- Scenario: existing output file
  - The user types an output path that exists. The view asks for overwrite confirmation; a decline returns to the form with no message.
- Scenario: empty path
  - The user runs with an empty input path and sees `Please select a valid input QIF file.`.

## Acceptance Criteria

- [x] The view offers every Tk Convert tab control and behavior or documents an intentional difference with its reason in the parity table of `spec.md`.
- [x] The empty-input guard shows exactly `Please select a valid input QIF file.` and `Please choose an output file.` for empty or whitespace-only paths, and the same messages when the sidecar rejects the input or output path.
- [x] Changing the output format derives the output extension by the Tk rules, and input Browse does not change the output path.
- [x] A running conversion shows progress and a Cancel button; a cancel that arrives during the final write resolves to the reported success.
- [x] Success shows an inline status with the written path, and each handled error code shows its documented message while the form values are preserved.
- [x] An existing output file prompts for overwrite confirmation, and a decline returns to the form with no message.
- [x] jsdom component tests with a fake API client cover selection (including a cancelled dialog), option changes, start, progress, cancel, success, and each handled error code.
- [x] The view imports nothing from `electron` or Node, and the `dependency-cruiser` boundary check passes.
- [x] Each new or modified TypeScript production file meets 85% line and 75% branch coverage, and tests use no real waits, temporary files, or network.
- [x] The Tk interface files and their tests are unchanged and pass.

## Non-Goals

- Merge views, packaging, and Tk retirement (other children of the epic).
- Any change to the sidecar, the protocol, the shell, or the conversion pipeline.
- Persistence of form values across sessions.
- Client-side date validation beyond the Tk behavior.
- A display-bound end-to-end test (epic decision D10).
