# desktop-python-sidecar (Issue #47)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0047-desktop-python-sidecar/ (Issue #47)
- Epic: gui-modernization (`.dev/epics/gui-modernization/epic.md`), wave 0, complexity C3

- Issue: #47
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/47
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The planned Electron and React interface needs a process boundary to the existing Python controllers. No such boundary exists; the controllers are called directly by the Tk tabs.

## Proposed Behavior

- A package `quicken_helper/sidecar/`, started with `python -m quicken_helper.sidecar`, that speaks newline-delimited JSON-RPC 2.0 on standard input and standard output and logs to standard error (epic decisions D1, D5).
- The protocol v1 surface, error codes, and index-based row identity of epic decisions D3 and D4, published as JSON Schema files and example messages under `contracts/sidecar-protocol/v1/` (decision D2).
- Long-running methods run through `TaskRunner` with `ProgressReporter` and `CancellationToken`, return a task identifier at once, and finish through `task.progress` and `task.finished` notifications; `task.cancel` cancels.
- Handlers call `DataSession`, `MatchSession`, `CategoryMatchSession`, `CrossReferenceRegistry`, the conversion pipeline, and `io_service`; the Excel group identifier (`TxnID`) is carried on mapped Excel transactions (decision D9).

## Acceptance Criteria (early draft)

- [ ] Every v1 method and notification is implemented and validated against its schema by contract tests that use in-memory streams.
- [ ] `convert.run` output is identical to the conversion pipeline output for the same inputs.
- [ ] Progress and cancellation are covered by deterministic tests with no real waits.
- [ ] Every error code of decision D4 is produced by at least one tested path.
- [ ] The Tk interface and its tests are unchanged and pass.
- [ ] New and changed Python files meet the coverage thresholds stated in `CLAUDE.md`.

## Constraints & Risks

- `jsonschema` is added as a development dependency; it is stated in the pull request body.
- The protocol is the upstream contract for the shell and both views; renaming a v1 method requires an update of the epic narrative in the same change.
- Do not edit `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, or `scaling.py`.

## Next Step

- [ ] Promote to GitHub issue (feature)
