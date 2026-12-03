import path from "node:path";

import {
  resolveSidecarCommand,
  type ResolveSidecarCommandInput,
} from "../../../desktop/main/python-command";

/** Build an input for a development run on `platform` with no override and no .venv. */
function input(
  overrides: Partial<ResolveSidecarCommandInput> = {},
): ResolveSidecarCommandInput {
  return {
    env: {},
    platform: "linux",
    appRoot: "/repo",
    isPackaged: false,
    fileExists: () => false,
    ...overrides,
  };
}

describe("resolveSidecarCommand", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("uses QUICKEN_HELPER_PYTHON trimmed when set", () => {
    // Arrange
    const fileExists = jest.fn(() => true);

    // Act
    const result = resolveSidecarCommand(
      input({
        env: { QUICKEN_HELPER_PYTHON: "  /opt/py/bin/python3 " },
        fileExists,
      }),
    );

    // Assert
    expect(result).toMatchObject({ ok: true, command: "/opt/py/bin/python3" });
    expect(fileExists).not.toHaveBeenCalled();
  });

  it("treats a blank QUICKEN_HELPER_PYTHON as unset", () => {
    // Arrange
    const env = { QUICKEN_HELPER_PYTHON: "   " };

    // Act
    const result = resolveSidecarCommand(input({ env }));

    // Assert
    expect(result).toMatchObject({ ok: true, command: "python" });
  });

  it("uses the .venv interpreter on win32", () => {
    // Arrange
    const appRoot = "C:\\apps\\quicken";
    const expected = path.win32.join(appRoot, ".venv", "Scripts", "python.exe");
    const fileExists = jest.fn((candidate: string) => candidate === expected);

    // Act
    const result = resolveSidecarCommand(
      input({ platform: "win32", appRoot, fileExists }),
    );

    // Assert
    expect(expected).toBe("C:\\apps\\quicken\\.venv\\Scripts\\python.exe");
    expect(result).toMatchObject({ ok: true, command: expected });
  });

  it("uses the .venv interpreter on linux", () => {
    // Arrange
    const expected = path.posix.join("/repo", ".venv", "bin", "python");
    const fileExists = (candidate: string): boolean => candidate === expected;

    // Act
    const result = resolveSidecarCommand(input({ fileExists }));

    // Assert
    expect(expected).toBe("/repo/.venv/bin/python");
    expect(result).toMatchObject({ ok: true, command: expected });
  });

  it("falls back to python without a .venv interpreter", () => {
    // Arrange
    const fileExists = jest.fn(() => false);

    // Act
    const results = ["win32", "linux"].map((platform) =>
      resolveSidecarCommand(input({ platform, fileExists })),
    );

    // Assert
    expect(results).toEqual([
      expect.objectContaining({ command: "python" }),
      expect.objectContaining({ command: "python" }),
    ]);
    expect(fileExists).toHaveBeenCalledTimes(2);
  });

  it("returns sidecar_not_packaged when packaged", () => {
    // Arrange
    const packaged = input({
      isPackaged: true,
      env: { QUICKEN_HELPER_PYTHON: "python3" },
    });

    // Act
    const result = resolveSidecarCommand(packaged);

    // Assert
    expect(result).toMatchObject({ ok: false, error: "sidecar_not_packaged" });
  });

  it("returns the sidecar arguments and spawn options", () => {
    // Arrange
    const appRoot = "/srv/app";

    // Act
    const result = resolveSidecarCommand(input({ appRoot }));

    // Assert
    expect(result).toEqual({
      ok: true,
      command: "python",
      args: ["-m", "quicken_helper.sidecar"],
      options: { cwd: "/srv/app", windowsHide: true, shell: false },
    });
  });
});
