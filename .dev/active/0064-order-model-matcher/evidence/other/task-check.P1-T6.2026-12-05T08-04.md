# Task Check P1-T6 (app.tsx, jest.config.cjs)

Timestamp: 2026-12-05T08-04
Command: npx prettier --check desktop/renderer/app.tsx jest.config.cjs
EXIT_CODE: 0
Output Summary: "All matched files use Prettier code style!" (exit 0); conflict-marker lines 0 in both files. `app.tsx` imports `OrdersView` and `SettingsViewHost` once each and renders both (auto-merged JSX); the `App` doc comment names the sidecar status banner, the Convert, Merge, and Orders views, and the settings view. `jest.config.cjs` keeps `ordersProductionFiles` and `settingsProductionFiles` with their comments and spreads both into `perFileThresholds`.

## Changed files

- desktop/renderer/app.tsx
- jest.config.cjs

## Selection and rule

Prettier check only (`### Task Checks During the Merge`); ESLint, tsc, and the Jest selection (`tests/desktop/renderer/app.test.tsx`, `tests/desktop/renderer/app.settings.test.tsx`, and every test importing `desktop/renderer/app`) run in P1-T10. `jest.config.cjs` is a configuration path whose effect is checked by every Jest run.
