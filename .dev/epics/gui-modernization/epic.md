---
epic: gui-modernization
integration_branch: epic/gui-modernization-integration
created_at: 2026-12-03T00:00:00Z
intent:
  epic_type: business
  business_outcome_hypothesis: Replacing the Tk interface with a React and TypeScript front end in an Electron shell over a Python sidecar gives the Convert and Merge workflows a maintainable, testable desktop interface and removes the value-based transaction selection defect of the Tk Merge tab.
  leading_indicators: [Sidecar protocol v1 contract tests pass on both the Python and TypeScript sides, Convert view output is identical to the conversion pipeline output for the same inputs, Merge views select value-equal transactions by position]
  nfrs: [Line coverage >= 85% and branch coverage >= 75% per new or modified production file in Python and TypeScript, No network port is opened by the sidecar, CI stays green on Windows]
features:
  - issue_num: 45
    feature_folder: 0045-desktop-frontend-toolchain
    depends_on: []
  - issue_num: 46
    feature_folder: 0046-desktop-electron-shell
    depends_on: [45, 47]
  - issue_num: 47
    feature_folder: 0047-desktop-python-sidecar
    depends_on: []
  - issue_num: 48
    feature_folder: 0048-desktop-convert-view
    depends_on: [46, 47]
  - issue_num: 49
    feature_folder: 0049-desktop-merge-views
    depends_on: [46, 47]
  - issue_num: 50
    feature_folder: 0050-desktop-packaging-tk-retirement
    depends_on: [47, 48, 49]
---

# Epic: GUI Modernization (gui-modernization)

Epic issue: #44. Child issues: #45 toolchain, #46 Electron shell, #47 sidecar, #48 Convert view,
#49 Merge views, #50 packaging and Tk retirement. Feature folders live under `.dev/active/`.

## Goal

Replace the Tk interface under `quicken_helper/gui_viewers/` with a React and TypeScript front
end, built with Vite, inside an Electron shell that drives the existing Python code through a
Python sidecar process. The owner decisions (React front end, Electron shell, Python sidecar) are
fixed and are not reopened by any child.

## Scope

- A Python sidecar that exposes load, convert, transaction matching, category matching, and save
  over a versioned local protocol, with progress events and cancellation through `TaskRunner`.
- A TypeScript workspace and toolchain with a CI job and coverage gate.
- An Electron shell with a context-isolated preload bridge and sidecar lifecycle management.
- A Convert view and Merge views at parity with the Tk Convert and Merge tabs.
- Packaging of the sidecar with the shell, removal of the Tk modules, and documentation.

## Non-Goals

- No change to the QIF, QFX, or Excel domain logic beyond what the sidecar payloads require.
- No persistence of pairings across a reload of the same files (recorded decision; see D9).
- No network transport, remote access, multi-window support, auto-update, or code signing.
- No end-to-end test that requires a display; component and contract tests replace it (D10).

## Owner Constraints (binding on every child)

- Every change reaches `main` only through the integration branch and its pull request.
- Coverage thresholds from `CLAUDE.md` (85% line, 75% branch) apply to Python and TypeScript per
  new or modified production file; no production file is excluded from measurement, so host-bound
  Electron entry points are thin wiring over testable modules.
- Rules under `.claude/rules/` apply, including `typescript.md` and `typescript-suppressions.md`
  once TypeScript files exist. Pyright strict and the Python 3.12 floor stay.
- Tests are deterministic and use no temporary files, no real waits, and no network. Python test
  basenames are unique.
- No personal names or absolute host paths in committed files. Professional, neutral tone.
- New dependencies are stated in the child's pull request body with the reason.
- CI stays green on Windows and the existing Python jobs keep passing. Per-child CI is kept.
- Until the packaging and Tk retirement child, the Tk interface and its tests keep working, and
  `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, and `scaling.py` are not
  edited except to delete them in that child.

## Shared Design Decisions

Each decision was resolved by the planner under the owner's instruction for autonomous delivery.

- **D1 Transport.** Newline-delimited JSON-RPC 2.0 over the sidecar's standard input and standard
  output, one UTF-8 JSON message per line. Standard error carries log output only. No network
  port is opened. Reason: no port allocation, firewall prompt, or local authentication surface,
  and the sidecar's lifetime is bound to the shell process.
- **D2 Protocol contract location.** The v1 contract is a set of JSON Schema (draft 2020-12)
  files plus example messages under `contracts/sidecar-protocol/v1/` at the repository root
  (`methods/`, `notifications/`, `errors.schema.json`, `examples/`). The Python side validates its
  outputs and the examples with `jsonschema` (development dependency); the TypeScript side
  validates the same examples and its requests with `ajv` (development dependency). The
  TypeScript protocol types are hand-written in `desktop/shared/` and are pinned to the schema by
  contract tests rather than by code generation. Reason: one source of truth readable by both
  test suites with no generator dependency.
- **D3 Protocol v1 surface.** Protocol version string `1.0`; a major mismatch is refused.
  Requests: `system.handshake` (returns `protocol_version`, `sidecar_version`, `methods`),
  `system.ping`, `system.shutdown`; `session.load_qif`, `session.load_excel`;
  `convert.run`; `match.transactions.run`, `match.transactions.list`,
  `match.transactions.pair`, `match.transactions.unpair`; `match.categories.run`,
  `match.categories.list`, `match.categories.pair`, `match.categories.unpair`; `session.save`;
  `task.cancel`. Long-running methods (`session.load_*`, `convert.run`, `match.*.run`,
  `session.save`) return `{ "task_id": ... }` at once and finish through notifications.
  Notifications: `task.progress` (`task_id`, `fraction` in 0..1 or null, `message`) and
  `task.finished` (`task_id`, `outcome` of `succeeded`, `failed`, or `cancelled`, plus `result`
  or `error`). Transactions and categories in every payload carry a zero-based `index`, and every
  selection, pairing, and unpairing request names rows by index, never by value. The sidecar
  child may refine payload fields in its spec; it does not rename or remove a method or
  notification listed here without updating this manifest narrative in the same change.
- **D4 Error codes.** JSON-RPC standard codes -32700, -32600, -32601, -32602, -32603, and the
  application codes -32001 `protocol_version_mismatch`, -32002 `invalid_state`, -32003
  `io_error`, -32004 `input_parse_error`, -32005 `task_not_found`, -32006 `task_cancelled`, and
  -32007 `busy` (one long-running task at a time).
- **D5 Python layout.** The sidecar is the package `quicken_helper/sidecar/`, started with
  `python -m quicken_helper.sidecar`. Message framing, dispatch, and method handlers are separate
  modules; handlers call the existing controllers (`DataSession`, `MatchSession`,
  `CategoryMatchSession`, `CrossReferenceRegistry`, the conversion pipeline, `io_service`) and run
  long work through `TaskRunner` with `ProgressReporter` and `CancellationToken`. Stream I/O is
  isolated behind an injected reader and writer so tests use in-memory streams.
- **D6 TypeScript layout.** One npm package at the repository root (`package.json`,
  `package-lock.json`, Node 22 LTS) as `.claude/rules/typescript.md` expects (root scripts
  `format`, `lint`, `typecheck`, `test:unit`, `test:unit:coverage` through `run-jest.cjs`).
  Production sources live under `desktop/`: `desktop/shared/` (protocol types and pure helpers),
  `desktop/main/` (Electron main process), `desktop/preload/` (context bridge), and
  `desktop/renderer/` (React application, Vite). Tests mirror them under `tests/desktop/` as
  `*.test.ts` and `*.test.tsx`. Test runner: Jest with `ts-jest`, `jsdom` for renderer tests,
  React Testing Library for components. Architecture boundaries: `dependency-cruiser` with
  `.dependency-cruiser.cjs`; `renderer` imports only `renderer` and `shared`; `preload` imports
  only `preload`, `shared`, and `electron`; `main` never imports `renderer`; `shared` imports
  nothing from the other layers and no Node or Electron module.
- **D7 Electron security.** `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`,
  and a restrictive Content Security Policy. The preload exposes one typed object
  `window.quickenHelper` with `invoke(method, params)`, `onNotification(listener)`, and file
  dialog functions; the renderer never receives Node or Electron objects. The main process
  validates every IPC channel and method name against an allowlist.
- **D8 Sidecar lifecycle.** The main process starts the sidecar, completes `system.handshake`
  within a timeout, pings for health, restarts after an unexpected exit at most three times in a
  row before reporting a fatal state to the renderer, and on quit sends `system.shutdown` and
  terminates the process after a timeout. Timers and the clock are injected so tests use Jest
  fake timers. In development the Python executable comes from the environment variable
  `QUICKEN_HELPER_PYTHON` with a documented default; in the packaged build it is the frozen
  sidecar from child (6).
- **D9 Pairing persistence.** Pairings are held in the sidecar session for the lifetime of the
  loaded files; persistence across a reload is a non-goal of this epic. The Tk defect record
  `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md` is superseded by the
  index-based Merge views (child 5); its Excel group identifier finding (`TxnID` dropped by
  `map_group_to_excel_txn`) is resolved in the sidecar child because it shapes the payload.
- **D10 Testing scope.** No display-bound end-to-end test. Coverage comes from Python unit and
  contract tests, TypeScript unit tests of main-process modules with injected `child_process` and
  `ipcMain` fakes, React component tests in `jsdom`, and contract tests over the shared examples.
- **D11 CI.** The TypeScript toolchain runs as a new job in `.github/workflows/ci.yml` on
  `windows-latest` (format check, lint, type check, dependency-cruiser, Jest with coverage and
  per-file thresholds of 85% line and 75% branch read from `CLAUDE.md`), required by `CI full
  run` and `CI Required Gate`. Dependabot gains the `npm` ecosystem at `/` inside the existing
  `all-dependencies` multi-ecosystem group. `CLAUDE.md` `## Toolchain` and `## Trunk and CI` are
  updated in the same change.
- **D12 Packaging.** The sidecar is frozen with PyInstaller (one-folder build) and shipped as an
  Electron extra resource; the shell is packaged with `electron-builder` for Windows. CI runs a
  packaging smoke build on `windows-latest` with the unpacked-directory target.
- **D13 Tk retirement.** Child (6) deletes the Tk modules under `quicken_helper/gui_viewers/`
  and their tests, relocates the toolkit-independent `helpers.py` and `csv_profiles.py` into
  non-GUI packages chosen by its research, removes the two `config/file-size-baseline.json`
  entries for the deleted files, replaces the Tk application entry point with the desktop entry
  point, and updates `docs/`.

## Execution Instructions

- **#48 Convert view logging (coordinator decision, 2026-12-03).** The #48 spec states both that
  generic error codes are logged and that the view adds no logging. The view adds no logging:
  every error code, including the generic codes, is surfaced to the user in the view and is not
  logged. The executor of #48 applies this reading and adds no logging code or logging test.
- **#50 preparation (coordinator ratification, 2026-12-03).** The #50 plan cleared preflight in a
  third round under a self-classified directive `OD-1`, which quoted the planner prompt rather
  than the owner. This is recorded as a process deviation; the coordinator ratified the plan as
  prepared on the basis of the owner instruction that directed the same extra planner revision
  for #46 and #49.
- **Planner-authored potential entries.** The epic planner authored each child's potential entry,
  so child checkpoints carry no `new_potential_entry` receipt; this is accepted at the planner
  level and is not a defect of the child runs.

## Decomposition and Rationale

| # | issue | feature_folder | depends_on | wave | complexity | rationale |
|---|---|---|---|---|---|---|
| 1 | #47 | 0047-desktop-python-sidecar | none | 0 | C3 | Introduces the cross-module protocol contract and task concurrency over `TaskRunner`. |
| 2 | #45 | 0045-desktop-frontend-toolchain | none | 0 | C3 | New language ecosystem, CI required-gate change, and Dependabot change. |
| 3 | #46 | 0046-desktop-electron-shell | 1, 2 | 1 | C3 | Process lifecycle and ordering invariants; consumes the protocol and the toolchain. |
| 4 | #48 | 0048-desktop-convert-view | 1, 3 | 2 | C2 | One view over an established contract and the shell bridge. |
| 5 | #49 | 0049-desktop-merge-views | 1, 3 | 2 | C3 | Two stateful views, index-based selection replacing the value-based Tk defect. |
| 6 | #50 | 0050-desktop-packaging-tk-retirement | 1, 4, 5 | 3 | C3 | Cross-cutting deletion, relocation, packaging, and entry-point change. |

Edges are contract edges only: the shell consumes the protocol (1) and the workspace (2); each
view consumes the protocol methods (1) and the preload bridge (3); retirement requires both views
at parity (4, 5) and the sidecar entry point (1). The toolchain and the sidecar are independent,
so wave 0 runs them in parallel, and the two views run in parallel in wave 2.

## Planned Waves

- Wave 0: #45 0045-desktop-frontend-toolchain, #47 0047-desktop-python-sidecar
- Wave 1: #46 0046-desktop-electron-shell
- Wave 2: #48 0048-desktop-convert-view, #49 0049-desktop-merge-views
- Wave 3: #50 0050-desktop-packaging-tk-retirement
