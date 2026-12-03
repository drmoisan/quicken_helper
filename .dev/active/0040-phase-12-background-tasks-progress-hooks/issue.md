# phase-12-background-tasks-progress-hooks (Issue #40)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Promoted -> .dev/active/0040-phase-12-background-tasks-progress-hooks/ (Issue #40)

- Issue: #40
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/40
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The remediation roadmap `docs/code-remediation-phase-5-12.md` (archived by issue #22 as `docs/archive/code-remediation-phase-5-12.archive.md`) left Phase 12.2, "Backgroundable tasks / progress hooks", not started. Loading, matching, and conversion run on the GUI thread, so large QIF or Excel files block the interface and give no progress feedback.

## Proposed Behavior

- Define a progress-reporting protocol (start, advance, finish, cancel) that controllers accept as an optional parameter with a no-op default.
- Run long operations (QIF load, Excel load, matching, export) through a task runner that executes off the GUI thread and marshals progress and results back to it.
- Keep controller logic independent of the GUI toolkit, so the planned replacement of the Tk interface can reuse the same hooks.

## Acceptance Criteria (early draft)

- [ ] A progress protocol and a no-op default implementation, with unit tests.
- [ ] `DataSession` load operations and the matching sessions report progress through the protocol without behavior change when no reporter is supplied.
- [ ] Cancellation stops an operation and leaves session state unchanged, verified by tests using a deterministic fake runner.
- [ ] Coverage of new modules meets the thresholds stated in `CLAUDE.md`.

## Constraints & Risks

- Tests must not use real threads or wall-clock waits; a deterministic fake runner is required.
- The owner has decided to replace the Tk interface; GUI wiring should be minimal until that replacement is designed.

## Test Conditions to Consider

- [ ] Unit coverage of the progress protocol and the fake runner.
- [ ] Cancellation midway through a load and a match.
- [ ] Error propagation from a background operation to the caller.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/phase-12-background-tasks-progress-hooks/` folder from the template
