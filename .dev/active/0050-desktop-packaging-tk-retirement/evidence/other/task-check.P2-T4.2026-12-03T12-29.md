# Task Check [P2-T4]

Timestamp: 2026-12-03T12-29
Command: sh SCRATCH/issue-50-p2t4-check.sh (actionlint on .github/workflows/ci.yml, needs and SHA-pin checks, job-block parameter checks, `git grep -n -w Tk -- .github/workflows/ci.yml`, Grep of tests/ for ci.yml); pwsh -NoProfile -File SCRATCH/handshake-step.ps1 (the handshake step body run locally against the [P2-T3] frozen build)
EXIT_CODE: 0
Output Summary: actionlint (local install, winget package rhysd.actionlint) exit 0 with no findings. `desktop-package-smoke` appears in the `needs` of `full-run-marker` (line 322) and `ci-required-gate` (line 332). Every `uses:` line pins a 40-character SHA with a version comment (the same check as the `Workflow lint` step). Every job-block item printed BLOCK FOUND: name, `runs-on: windows-latest`, `timeout-minutes: 30`, checkout, `poetry==`, `poetry install --only main,packaging --no-interaction`, `npm ci`, `npm run package`, setup-python with the `quality-checks` SHA and `python-version: "3.13"`, setup-node with the `typescript-checks` SHA, `node-version: 22`, `cache: npm`, handshake step `shell: pwsh` with `system.handshake`, `system.shutdown`, `protocol_version`, `"1.0"`, and `$LASTEXITCODE`; presence step names `win-unpacked/resources/sidecar/quicken-helper-sidecar.exe`. Whole-word `Tk` search: no match. No test reads `ci.yml`.

## Exit Paths

Handshake step: non-zero process exit code -> `exit 1`; a response with `protocol_version` `1.0` -> `exit 0`; otherwise -> `exit 1`. Every path ends in an explicit `exit` (`.claude/rules/ci-workflows.md`). Presence step: missing file -> `exit 1`; otherwise the step ends after `echo` with status 0 (bash).

## Local Run of the Handshake Step

The step body, run with pwsh against `artifacts/desktop-build/sidecar/quicken-helper-sidecar/quicken-helper-sidecar.exe` from [P2-T3], printed the handshake response (`protocol_version` `1.0`) and the shutdown response (`shutting_down`) and exited 0.

## Changed Files

- `.github/workflows/ci.yml`: new job `desktop-package-smoke`; `needs` of `full-run-marker` and `ci-required-gate` extended; `quality-checks` comment reworded ("The application and its packaged desktop build target Windows (Windows path semantics)").

AC-3, AC-17, AC-18 remain unchecked: they are verified from the CI run by the orchestrator.
