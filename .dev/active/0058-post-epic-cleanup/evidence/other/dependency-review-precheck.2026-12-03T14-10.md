# Dependency Review Precheck

Timestamp: 2026-12-03T14-09
Command: gh api repos/{owner}/{repo}/dependency-graph/sbom --jq .sbom.SPDXID
EXIT_CODE: 1
Output Summary: The dependency-graph SBOM call returned HTTP 404 (`Not Found`). The add branch does not apply; the dependency-review item is DEFERRED, and neither `.github/workflows/ci.yml` nor `docs/developer-tooling.md` is changed by [P4-T4].

## SBOM check

- Command: `gh api repos/{owner}/{repo}/dependency-graph/sbom --jq .sbom.SPDXID`
- EXIT_CODE: 1
- Output: `{"message":"Not Found","documentation_url":"https://docs.github.com/rest","status":"404"}gh: Not Found (HTTP 404)`
- Reading: the repository's dependency graph is not available to the API (it is likely not enabled; enabling it is an owner setting outside this feature, spec decision D11).

## Action tag lookup (recorded for a later add)

- Command: `gh api repos/actions/dependency-review-action/git/ref/tags/v5.0.1 --jq '.object.type + " " + .object.sha'`
- EXIT_CODE: 0
- Output: `commit bbc44d14a204704ccc493733616cd1e93a0321ec`
- `.object.type` is `commit`, so no dereference through `git/tags/<sha>` is needed. The observed SHA equals the research value in spec decision D12.

## Decision

- Branch taken: defer (SBOM call returned 404).
- `.github/workflows/ci.yml`: no `dependency-review` job added; `needs:` of `full-run-marker` and `ci-required-gate` unchanged.
- `docs/developer-tooling.md`: no `Dependency review` row added; check and job counts unchanged.
- Follow-up: recorded in `evidence/other/follow-ups.<timestamp>.md` ([P5-T4]). Adding the job requires the owner to enable the dependency graph first.
