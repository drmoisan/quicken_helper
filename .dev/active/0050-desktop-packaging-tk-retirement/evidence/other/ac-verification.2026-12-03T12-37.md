# AC Verification (issue #50)

Timestamp: 2026-12-03T12-37
Command: mapping of each acceptance criterion of `spec.md` (`## Acceptance Criteria`, lines in order AC-1 to AC-23; `user-story.md` holds the same items) to its evidence
EXIT_CODE: 0
Output Summary: 16 of 23 criteria verified and checked in both source files. AC-3, AC-12, AC-15, AC-17, AC-18 await the CI run of the branch head; AC-11 and AC-19 await the pull request body (text prepared in `evidence/other/pr-statements.2026-12-03T12-37.md`).

| AC | Criterion (abridged) | Status | Evidence |
|---|---|---|---|
| AC-1 | No module under `quicken_helper/` imports `tkinter` | PASS | `scope-check.2026-12-03T12-35.md` (AC-7 search, no match) |
| AC-2 | Relocated modules keep behavior | PASS | `task-check.P1-T2`, `task-check.P1-T3`; final pytest 1323 passed |
| AC-3 | Packaging smoke succeeds in CI | PENDING (CI) | Orchestrator `ci-run` artifact; local build passed (`task-check.P2-T3.2026-12-03T12-27.md`) |
| AC-4 | File-size baseline lists no deleted file | PASS | `task-check.P1-T5.2026-12-03T12-13.md`; `config/file-size-baseline.json` `files` empty |
| AC-5 | Production files meet thresholds | PASS | `final-qc-pytest.2026-12-03T12-33.md`, `final-qc-jest.2026-12-03T12-34.md`, `coverage-per-file.2026-12-03T12-35.md` |
| AC-6 | DPK-1 parity check recorded before deletion | PASS | `parity-precondition.2026-12-03T12-06.md` |
| AC-7 | `gui_viewers` folders absent; search returns no match | PASS | `scope-check.2026-12-03T12-35.md` |
| AC-8 | New module locations with tests at >= 85/75 | PASS | `coverage-per-file.2026-12-03T12-35.md` (100/100 each) |
| AC-9 | Pipeline and I/O service import new locations; pytest passes with `tests/controllers/` | PASS | `final-qc-pytest.2026-12-03T12-33.md` |
| AC-10 | DPK-4 helpers absent | PASS | `scope-check.2026-12-03T12-35.md` (AC-10 search, no match) |
| AC-11 | README records Probe intended difference; PR body states the same | PENDING (PR body) | README part: `task-check.P2-T5.2026-12-03T12-31.md`; body text: `pr-statements.2026-12-03T12-37.md` |
| AC-12 | No console script or deleted-module entry; `poetry check --lock` passes in CI static job | PENDING (CI) | Local: `final-qc-python-static.2026-12-03T12-33.md` (`poetry check --lock` exit 0); `task-check.P2-T3` (no scripts section) |
| AC-13 | Sidecar entry calls `configure_logging()` before serving | PASS | `task-check.P1-T6.2026-12-03T12-15.md` |
| AC-14 | `sidecar-command.ts` and its test, coverage, per-file threshold | PASS | `task-check.P2-T1.2026-12-03T12-20.md`, `final-qc-jest.2026-12-03T12-34.md` |
| AC-15 | Main entry spawns the resolved command with `windowsHide: true`, tests passing in CI | PENDING (CI) | Local: `task-check.P2-T2.2026-12-03T12-22.md`, final Jest 581 passed |
| AC-16 | `electron-builder.yml` and package scripts | PASS | `task-check.P2-T3.2026-12-03T12-27.md` |
| AC-17 | `Desktop packaging smoke` and `Workflow lint` pass on the branch head | PENDING (CI) | Local actionlint and handshake: `task-check.P2-T4.2026-12-03T12-29.md` |
| AC-18 | Job in both `needs`; `CI Required Gate` succeeds | PENDING (CI) | `needs` part verified in `task-check.P2-T4.2026-12-03T12-29.md` |
| AC-19 | Dependencies placed; PR body lists each with reason | PENDING (PR body) | Placement: `task-check.P2-T3.2026-12-03T12-27.md`; body text: `pr-statements.2026-12-03T12-37.md` |
| AC-20 | Potential entry declined with resolution | PASS | `task-check.P2-T5.2026-12-03T12-31.md` |
| AC-21 | Docs describe the desktop interface and VizTracer example | PASS | `task-check.P2-T5.2026-12-03T12-31.md` |
| AC-22 | `CLAUDE.md` sections updated | PASS | `task-check.P2-T5.2026-12-03T12-31.md` |
| AC-23 | Toolchain clean in one pass; no file above 800 lines | PASS | Final QC artifacts; `scope-check.2026-12-03T12-35.md` |
