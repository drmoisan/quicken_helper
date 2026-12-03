# Task Check [P2-T2]

Timestamp: 2026-12-03T12-22
Command: npx prettier --write <task files>; npx eslint <task files>; npm run typecheck; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/main/index.test.ts tests/desktop/main/python-command.test.ts tests/desktop/main/sidecar-command.test.ts --coverage --collectCoverageFrom=desktop/main/index.ts --collectCoverageFrom=desktop/main/python-command.ts --collectCoverageFrom=desktop/main/sidecar-command.ts "--coverageThreshold={}"
EXIT_CODE: 0
Output Summary: Prettier: three files unchanged; ESLint exit 0, no findings; tsc --noEmit exit 0. Jest: 24 passed, 0 failed, including "packaged mode spawns the resolved sidecar hidden", which asserts the spawned command `<resources>\sidecar\quicken-helper-sidecar.exe`, empty arguments, and spawn options `{ cwd: <resources>, windowsHide: true, shell: false, env: { PATH, QUICKEN_HELPER_LOG_DIR: <injected logs dir> } }`. Coverage: `desktop/main/index.ts` 100% lines and 100% branches (Phase 0: 100/100, no drop); `python-command.ts` 100/100; `sidecar-command.ts` 100/100. A grep of `desktop/main/index.ts` finds `import { resolveSidecarCommand } from "./sidecar-command";`.

## Changed Files

- `desktop/main/index.ts` (DPK-8 (a) and (b)): the new `resolveLaunchCommand` obtains the command from `resolveSidecarCommand` with `app.isPackaged`, `process.resourcesPath`, and `app.getPath("logs")`, passes the `.venv` lookup of `python-command.ts` as `defaultPython`, and returns the lifecycle's `SidecarCommandResolution` with `windowsHide: true` (already present upstream; kept). The spawner now passes the resolver's `env` to `child_process.spawn`, which is how `QUICKEN_HELPER_LOG_DIR` reaches the packaged child. The working directory is `process.resourcesPath` when packaged, because `app.getAppPath()` points into the application archive there, and the application root in development as before. These two lines are mechanically required to use the resolver output; no other behavior changed.
- `desktop/main/python-command.ts`: `resolveInterpreter` exported (keyword and doc comment only; see `evidence/other/deviation-resolver-module.2026-12-03T12-20.md`).
- `tests/desktop/main/index.test.ts`: the `electron` mock gains `app.getPath` and a configurable `isPackaged` (fake field `isPackaged`); `afterEach` restores replaced properties and removes the injected `process.resourcesPath`; the existing test "registers IPC handlers and starts the lifecycle" (which asserts the spawn arguments) now also asserts the development spawn options (`cwd`, `windowsHide: true`, `shell: false`); the named test "packaged mode spawns the resolved sidecar hidden" is added. The other index tests are unchanged.
- Existing tests that grep for `spawn` or `QUICKEN_HELPER_PYTHON` but do not exercise the main entry (`python-command.test.ts`, the four `sidecar-lifecycle.*.test.ts` files, `support/lifecycle-harness.ts`) are unchanged: they use injected fakes, not the entry.

## Selection

Rule (TypeScript): every file under `tests/desktop/` that imports a changed module: `index.test.ts` (imports the entry), `python-command.test.ts`, `sidecar-command.test.ts`.
