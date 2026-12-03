# post-epic-cleanup (Issue #58)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0058-post-epic-cleanup/ (Issue #58)

- Issue: #58
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/58
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The GUI modernization epic (issue 44) removed the Tk interface and left a set of small, recorded follow-ups from earlier features. One of them can damage data: the merge apply path copies a matched spreadsheet row's category onto a QIF transaction and appears to have no protection for transfers, whose category is an account name in square brackets (for example `[Savings]`). Overwriting that value turns a transfer into an expense and orphans its other half on import into Quicken.

## Proposed Behavior

One cleanup feature, with research first deciding which candidates still apply after the epic:

1. Transfer guard. Reproduce the overwrite with a test. If it reproduces, the apply path skips transactions and split lines whose category is a bracketed account name, leaves them unchanged, and reports the skipped count through the existing result path so the desktop Merge view can show it.
2. QIF follow-ups recorded under `.dev/active/0036-qif-account-block-round-trip/evidence/other/`: split transactions emit `L--Split--` in place of the category; digit-only date text is read as a serial number; empty CSV tag columns.
3. Review follow-ups from issues 40 and 42 and from the epic children: one shared test reporter double; run-time validation of a pipeline step's role; three short docstrings in `quicken_helper/controllers/conversion_pipeline.py`.
4. The three deferred review notes on `.github/workflows/ci.yml` from issue 24.
5. A dependency-review job for pull requests, described in `.dev/potential/2026-12-02-dependency-review-job.md`. The repository is public, so the dependency graph is available.

## Acceptance Criteria (early draft)

- [ ] A test shows whether applying a matched row overwrites a bracketed transfer category; if it does, apply skips transfers and reports the skipped count.
- [ ] Each QIF follow-up is fixed with a test, or dropped with a recorded reason.
- [ ] Each review follow-up is delivered, or deferred with a recorded reason.
- [ ] The `CI` workflow passes `Workflow lint` with every action reference pinned to a commit SHA.
- [ ] Coverage stays at or above 85% line and 75% branch for every new or modified production file.

## Constraints & Risks

- `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` is near the file-size advisory tier; a change that grows it splits it first.
- A change to transfer handling must not alter the output for non-transfer transactions.
- The missing `scripts/` validators are out of scope; they belong to the harness source repository.

## Test Conditions to Consider

- [ ] Unit coverage areas: transfer detection on transaction and split categories; apply result counts; QIF emission of split categories; date text parsing; CSV tag columns.
- [ ] Integration scenarios: none beyond the CI workflow run.
- [ ] CLI/API examples: sidecar apply result payload with a skipped-transfer count.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/post-epic-cleanup/` folder from the template
