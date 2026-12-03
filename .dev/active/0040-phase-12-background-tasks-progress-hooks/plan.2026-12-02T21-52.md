# phase-12-background-tasks-progress-hooks - Plan

- **Issue:** #40
- **Parent (optional):** none
- **Owner:** drmoisan
- **Last Updated:** 2026-12-02T21-52
- **Status:** Draft
- **Version:** 0.1

## Required References

- General Coding Standards: [`.github/instructions/general-code-change.instructions.md`](../../../.github/instructions/general-code-change.instructions.md)
- General Unit Test Policy: [`.github/instructions/general-unit-test.instructions.md`](../../../.github/instructions/general-unit-test.instructions.md)
- (Add language-specific policies as needed, e.g. `python-code-change.instructions.md`)

**All work must comply with these policies; do not duplicate their content here.**

## Implementation Plan (Atomic Tasks)

> **Instructions for this section:**
> - Break work into **Phases** (broad buckets) and **Atomic Tasks** (binary, 5-30 min units).
> - Use `- [ ] [P#-T#]` for every task.
> - Start every task with a **strong verb** (Implement, Create, Update, Verify).
> - No "bucket" tasks like "Refactor module" or "Write tests"; split them into specific, verifiable steps.
> - **Self-Validating Phases:** Include necessary test creation/update tasks *within* the phase that implements the code. Do not defer verification to a final "Testing" phase.
> - Include explicit baseline artifact tasks (static baselines and one `Phase 0 baseline` run of each test gate), final-QA artifact tasks, and coverage-comparison tasks for every language in scope when policy requires coverage.
> - Name the expected artifact path or location in each evidence-producing task's acceptance criteria.
> - If any required baseline artifact, QA artifact, or coverage-comparison artifact is missing, the audit verdict must be BLOCKED or INCOMPLETE, never PASS.

### Phase 0: Context & Inputs
- [ ] [P0-T1] <Atomic task>

### Phase 1: <Phase Name>
- [ ] [P1-T1] <Atomic task with strong verb>
- [ ] [P1-T2] <Atomic task>
  - Preconditions: <optional>
  - Acceptance: <optional>
- [ ] [P1-T3] [phase-gate] Run the phase gate (stages 1 to 6, unit stage over the union of the phase's task test selections) per `## Test Cadence (Mandatory)` in the `atomic-plan-contract` skill and record `<FEATURE>/evidence/qa-gates/phase-gate.P1.<timestamp>.md`

### Phase 2: <Phase Name>
- [ ] [P2-T1] <Atomic task>
- [ ] [P2-T2] <Atomic task>

**Runtime tier rule:** the test tasks of each suite follow the cadence that the Runtime tiers: line of the planner prompt names for that suite, and CURRENT when the line is absent, as `### Runtime Tiers` in the `atomic-plan-contract` skill states. A suite at the T4 tier gets a final-QA task for one full confirmation pass after the scoped passes; a suite at the T6 tier runs the selection of changed code locally, and the CI run on the PR head is its full run.

## Pre-Mortem

<!-- One bullet per label; state how the next review or CI run could fail on that dimension and the mitigation, or "not applicable" with the reason. -->
- Review checklists:
- Coverage:
- Mirror parity:
- File size:
- Test isolation:
- CI-only behavior:
- Evidence:

## Test Plan

- Unit: ...
- Integration: ...
- Manual/CLI: ...
- Coverage evidence: list baseline artifact paths (static and `Phase 0 baseline`), post-change artifact paths, and comparison artifact paths, with the per-file threshold results from the single gate run, for each in-scope language

## Open Questions / Notes

- ...
