# phase-12-cross-reference-registry (Issue #38)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Promoted -> .dev/active/0038-phase-12-cross-reference-registry/ (Issue #38)

- Issue: #38
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/38
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The remediation roadmap `docs/code-remediation-phase-5-12.md` (archived by issue #22 as `docs/archive/code-remediation-phase-5-12.archive.md`) completed Phases 5 to 11 and left Phase 12.1, "Cross-reference registry", not started. Matched QIF and Excel records are currently paired inside the matching sessions (`quicken_helper/controllers/match_session.py`, `category_match_session.py`), with no shared registry that other workflows can query for the link between a Quicken transaction, its Excel row, and its category mapping.

## Proposed Behavior

- Add a cross-reference registry owned by the `DataSession` controller that records links between Quicken transactions, Excel rows, and category mappings by stable keys.
- Matching sessions write their pairings to the registry; tabs and exporters read from it instead of recomputing pairings.
- The registry is pure in-memory logic with no file or GUI dependency.

## Acceptance Criteria (early draft)

- [ ] A registry type with add, remove, and lookup operations by transaction key and by Excel row key, with unit and property-based tests.
- [ ] `MatchSession` and `CategoryMatchSession` record and clear pairings through the registry, with existing matching behavior unchanged.
- [ ] Coverage of the new module meets the thresholds stated in `CLAUDE.md`.

## Constraints & Risks

- Keys must remain stable when a file is reloaded; otherwise links are lost.
- The registry must not become a second source of truth that disagrees with the session state.

## Test Conditions to Consider

- [ ] Unit coverage of add, remove, lookup, and duplicate-key handling.
- [ ] Session-level scenario: match, unmatch, and re-match update the registry consistently.
- [ ] Reload of the same QIF file preserves registry links.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/phase-12-cross-reference-registry/` folder from the template
