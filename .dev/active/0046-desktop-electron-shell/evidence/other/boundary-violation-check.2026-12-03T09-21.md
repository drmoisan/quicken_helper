# Boundary Violation Check

Timestamp: 2026-12-03T09-21
Command: npm run lint:arch (`depcruise --config .dependency-cruiser.cjs desktop`), run three times
EXIT_CODE: 1, 0, 0 (run 1 is the expected failure)
Output Summary: The rule `electron-value-import-outside-entry` in `.dependency-cruiser.cjs` forbids a non-type-only dependency on Electron (`electronPaths`) from any module under `desktop/` other than `desktop/main/index.ts` and `desktop/preload/index.ts` (`dependencyTypesNot: ["type-only"]`; `tsPreCompilationDeps: true` unchanged).

| Run | Probe `desktop/main/boundary-probe.ts` | Exit | Result |
|---|---|---|---|
| 1 | `import { app } from "electron";` (value import) | 1 | `error electron-value-import-outside-entry: desktop/main/boundary-probe.ts → node_modules/electron/index.js`; 1 violation, 30 modules, 58 dependencies |
| 2 | `import type { App } from "electron";` (type-only import) | 0 | no dependency violations, 30 modules, 58 dependencies |
| 3 | probe deleted | 0 | no dependency violations, 29 modules, 57 dependencies |

The probe file is deleted; it is not part of the change set. The committed fixture check `npm run arch:violation-fixture` still reports its single expected `renderer-no-node-builtins` violation after the rule was added.
