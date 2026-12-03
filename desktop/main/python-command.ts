import path from "node:path";

import type { SidecarCommandResolution } from "./ports";

/** Arguments that start the sidecar module (epic decision D5). */
export const SIDECAR_ARGS: readonly string[] = ["-m", "quicken_helper.sidecar"];

/** Inputs of resolveSidecarCommand; every host fact is passed in, so it is pure. */
export interface ResolveSidecarCommandInput {
  readonly env: Readonly<Record<string, string | undefined>>;
  /** `process.platform`; `win32` selects Windows paths. */
  readonly platform: string;
  /** The application root, which holds `.venv` and the `quicken_helper` package. */
  readonly appRoot: string;
  /** `app.isPackaged`. */
  readonly isPackaged: boolean;
  /** Whether a file exists at the given path. */
  readonly fileExists: (filePath: string) => boolean;
}

/**
 * Resolve the command that starts the Python sidecar in development.
 *
 * `QUICKEN_HELPER_PYTHON`, when set and not blank, is used verbatim (trimmed). Otherwise
 * the in-project `.venv` interpreter is used when it exists, else `python` on PATH. A
 * packaged application has no development interpreter, so it returns
 * `sidecar_not_packaged`; the packaged command belongs to a later feature (D12).
 *
 * @param input The environment, platform, application root, packaging flag, and file check.
 * @returns The command, arguments, and spawn options, or the resolution error.
 */
export function resolveSidecarCommand(
  input: ResolveSidecarCommandInput,
): SidecarCommandResolution {
  if (input.isPackaged) {
    return {
      ok: false,
      error: "sidecar_not_packaged",
      detail: "The packaged sidecar command is not available in this build.",
    };
  }
  return {
    ok: true,
    command: resolveInterpreter(input),
    args: SIDECAR_ARGS,
    options: { cwd: input.appRoot, windowsHide: true, shell: false },
  };
}

/**
 * Choose the override, the in-project interpreter, or `python`, in that order. Exported
 * so the main entry can pass it as the development default of `sidecar-command.ts`.
 */
export function resolveInterpreter(input: ResolveSidecarCommandInput): string {
  const override = input.env.QUICKEN_HELPER_PYTHON?.trim() ?? "";
  if (override !== "") {
    return override;
  }
  const venvPython =
    input.platform === "win32"
      ? path.win32.join(input.appRoot, ".venv", "Scripts", "python.exe")
      : path.posix.join(input.appRoot, ".venv", "bin", "python");
  return input.fileExists(venvPython) ? venvPython : "python";
}
