# epic-62-closeout-records (Issue #73)

- Date captured: 2026-12-07
- Author: repository owner
- Status: Promoted -> .dev/active/0073-epic-62-closeout-records/ (Issue #73)

- Issue: #73
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/73
- Last Updated: 2026-12-07
- Work Mode: minor-audit

## Problem / Why

Epic 62 (all-in-one helper) merged into `main` through pull request 71. Two kinds of records were left out of date:

1. The epic status page `.dev/epics/all-in-one-helper/epic-status.md` on `main` predates the final merge, and `.dev/epics/gui-modernization/epic-status.md` was never committed.
2. The `spec.md` and `user-story.md` files of seven epic children (issues 63, 65, 66, 67, 68, 69, and 70) still carry 34 unchecked acceptance criteria. Most were pending the integration CI run, which has since passed on the integration pull request.

## Proposed Behavior

One records-only change, with no production code and no test code:

1. Commit the current epic status page of epic 62 and the status page of the GUI modernization epic, after checking each against the merged state of `main`.
2. For each unchecked acceptance criterion in the seven child folders, check the criterion off when committed evidence supports it (a CI result, a committed evidence file, or code and tests on `main`), and cite that evidence. Leave a criterion unchecked when no evidence supports it and record the reason.

## Acceptance Criteria

- [x] `.dev/epics/all-in-one-helper/epic-status.md` on the branch states the merged state of epic 62: every child merged, with merge commit ids that exist on `main`, and the integration pull request merged.
- [x] `.dev/epics/gui-modernization/epic-status.md` is committed and agrees with the merged state of that epic on `main`.
- [x] Each of the 34 unchecked acceptance criteria in the `spec.md` and `user-story.md` files of issues 63, 65, 66, 67, 68, 69, and 70 is either checked with cited evidence or left unchecked with a recorded reason, in one evidence file under the feature folder.
- [x] The branch diff against `main` changes no file outside `.dev/` and `.claude/agent-memory/`.
- [x] The `CI` workflow passes on the pull request head, including `Privacy scan`.

## Constraints & Risks

- The repository is public: committed text contains no personal data, and examples are synthetic.
- Checking a criterion without evidence would misstate delivery; an unsupported criterion stays unchecked.
- `issue.md` files of the children hold early-draft criteria and are out of scope.

## Test Conditions to Consider

- [ ] Unit coverage areas: none; no code changes.
- [ ] Integration scenarios: the CI workflow run on the pull request.
- [ ] CLI/API examples: none.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/epic-62-closeout-records/` folder from the template
