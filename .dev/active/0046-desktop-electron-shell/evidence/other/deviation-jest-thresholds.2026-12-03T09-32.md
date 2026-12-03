# Deviation: Per-File Jest Threshold Values

Timestamp: 2026-12-03T09-32
Task: [P3-T3]

## Plan text

Add one explicit `coverageThreshold` entry (`lines` threshold 85, `branches` threshold 75) for every production file created or edited by [P1-T2] to [P3-T2].

## Merged configuration

The merged `jest.config.cjs` (from #45) reads both thresholds from `## Coverage Thresholds` of `CLAUDE.md` into `lineThreshold` and `branchThreshold`, and states that "no figure is repeated here"; its one recorded threshold key is the glob `./desktop/**/*.{ts,tsx}`.

## Conformed implementation

Each of the 22 explicit per-file entries is `{ lines: lineThreshold, branches: branchThreshold }`, built from the list `shellProductionFiles`. With the current `CLAUDE.md` the values are 85 and 75, as the plan requires (verified by loading the configuration: `{"lines":85,"branches":75}` for `./desktop/main/index.ts`). Reading the figures from `CLAUDE.md` keeps the merged single-source rule; writing the literals 85 and 75 would duplicate them. The recorded glob entry is kept unchanged.
