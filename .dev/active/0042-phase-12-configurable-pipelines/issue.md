# phase-12-configurable-pipelines (Issue #42)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Promoted -> .dev/active/0042-phase-12-configurable-pipelines/ (Issue #42)

- Issue: #42
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/42
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The remediation roadmap `docs/code-remediation-phase-5-12.md` (archived by issue #22 as `docs/archive/code-remediation-phase-5-12.archive.md`) left Phase 12.3, "Configurable pipelines", not started. The conversion and merge flows (QIF to CSV, QIF and Excel matching, QIF writing) are fixed sequences inside controllers and tabs, so a user cannot reorder, skip, or add steps such as payee filtering or category remapping without code changes.

## Proposed Behavior

- Define a pipeline as an ordered list of named, pure transformation steps over the in-memory data model (`quicken_helper/data_model/`).
- Provide built-in steps for the existing flows (load, filter, match, convert, write) and a declarative configuration that selects and orders them.
- Keep file I/O at the pipeline boundaries; steps remain pure and individually testable.

## Acceptance Criteria (early draft)

- [ ] A pipeline type and step protocol, with unit and property-based tests for step composition.
- [ ] The existing QIF-to-CSV conversion expressed as a default pipeline produces output identical to the current flow.
- [ ] Invalid configurations (unknown step, missing required step) fail with a specific error at construction time.
- [ ] Coverage of new modules meets the thresholds stated in `CLAUDE.md`.

## Constraints & Risks

- Output of the default pipelines must match current behavior exactly; golden comparisons may be needed.
- The configuration format must be versioned to allow later changes without breaking saved configurations.

## Test Conditions to Consider

- [ ] Unit coverage of each built-in step.
- [ ] Equivalence of the default pipeline and the current conversion flow.
- [ ] Configuration validation errors.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/phase-12-configurable-pipelines/` folder from the template
