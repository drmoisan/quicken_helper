# Deviation: Plan Assumptions Against the Merged Tree

Timestamp: 2026-12-03T12-06
Command: inspection of package.json, jest.config.cjs, .github/workflows/ci.yml, desktop/main/, tests/desktop/main/, config/
EXIT_CODE: 0
Output Summary: Five name or route differences between the plan and the merged tree of epic/gui-modernization-integration; none is a missing contract. Execution conforms to the merged tree.

| Plan assumption | Merged tree | Disposition |
|---|---|---|
| Root TypeScript `format` script is a check | `format` runs `prettier --write`; the check form is `format:check` | Baselines and gates run `npm run format:check` so drift is recorded, not rewritten. |
| D11 dependency-cruiser script "when separate" | Separate script `lint:arch` | Run beside `lint` in baselines and gates. |
| Jest coverage through the root `test:unit:coverage` configuration | The launcher `jest` suite runs `node run-jest.cjs` (= `test:unit`); `--coverage` is passed as an extra argument, matching `test:unit:coverage` | Jest runs go through `run-test-suite.sh jest [--coverage]`. |
| TypeScript CI job of D11 | Job id `typescript-checks`, name `desktop / TypeScript toolchain` | Used as the SHA-pin source for setup-node in [P2-T4]. |
| `config/test-execution-policy.json` | Absent; the launcher applies its defaults (suites `pytest` = `poetry run pytest -n auto`, `jest` = `node run-jest.cjs`) | No change. |
| Development resolver may exist in the shell child | `desktop/main/python-command.ts` (`resolvePythonCommand`, reads `QUICKEN_HELPER_PYTHON`) exists | Handled in [P2-T1] per its "extend that module" branch (out of scope for this delegation). |
