import { readFileSync } from "node:fs";
import path from "node:path";

import { isJsonObject } from "../../../desktop/shared/protocol/json-rpc";

/** Read the root package.json as a JSON object. */
function readPackageManifest(): Record<string, unknown> {
  const manifestPath = path.resolve(__dirname, "../../../package.json");
  // eslint-disable-next-line security/detect-non-literal-fs-filename -- the path is the committed root package.json resolved from this test file.
  const parsed: unknown = JSON.parse(readFileSync(manifestPath, "utf8"));
  if (!isJsonObject(parsed)) {
    throw new Error("package.json is not a JSON object.");
  }
  return parsed;
}

/** Return the named object member of `manifest`, or an empty object. */
function objectMember(
  manifest: Record<string, unknown>,
  name: "scripts" | "devDependencies",
): Record<string, unknown> {
  const value =
    name === "scripts" ? manifest.scripts : manifest.devDependencies;
  return isJsonObject(value) ? value : {};
}

describe("package desktop entry", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("package main is dist/desktop/main.cjs", () => {
    // Arrange
    const manifest = readPackageManifest();

    // Act
    const main = manifest.main;

    // Assert
    expect(main).toBe("dist/desktop/main.cjs");
  });

  it("defines build:desktop and desktop:start", () => {
    // Arrange
    const scripts = objectMember(readPackageManifest(), "scripts");

    // Act
    const buildDesktop = scripts["build:desktop"];
    const desktopStart = scripts["desktop:start"];

    // Assert
    expect(buildDesktop).toEqual(
      expect.stringContaining("vite build -c vite.desktop.config.ts"),
    );
    expect(buildDesktop).toEqual(
      expect.stringMatching(/^npm run build:renderer && /),
    );
    expect(desktopStart).toBe("npm run build:desktop && electron .");
  });

  it("package:sidecar collects the categories package data", () => {
    // Arrange
    const scripts = objectMember(readPackageManifest(), "scripts");

    // Act
    const packageSidecar = scripts["package:sidecar"];

    // Assert
    expect(packageSidecar).toEqual(
      expect.stringContaining(
        "--collect-data quicken_helper.categories quicken_helper/sidecar/__main__.py",
      ),
    );
  });

  it("electron devDependency uses a caret range", () => {
    // Arrange
    const devDependencies = objectMember(
      readPackageManifest(),
      "devDependencies",
    );

    // Act
    const electronRange = devDependencies.electron;

    // Assert
    expect(electronRange).toEqual(expect.stringMatching(/^\^\d+\.\d+\.\d+$/));
  });
});
