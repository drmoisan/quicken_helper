import path from "node:path";

import {
  resolveSidecarCommand,
  type SidecarCommandInput,
} from "../../../desktop/main/sidecar-command";

const RESOURCES = "C:\\Program Files\\Quicken Helper\\resources";
const LOGS = "C:\\Users\\user\\AppData\\Roaming\\Quicken Helper\\logs";
const DEFAULT_PYTHON = "C:\\repo\\.venv\\Scripts\\python.exe";

/** Build an input with exactly the five DPK-9 fields, defaulting to development mode. */
function input(
  overrides: Partial<SidecarCommandInput> = {},
): SidecarCommandInput {
  return {
    isPackaged: false,
    resourcesPath: RESOURCES,
    logDirectory: LOGS,
    env: {},
    defaultPython: DEFAULT_PYTHON,
    ...overrides,
  };
}

describe("resolveSidecarCommand", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("packaged mode runs the frozen sidecar with the log directory set", () => {
    // Arrange
    const packaged = input({ isPackaged: true, env: { PATH: "C:\\Windows" } });

    // Act
    const result = resolveSidecarCommand(packaged);

    // Assert
    expect(result.command).toBe(
      path.win32.join(RESOURCES, "sidecar", "quicken-helper-sidecar.exe"),
    );
    expect(result.command).toBe(
      "C:\\Program Files\\Quicken Helper\\resources\\sidecar\\quicken-helper-sidecar.exe",
    );
    expect(result.args).toEqual([]);
    expect(result.env).toEqual({
      PATH: "C:\\Windows",
      QUICKEN_HELPER_LOG_DIR: LOGS,
    });
  });

  it("packaged mode keeps a QUICKEN_HELPER_LOG_DIR that is already set", () => {
    // Arrange
    const packaged = input({
      isPackaged: true,
      env: { QUICKEN_HELPER_LOG_DIR: "D:\\custom-logs" },
    });

    // Act
    const result = resolveSidecarCommand(packaged);

    // Assert
    expect(result.args).toEqual([]);
    expect(result.env.QUICKEN_HELPER_LOG_DIR).toBe("D:\\custom-logs");
  });

  it("development mode uses QUICKEN_HELPER_PYTHON when it is set", () => {
    // Arrange
    const development = input({
      env: { QUICKEN_HELPER_PYTHON: "C:\\Python313\\python.exe" },
    });

    // Act
    const result = resolveSidecarCommand(development);

    // Assert
    expect(result.command).toBe("C:\\Python313\\python.exe");
    expect(result.args).toEqual(["-m", "quicken_helper.sidecar"]);
  });

  it("development mode uses the default interpreter without QUICKEN_HELPER_PYTHON", () => {
    // Arrange
    const development = input();

    // Act
    const result = resolveSidecarCommand(development);

    // Assert
    expect(result.command).toBe(DEFAULT_PYTHON);
    expect(result.args).toEqual(["-m", "quicken_helper.sidecar"]);
  });

  it("development mode falls back to the default for an empty QUICKEN_HELPER_PYTHON", () => {
    // Arrange
    const empty = input({ env: { QUICKEN_HELPER_PYTHON: "" } });
    const blank = input({ env: { QUICKEN_HELPER_PYTHON: "   " } });

    // Act
    const results = [empty, blank].map(resolveSidecarCommand);

    // Assert
    expect(results.map((result) => result.command)).toEqual([
      DEFAULT_PYTHON,
      DEFAULT_PYTHON,
    ]);
    expect(results.map((result) => result.args)).toEqual([
      ["-m", "quicken_helper.sidecar"],
      ["-m", "quicken_helper.sidecar"],
    ]);
  });

  it("development mode does not add QUICKEN_HELPER_LOG_DIR", () => {
    // Arrange
    const development = input({ env: { PATH: "C:\\Windows" } });

    // Act
    const result = resolveSidecarCommand(development);

    // Assert
    expect(result.env).toEqual({ PATH: "C:\\Windows" });
    expect(Object.keys(result.env)).not.toContain("QUICKEN_HELPER_LOG_DIR");
  });

  it("drops undefined environment entries", () => {
    // Arrange
    const env = { PATH: "C:\\Windows", EMPTY: undefined, OTHER: undefined };

    // Act
    const results = [false, true].map((isPackaged) =>
      resolveSidecarCommand(input({ isPackaged, env })),
    );

    // Assert
    expect(results.map((result) => Object.values(result.env))).toEqual([
      ["C:\\Windows"],
      [LOGS, "C:\\Windows"],
    ]);
    expect(results.map((result) => Object.keys(result.env))).toEqual([
      ["PATH"],
      ["QUICKEN_HELPER_LOG_DIR", "PATH"],
    ]);
  });

  it("does not mutate the input environment", () => {
    // Arrange
    const env: Record<string, string | undefined> = {
      PATH: "C:\\Windows",
      UNSET: undefined,
    };
    const before = { ...env };

    // Act
    const result = resolveSidecarCommand(input({ isPackaged: true, env }));

    // Assert
    expect(env).toEqual(before);
    expect(Object.keys(env)).toEqual(["PATH", "UNSET"]);
    expect(result.env).not.toBe(env);
  });
});
