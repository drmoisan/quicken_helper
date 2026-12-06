# Task Check P5-T1

Timestamp: 2026-12-05T23-18
Task: [P5-T1] the Probe view under `desktop/renderer/probe/`

## Changed files

- New production files: `desktop/renderer/probe/ProbeViewHost.tsx` (24 lines), `probeApi.ts` (type-only, 69), `probeApiAdapter.ts` (88), `probeState.ts` (283), `probeParams.ts` (118), `ProbeView.tsx` (287).
- New test files under `tests/desktop/renderer/probe/`: `ProbeView.test.tsx` (414), `ProbeViewHost.test.tsx` (43), `probeApiAdapter.test.ts` (248), `probeParams.test.ts` (138), `probeState.test.ts` (359), and the fake port `fakeProbeApi.ts` (118).

## Selection and rule

Rule: the mirrored tests of each changed production file.

- Jest: `tests/desktop/renderer/probe`.

## Commands

Command: `npm run format:check`
EXIT_CODE: 0

Command: `npm run lint`
EXIT_CODE: 0 (0 findings)

Command: `npm run typecheck`
EXIT_CODE: 0 (0 errors)

Command: `npm run lint:arch`
EXIT_CODE: 0 (no dependency violations)

Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/probe`
EXIT_CODE: 0
Output Summary: 5 suites, 74 tests passed, 0 failed.

Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/probe --coverage --collectCoverageFrom="desktop/renderer/probe/**" --coverageDirectory=SCRATCH/cov-probe`
Output Summary: read for the figures only (a scoped coverage run fails the explicit per-file entries of other files). `ProbeView.tsx`, `ProbeViewHost.tsx`, `probeApiAdapter.ts`, `probeParams.ts`, and `probeState.ts` each report 100% statements, branches, functions, and lines.

## Acceptance

Each named test of the plan exists and passes:

- `ProbeView.test.tsx`: `sends probe.run with the typed paths`; `fills the paths from openFile and saveFile with the qdx, qif, and txt filters`; `sends a typed directory output path unchanged`; `omits a blank data-model or output field from the params`; `shows progress and sends task.cancel on Cancel`; `shows the report text in a pre block`; `shows the summary lines when an output path was given` (`Wrote report:`, `Artifacts dir:`, `Saved 2 artifact(s).`); `omits the saved line when no artifact was written`; `shows no summary line without an output path`; `shows the not_found error inline naming the path without progress`.
- `probeApiAdapter.test.ts`: `uses only the allowed bridge members and subscribes to status once` (a recording proxy over the bridge; the accessed members are exactly `getStatus`, `invoke`, `onNotification`, `onStatus`, `openFile`, `saveFile`; one status listener while subscribed).

## Notes

- Labels and button names: fields `QDX file`, `Data-model QIF`, `Report output`; buttons `Browse QDX file`, `Browse Data-model QIF`, `Browse Report output`, `Run Probe`, `Cancel Probe`. None equals a Convert view label (`Input file`, `Output file`, `Run Conversion`, `Cancel`).
- The view is a section labelled `QDX Probe`. It renders no element with role `status` and no element with role `tab`; `renders no status role and unsubscribes on unmount` asserts both.
- The Browse test drives the port members `selectInputFile` and `selectOutputFile`; the adapter tests assert that these call `openFile` and `saveFile` with the options unchanged, and `probeParams.test.ts` asserts the `qdx`, `qif`, and `txt` filter extensions.
- A missing QDX file is shown as `QDX not found: <path>`, the text of the probe CLI.
- The adapter maps a rejected bridge call to a -32603 outcome, as the settings adapter does, so the view has no catch block.
