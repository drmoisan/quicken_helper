# Remediation Inputs — Issue #49 (cycle 1, merge conflict)

Remediation-Mode: light

- Trigger: fan-in merge conflict. The integration branch `epic/gui-modernization-integration` moved from `5dc649be2ba84cd6c1b7bf3cd2ffaf980eb771e7` to `593e748bd8f5a4308be465ff10ba1ddd6b55057f` (PR #54, issue #48, Convert view). Merging it into `feature/desktop-merge-views-49` (head `e4367f0be72b362be0f5f22199fc5108cac0a772`) stopped with two content conflicts. The merge is in progress in the worktree.
- Reviewed head before the merge: `9f2031661a6c4536345f1ca0575dc0c1c69d2524` (review verdict PASS, records dated 2026-12-03T11-37).

## Findings

### MC-1 — conflict in `desktop/renderer/app.tsx`

- Remediability: autonomous
- Finding-Scope: contained
- Both sides add to the renderer root. The feature side imports `createMergeApi`, `MergeApiProvider`, `type MergeApi` from `./merge/mergeApi` and `MergeView` from `./merge/MergeView`, and renders `MergeView` inside `MergeApiProvider` when the merge port is not null. The integration side imports `ConvertViewHost` from `./convert/ConvertViewHost` and renders `<ConvertViewHost />`.
- Required resolution: keep both imports and both rendered views. Render `<ConvertViewHost />` and the conditional Merge block, both after the status banner. Keep the rest of the feature-side component unchanged.

### MC-2 — conflict in `jest.config.cjs`

- Remediability: autonomous
- Finding-Scope: contained
- Both sides add a per-file coverage list after `shellProductionFiles`: `mergeProductionFiles` (issue 49) and `convertViewProductionFiles` (issue 48).
- Required resolution: keep both lists with their comments, and build `perFileThresholds` from `[...shellProductionFiles, ...convertViewProductionFiles, ...mergeProductionFiles]`.

## Light Fix Tasks

- [x] [L-T1] Resolve MC-1 in `desktop/renderer/app.tsx` as stated above, with no conflict markers left.
- [x] [L-T2] Resolve MC-2 in `jest.config.cjs` as stated above, with no conflict markers left.
- [x] [L-T3] Check the root component tests from both sides (`tests/desktop/renderer/app.test.tsx`, `tests/desktop/renderer/app.convert.test.tsx`, `tests/desktop/renderer/app.status-banner.test.tsx`) against the combined root, and adjust test code only where a test fails because the other view is now also rendered. Do not change production behavior to satisfy a test.
- [x] [L-T4] Run the full TypeScript toolchain (format check, ESLint, `tsc --noEmit`, dependency-cruiser, Jest with coverage) and the Python static and test stages, and confirm per-file coverage of at least 85% line and 75% branch for every Merge and Convert production file and the root component. Record the results under `evidence/qa-gates/` with a `merge-conflict` file name and timestamp.
- [x] [L-T5] Stage the resolved files and complete the merge commit (`git commit --no-edit`) so that `origin/epic/gui-modernization-integration` is an ancestor of HEAD. Do not push.
