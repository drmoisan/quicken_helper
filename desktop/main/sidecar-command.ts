import path from "node:path";

/** File name of the frozen sidecar executable inside `resources/sidecar` (D12). */
export const PACKAGED_SIDECAR_EXECUTABLE = "quicken-helper-sidecar.exe";

/** Arguments that start the sidecar module from a Python interpreter (D5). */
const DEVELOPMENT_ARGS: readonly string[] = ["-m", "quicken_helper.sidecar"];

/** Inputs of resolveSidecarCommand; every host fact is passed in, so it is pure. */
export interface SidecarCommandInput {
  /** `app.isPackaged`. */
  readonly isPackaged: boolean;
  /** `process.resourcesPath` of the packaged application. */
  readonly resourcesPath: string;
  /** Log directory for the packaged sidecar, `app.getPath("logs")`. */
  readonly logDirectory: string;
  /** The environment the sidecar inherits. */
  readonly env: Readonly<Record<string, string | undefined>>;
  /** Interpreter used in development when `QUICKEN_HELPER_PYTHON` is not set. */
  readonly defaultPython: string;
}

/** The command, arguments, and environment that start the sidecar. */
export interface SidecarCommand {
  readonly command: string;
  readonly args: string[];
  readonly env: Record<string, string>;
}

/**
 * Resolve the command that starts the sidecar (spec DPK-9).
 *
 * Packaged: the frozen executable `<resourcesPath>/sidecar/quicken-helper-sidecar.exe`
 * with no arguments, and `QUICKEN_HELPER_LOG_DIR` set to `logDirectory` unless the
 * environment already sets it, so the log file is not written inside the bundle folder.
 * Development: `QUICKEN_HELPER_PYTHON` when it is set and not blank (trimmed), otherwise
 * `defaultPython`, with `-m quicken_helper.sidecar`; the log directory is left to the
 * environment. Undefined variables are dropped from the returned environment, and the
 * input environment is not changed. `path.win32` keeps the packaged path identical on
 * every host, because the packaged build targets Windows only.
 *
 * @param input The packaging flag, resources path, log directory, environment, and
 *   development default interpreter.
 * @returns The command, its arguments, and the environment to spawn it with.
 */
export function resolveSidecarCommand(
  input: SidecarCommandInput,
): SidecarCommand {
  const env = definedEntries(input.env);
  if (input.isPackaged) {
    return {
      command: path.win32.join(
        input.resourcesPath,
        "sidecar",
        PACKAGED_SIDECAR_EXECUTABLE,
      ),
      args: [],
      // The inherited entries are spread last, so a QUICKEN_HELPER_LOG_DIR that is
      // already set wins and an operator can redirect the packaged logs.
      env: { QUICKEN_HELPER_LOG_DIR: input.logDirectory, ...env },
    };
  }
  const override = input.env.QUICKEN_HELPER_PYTHON?.trim() ?? "";
  return {
    command: override === "" ? input.defaultPython : override,
    args: [...DEVELOPMENT_ARGS],
    env,
  };
}

/** Copy the entries of `env` whose value is defined. */
function definedEntries(
  env: Readonly<Record<string, string | undefined>>,
): Record<string, string> {
  return Object.fromEntries(
    Object.entries(env).filter(
      (entry): entry is [string, string] => entry[1] !== undefined,
    ),
  );
}
