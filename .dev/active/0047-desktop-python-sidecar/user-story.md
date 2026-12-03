# `desktop-python-sidecar` — User Story

- Issue: #47
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-03
- Spec: `.dev/active/0047-desktop-python-sidecar/spec.md`

## Story Statement

- As a shell developer building the Electron main process and the React views, I want a Python sidecar that speaks a documented, versioned JSON-RPC protocol over standard input and standard output, so that I can drive loading, conversion, matching, and saving without importing Python code or opening a network port.
- As an end user of the desktop application, I want long operations to report progress and to stop when I cancel them, so that I can see that work is proceeding and abandon it without closing the application.
- As an end user reconciling a bank QIF file against an Excel workbook, I want pairings to be made and removed by row position and to show the Excel `TxnID`, so that rows with equal values are paired correctly and I can trace each Excel transaction to its source group.

## Problem / Why

The planned Electron and React interface needs a process boundary to the existing Python controllers. No such boundary exists; the controllers are called directly by the Tk tabs.

## Personas & Scenarios

- Persona: shell developer
  - Writes the Electron main process, preload bridge, and React views in later children of the epic.
  - Cares about a stable contract with machine-readable schemas and examples that the TypeScript tests can validate.
  - Constraint: cannot rely on Python internals; works only through the protocol.
  - Goal: start the sidecar, complete a handshake, call methods, and receive notifications in a fixed order.
- Persona: end user
  - Converts QIF exports and reconciles bank transactions against a categorized Excel workbook on Windows.
  - Cares about correct pairings, visible progress, the ability to cancel, and not overwriting files by accident.
  - Frustration with the Tk interface: value-based row lookup can select the wrong row when rows are equal, and the Excel `TxnID` is not shown.
- Scenario: shell start and conversion
  - The shell starts `python -m quicken_helper.sidecar` and sends `system.handshake` with `protocol_version` `"1.0"`.
  - The sidecar returns its protocol version, sidecar version, and method list.
  - The user chooses an input file and an output file; the shell sends `convert.run`. The output exists, so the sidecar returns -32003; the shell asks the user and resends with `overwrite` `true`.
  - The sidecar returns a `task_id`, sends `task.progress` notifications, and ends with `task.finished` `succeeded` with the output path and written count.
- Scenario: reconciliation with cancellation
  - The shell sends `session.load_qif` and `session.load_excel`; each returns a `task_id` and finishes through `task.finished`.
  - The user starts `match.transactions.run`, then cancels; the shell sends `task.cancel`, and the task finishes `cancelled` with -32006.
  - The user runs matching again, lists rows, pairs a bank row and an Excel row by index, and saves with `session.save` target `merged_qif`.
  - When the shell sends a list request while a task runs, it receives -32007 and retries after `task.finished`.

## Acceptance Criteria

- [x] The shell developer can start the sidecar with `python -m quicken_helper.sidecar` and exchange newline-delimited JSON-RPC 2.0 messages over standard input and standard output, with no network port opened and with log output on standard error only.
- [x] `system.handshake` with `protocol_version` `"1.0"` returns `protocol_version`, `sidecar_version`, and the sorted list of D3 request methods; a different major version is refused with -32001.
- [x] Each D3 request method and notification has a JSON Schema and examples under `contracts/sidecar-protocol/v1/`, and Python contract tests validate the sidecar's messages and every example against those schemas with `jsonschema`.
- [x] Long-running methods return a `task_id` at once and end with a single `task.finished` notification after any `task.progress` notifications, verified by deterministic tests with no real waits.
- [x] `task.cancel` on a running or pending task ends it with `outcome` `cancelled` and code -32006, and an unknown task identifier returns -32005, verified by deterministic tests.
- [x] `convert.run` writes output identical to `run_conversion_pipeline` for the same inputs, verified by a differential test.
- [x] `convert.run` and `session.save` refuse an existing output path with -32003 unless `overwrite` is `true`.
- [x] Transaction and category rows carry a zero-based `index`, pairing and unpairing name rows by index only, and a test shows the correct row is paired when rows with equal values exist.
- [x] Excel transaction rows carry `txn_id` equal to the Excel group identifier of their source group.
- [x] Each D4 error code is produced by at least one tested path.
- [x] The Tk modules `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, and `scaling.py` and their tests are unchanged and pass.
- [x] New and changed Python files meet the per-file coverage thresholds stated in `CLAUDE.md` (85% line, 75% branch), Pyright strict reports 0 errors, and the Python 3.12 floor is unchanged.

## Non-Goals

- No Electron, TypeScript, or React code in this feature.
- No network transport or remote access.
- No persistence of pairings across a reload of the input files.
- No change to the Tk interface or to controller behavior.
- No packaging of the sidecar.
