# `phase-12-cross-reference-registry` — User Story

- Issue: #38
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-03T02-00
- Work Mode: full-feature
- Spec: `.dev/active/0038-phase-12-cross-reference-registry/spec.md`

## Story Statement

- As a developer of the future sidecar API, I want read-only, plain-data access to the current transaction pairings and category mapping, so that I can serialize session state to JSON and look up a partner in either direction without reaching into session internals or holding live domain objects.
- As a maintainer of the matching sessions, I want one tested one-to-one link store used by both `MatchSession` and `CategoryMatchSession`, so that the one-to-one rule is implemented once, no stale copy of pairing state exists, and `CategoryMatchSession.auto_match` cannot produce a many-to-one mapping.

## Problem / Why

The remediation roadmap (archived by issue #22 as `docs/archive/code-remediation-phase-5-12.archive.md`) left Phase 12.1, "Cross-reference registry", not started. The research for this issue found that pairing state already has one authoritative store per session, but that the one-to-one rule is hand-written twice and missing from `CategoryMatchSession.auto_match`, that `MatchSession._auto_pairs_cache` is a stale second copy, that reverse lookups scan every pair, and that no JSON-ready form of pairing state exists for the planned sidecar API.

## Scope Revisions

The early draft in `issue.md` is narrowed. The full table with reasons is in `## Scope Revisions` of the spec; in summary:

- `DataSession` ownership of a registry is not delivered: the sessions remain the single source of truth, a `DataSession` registry would be a second copy, and the change would require editing the file-size baseline file `quicken_helper/gui_viewers/merge_tab.py`.
- "Tabs and exporters read from it" is not delivered: no consumer recomputes pairings; all read `MatchSession.pairs`.
- "Reload preserves links" is deferred: it needs a `merge_tab.py` change and the Excel group identifier carried onto each transaction.
- Property-based tests are replaced by parametrized operation-sequence tests: `hypothesis` is not installed and no new dependency is permitted.
- One accepted behavior change: `CategoryMatchSession.auto_match` no longer leaves two Excel categories mapped to the same QIF category, and `mapping` becomes a property with snapshot semantics.

## Personas & Scenarios

- Persona: sidecar API developer
  - Builds the Python sidecar that a future React front end calls (GUI modernization direction recorded 2026-12-02).
  - Needs pairing state as JSON-native data and index lookups in both directions.
  - Constrained to the controllers' public API; must not depend on Tk code or private attributes.
- Scenario: serving the current pairings
  - The front end requests the matched pairs after an auto-match.
  - The sidecar calls `MatchSession.pairing_snapshot()` and returns the list of `{"bank_index", "excel_index"}` dictionaries with `json.dumps`.
  - The user selects an Excel row; the sidecar calls `bank_index_for(excel_index)` to highlight the paired bank row, or receives `None` when it is unpaired.
  - Expected outcome: data is ordered by bank index, is a copy, and is unaffected by later session changes.

- Persona: matching-session maintainer
  - Maintains `quicken_helper/controllers/match_session.py` and `category_match_session.py`.
  - Cares that the one-to-one rule holds after every operation and that existing behavior and tests are preserved.
- Scenario: re-running category auto-match after a manual mapping
  - The maintainer has mapped Excel category `E1` to QIF category `Q` manually.
  - Auto-match proposes `E2 -> Q`.
  - Expected outcome: the mapping becomes `{"E2": "Q"}` with no many-to-one entry, and the rule is enforced by the shared registry rather than by session code.

## Acceptance Criteria

### Story 1 — sidecar API developer

- [ ] The registry provides link, unlink, lookup in both directions, clear, `replace_all`, and a JSON-serializable `snapshot` with the semantics in spec AC-1, AC-2, AC-5, AC-6, AC-7, and AC-9.
- [ ] `MatchSession.excel_index_for` and `MatchSession.bank_index_for` return the partner index or `None` and reject out-of-range indices with `IndexError`, per spec AC-15.
- [ ] `MatchSession.pair_indices` and `MatchSession.pairing_snapshot` return new, bank-index-ordered plain data, and `pairing_snapshot` round-trips through JSON, per spec AC-16.
- [ ] `CategoryMatchSession.mapping` returns an isolated `dict[str, str]` copy, per spec AC-17.
- [ ] The registry module is pure in-memory logic with no file, network, GUI, or logging dependency, per spec AC-11.

### Story 2 — matching-session maintainer

- [ ] `link` enforces one-to-one by evicting prior partners on either side, rejects `None`, and `replace_all` rejects non-injective input with the store unchanged, per spec AC-3, AC-4, and AC-8.
- [ ] Parametrized operation-sequence tests assert the registry invariant after every step, per spec AC-10.
- [ ] `MatchSession` keeps pairings only in the registry, with `_pairs_ix`, `_auto_pairs_cache`, and the `used_excel` set removed, per spec AC-12.
- [ ] Existing matching behavior and existing tests are unchanged, per spec AC-13 and AC-21, and match, unmatch, and re-match keep all session views consistent, per spec AC-14.
- [ ] `CategoryMatchSession` keeps the mapping only in the registry, and the `mapping` setter rejects a many-to-one dictionary, per spec AC-17 and AC-18.
- [ ] `CategoryMatchSession.auto_match` evicts a conflicting existing entry, demonstrated by a test that failed before the change, per spec AC-19; the item-assignment test rewrites are the only edits to existing tests, per spec AC-20.
- [ ] Per-file and repository coverage, changed-line coverage, Black, Ruff, Pyright, file-size limits, prohibited-edit and suppression checks pass, per spec AC-22, AC-23, AC-24, AC-25, and AC-26.
- [ ] Workflow `CI` is green on the pull request head, per spec AC-27 (CI-dependent; checked off by the orchestrator at S9).

## Non-Goals

- A registry owned by `DataSession`, or any change to `quicken_helper/controllers/data_session.py`.
- Any change to `quicken_helper/gui_viewers/merge_tab.py` or its tests, including replacing its `list.index` lookups.
- Preserving links across a reload, and carrying the Excel `gid` onto `ExcelTransaction`.
- A session-level restore from a snapshot.
- Property-based testing with `hypothesis`, or any new dependency.
