# missing-scripts-validators (Potential)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Draft

## Problem / Why

The harness skills name two repository-side tools that do not exist in this repository, because there is no `scripts/` directory:

- `scripts/dev_tools/validate_orchestration_artifacts.py`: the branch-current plan and checkpoint validator. Without it, plan and checkpoint validation uses only the installed MCP validator, which applies the rule set of the installed extension release rather than the current one.
- `scripts/powershell/PoshQC/PoshQC.psd1`: the PoshQC module that the `pester` launcher suite imports. Without it, the `pester` suite cannot run, so a change to the PowerShell files under `quicken_helper/utilities/developer/` or to `tests/utilities/collect-pull-request-context.ps1` has no local Pester gate.

This was recorded in the issue #22 research (`## Additional Findings`).

## Proposed Behavior

- Decide, with the harness owner, whether these tools are delivered by push-down or vendored into this repository.
- Make the branch-current plan validator runnable through `env -u VIRTUAL_ENV poetry run python -m scripts.dev_tools.validate_orchestration_artifacts plan <path>`.
- Make the `pester` launcher suite runnable so that PowerShell changes have a local Pester gate with coverage.

## Acceptance Criteria (early draft)

- [ ] `env -u VIRTUAL_ENV poetry run python -m scripts.dev_tools.validate_orchestration_artifacts plan <plan path>` runs and reports the same result as the MCP validator for a known-good plan.
- [ ] `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pester` runs the repository's Pester tests and exits 0.
- [ ] The repository's PowerShell production files appear in the Pester coverage report.

## Constraints & Risks

- If the tools are pushed down, hand edits are not permitted; the push-down manifest governs them.
- Adding `scripts/` brings it into Black, Ruff, and Pyright scope unless it is pushed-down harness content, which would need the same exclusions as `.claude/`.

## Test Conditions to Consider

- [ ] Plan validation of this repository's feature plans.
- [ ] A Pester run over `tests/utilities/collect-pull-request-context.ps1`.
- [ ] Line coverage of the PowerShell production files against the 85% PowerShell threshold.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/missing-scripts-validators/` folder from the template
