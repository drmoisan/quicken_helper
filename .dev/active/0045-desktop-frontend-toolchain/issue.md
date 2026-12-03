# desktop-frontend-toolchain (Issue #45)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0045-desktop-frontend-toolchain/ (Issue #45)
- Epic: gui-modernization (`.dev/epics/gui-modernization/epic.md`), wave 0, complexity C3

- Issue: #45
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/45
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The repository has no TypeScript workspace, toolchain, or CI job, so the React front end and the Electron shell have nowhere to land and no quality gate.

## Proposed Behavior

- A root npm package (Node 22 LTS, `package-lock.json`) laid out per epic decision D6, with `desktop/shared/` and a minimal `desktop/renderer/` React application built by Vite, so every toolchain stage runs over real code.
- TypeScript strict, Prettier, ESLint per `.claude/rules/typescript.md` (including the `no-restricted-syntax` determinism ban), Jest with `ts-jest`, `jsdom`, and React Testing Library, and `dependency-cruiser` boundary rules of decision D6.
- Root scripts `format`, `lint`, `typecheck`, `test:unit`, `test:unit:coverage` (through `run-jest.cjs`), and an architecture-boundary script; Jest per-file coverage thresholds of 85% line and 75% branch.
- A new CI job on `windows-latest` required by `CI full run` and `CI Required Gate` (decision D11), Dependabot `npm` coverage inside the existing `all-dependencies` group, and updates to `CLAUDE.md` `## Toolchain` and `## Trunk and CI`.

## Acceptance Criteria (early draft)

- [ ] Format, lint, type check, boundary check, and Jest coverage pass locally and in the new CI job.
- [ ] A deliberate boundary violation (renderer importing a Node module) is rejected by `dependency-cruiser`, shown by a test or recorded check.
- [ ] `.github/dependabot.yml` lists the `npm` ecosystem in the `all-dependencies` group and passes the existing schema check.
- [ ] Existing Python CI jobs keep passing.
- [ ] New TypeScript production files meet the coverage thresholds stated in `CLAUDE.md`.

## Constraints & Risks

- Every development dependency added (TypeScript, React, React DOM, Vite, Jest, ts-jest, jsdom environment, Testing Library, ESLint and its plugins, Prettier, dependency-cruiser, type packages) is stated in the pull request body.
- Every action reference in the workflow stays pinned to a commit SHA.

## Next Step

- [ ] Promote to GitHub issue (feature)
