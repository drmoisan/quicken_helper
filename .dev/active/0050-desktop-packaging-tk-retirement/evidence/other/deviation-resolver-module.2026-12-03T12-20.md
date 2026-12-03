# Deviation: Resolver Module

Timestamp: 2026-12-03T12-20
Command: read of desktop/main/python-command.ts, desktop/main/index.ts, desktop/main/ports.ts, tests/desktop/main/python-command.test.ts
EXIT_CODE: 0
Output Summary: The shell child already exports a development resolver, `resolveSidecarCommand` in `desktop/main/python-command.ts` (returns the lifecycle's `SidecarCommandResolution`, answers `sidecar_not_packaged` when packaged, and chooses `QUICKEN_HELPER_PYTHON`, the in-project `.venv` interpreter, or `python`). The [P2-T1] branch "extend that module to this contract instead" conflicts with AC-14 and with the [P2-T1], [P2-T2], and [P3-T3] acceptance, which name `desktop/main/sidecar-command.ts`, `tests/desktop/main/sidecar-command.test.ts`, a per-file threshold for `desktop/main/sidecar-command.ts`, and an import of `resolveSidecarCommand` from the `sidecar-command` module. The new module is therefore created with the exact DPK-9 contract, and the existing module is kept as the source of the development default interpreter.

## Disposition

- `desktop/main/sidecar-command.ts`: new pure module, DPK-9 signature (`isPackaged`, `resourcesPath`, `logDirectory`, `env`, `defaultPython` to `{ command, args, env }`), no Electron import. Path recorded here as required by [P2-T1].
- `desktop/main/python-command.ts`: the shell child's resolver. In [P2-T2] its private interpreter choice `resolveInterpreter` is exported (one keyword, no logic change; DPK-9 permits extending the shell resolver) so the main entry can pass the `.venv` lookup as `defaultPython`. Its existing tests in `tests/desktop/main/python-command.test.ts` are unchanged and still cover it.
- Refinement: DPK-9 states that the development command is `QUICKEN_HELPER_PYTHON` "when non-empty". The new module trims the value and treats a blank (whitespace-only) value as unset, matching the established behavior of `python-command.ts` (`treats a blank QUICKEN_HELPER_PYTHON as unset`). An empty string falls back to `defaultPython`, as DPK-9 requires.
