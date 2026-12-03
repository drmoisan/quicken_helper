# qif-account-block-round-trip (Plan)

- **Issue:** #36
- **Parent (optional):** none
- **Owner:** drmoisan
- **Last Updated:** 2026-12-02T19-44
- **Status:** Draft
- **Version:** 0.1

**Fail-closed evidence rule:** Include explicit baseline artifact tasks (static baselines and one `Phase 0 baseline` run of each test gate), final-QA artifact tasks, and coverage-comparison tasks for each in-scope language when policy requires coverage. If any required baseline artifact, QA artifact, or coverage-comparison artifact is missing, the audit verdict must be BLOCKED or INCOMPLETE, never PASS.

**Evidence accounting rule:** Record the expected artifact path or location in each evidence-producing task. Do not mark evidence-backed work complete without the artifact.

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

**Phase 0 — Context & Inputs**
- [ ] [P0-T1] Link approved spec: <spec link>
- [ ] [P0-T2] Record branch/commit baseline: <branch/commit>
- [ ] [P0-T3] List required environment/fixtures/data: <notes>

**Phase 1 — Preparation** (no-change phase: it changes no tracked file, so it has no `[phase-gate]` task; the next gate covers it)
- [ ] [P1-T1] Confirm scope is locked for this fix (no open spec gaps)
- [ ] [P1-T2] Sync workspace to target branch and ensure tooling is available

**Phase 2 — Regression Test (must fail first)**
- [ ] [P2-T1] [expect-fail] Add a small, deterministic regression test in the standard module file (use `tests/bugs/<YYYY>/#36-<desc>.py` only if no clear home exists)
- [ ] [P2-T2] [phase-gate] Run the phase gate (stages 1 to 6, unit stage over the union of the phase's task test selections) per `## Test Cadence (Mandatory)` in the `atomic-plan-contract` skill; the unit stage passes when its only failures are the expected failures of [P2-T1], each confirmed failing, and `<FEATURE>/evidence/qa-gates/phase-gate.P2.<timestamp>.md` lists them by name

**Phase 3 — Minimal Fix**
- [ ] [P3-T1] Apply the smallest change needed to make the regression test pass; avoid opportunistic refactors
- [ ] [P3-T2] [phase-gate] Run the phase gate (stages 1 to 6, unit stage over the union of the phase's task test selections) per `## Test Cadence (Mandatory)` in the `atomic-plan-contract` skill and record `<FEATURE>/evidence/qa-gates/phase-gate.P3.<timestamp>.md`

**Phase 4 — Verification Loop**
- [ ] [P4-T1] Re-run the repro to confirm expected behavior
- [ ] [P4-T2] Run formatter → linter → type checker → tests; restart loop if any step changes files or fails
- [ ] [P4-T3] Record the baseline (static and `Phase 0 baseline`), post-change, and comparison artifact paths and the per-file threshold results for each in-scope language where coverage is required

**Phase 5 — Documentation & Status**
- [ ] [P5-T1] Update spec/issue with outcomes, decisions, and any deviations from scope

**Phase 6 — PR & Handoff**
- [ ] [P6-T1] Prepare PR notes (summary, risks, validation performed, links to tests) and request review

**Phase 7 — Rollout / Follow-up**
- [ ] [P7-T1] Capture deployment/rollout notes and post-fix monitoring items
- [ ] [P7-T2] Record links (issue, PRs, related docs) for traceability
