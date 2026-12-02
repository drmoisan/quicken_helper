# dependency-review-job (Potential)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Draft

## Problem / Why

The research for issue #24 proposed a `Dependency review` job that fails a pull request when it introduces a dependency version with a known vulnerability. The job was omitted from `.github/workflows/ci.yml` because the dependency-graph SBOM endpoint (`GET repos/{owner}/{repo}/dependency-graph/sbom`) returned 404, so the dependency graph appears to be disabled for this repository. The review action needs the dependency graph, and a failing check would block `CI Required Gate` on every pull request.

## Proposed Behavior

- The repository owner enables the dependency graph: repository settings, page "Code security", setting "Dependency graph". This is an owner setting that issue #24 did not change.
- After the setting is enabled and the SBOM endpoint returns a document, add the job of research Q2 (issue #24) to `.github/workflows/ci.yml` as the starting proposal:

```yaml
  dependency-review:
    name: Dependency review
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Review dependency changes
        uses: actions/dependency-review-action@bbc44d14a204704ccc493733616cd1e93a0321ec # v5.0.1
        with:
          fail-on-severity: moderate
```

- Add `dependency-review` to the `needs:` list of `ci-required-gate`. Because the job runs only on `pull_request` events, the gate step then needs an event input and an exception that accepts a skipped `dependency-review` result on push and dispatch runs only (research Q2 gate proposal).
- Re-verify the action SHA against the tag with `gh api repos/actions/dependency-review-action/commits/v5.0.1 --jq .sha`, or pin the newest release of the same major version.

## Acceptance Criteria (early draft)

- [ ] The dependency-graph SBOM endpoint returns a document for the repository.
- [ ] The job `Dependency review` runs on pull requests and succeeds on a pull request that adds no vulnerable dependency.
- [ ] `CI Required Gate` fails when `Dependency review` fails on a pull request, and passes on push and dispatch runs where the job is skipped.
- [ ] The action reference is pinned to a full commit SHA with a version comment and passes the step `Require commit-SHA pinned actions`.

## Constraints & Risks

- Enabling the dependency graph is an owner setting outside the agent workflow.
- The gate exception for a skipped job reintroduces conditional gate logic that issue #24 removed; it must accept a skipped result only for `dependency-review` and only on events other than `pull_request`.
- `fail-on-severity: moderate` may block pull requests on advisories without a fixed version; the threshold may need adjustment after the first runs.

## Test Conditions to Consider

- [ ] A pull request run with no dependency change (the action reports no changes and succeeds).
- [ ] A push run on `main` (the job is skipped and the gate passes).
- [ ] actionlint and the SHA pin check on the changed workflow.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/dependency-review-job/` folder from the template
