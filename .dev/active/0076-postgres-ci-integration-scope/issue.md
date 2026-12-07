# postgres-ci-integration-scope (Issue #76)

- Date captured: 2026-12-07
- Author: repository owner
- Status: Promoted -> .dev/active/0076-postgres-ci-integration-scope/ (Issue #76)

- Issue: #76
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/76
- Last Updated: 2026-12-07
- Work Mode: minor-audit

## Problem / Why

The CI job `Postgres integration (Linux)` runs `poetry run pytest -m integration tests/storage` (`.github/workflows/ci.yml`). Two other test files carry the `integration` marker and lie outside that path, so no CI job runs them:

- `tests/categories/test_categories_version_repository.py`
- `tests/categorization/test_repository.py`

The local test launcher excludes the integration lane, so these Postgres tests run nowhere by default. One acceptance criterion of issue #66 (the Postgres variant of the categorization repository test) could not be checked off during the epic #62 closeout (issue #73), because no CI run provides evidence for it. A regression in the Postgres paths of the categories and categorization repositories would not be detected by CI.

## Proposed Behavior

Widen the selection of the `postgres-integration` job so that every test marked `integration` runs against the `postgres:16` service container, for example `pytest -m integration tests` or an explicit list of the three directories. Update the job description under `## Trunk and CI` in `CLAUDE.md` to match.

## Acceptance Criteria (early draft)

- [ ] The `Postgres integration (Linux)` job runs the integration-marked tests in `tests/storage`, `tests/categories`, and `tests/categorization`.
- [ ] The job passes on a pull request into `main`.
- [ ] `CLAUDE.md` describes the widened selection.
- [ ] The remaining issue #66 criterion is checked off with the CI run as evidence, or a reason is recorded if the test fails.

## Constraints & Risks

- The two added test files have not run against Postgres in CI; they may fail on first run and need fixes.
- The job uses a password-free `QUICKEN_HELPER_TEST_POSTGRES_URL` with trust authentication; the added tests must read the same variable.
- No coverage is collected in this job, and that stays unchanged.

## Test Conditions to Consider

- [ ] The job log lists tests from all three directories.
- [ ] The integration tests stay excluded from the local launcher and from the Windows test job.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/postgres-ci-integration-scope/` folder from the template
