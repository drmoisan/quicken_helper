import { readdirSync, readFileSync } from "node:fs";

// The retailer modules of the main process and the shared sync modules, read through
// literal repository-relative paths (Jest runs from the repository root).
const SOURCES: readonly [string, string][] = [
  [
    "capture-filter.ts",
    readFileSync("desktop/main/retailers/capture-filter.ts", "utf8"),
  ],
  [
    "debugger-capture.ts",
    readFileSync("desktop/main/retailers/debugger-capture.ts", "utf8"),
  ],
  [
    "login-fill.ts",
    readFileSync("desktop/main/retailers/login-fill.ts", "utf8"),
  ],
  [
    "page-classifier.ts",
    readFileSync("desktop/main/retailers/page-classifier.ts", "utf8"),
  ],
  [
    "retailer-profile.ts",
    readFileSync("desktop/main/retailers/retailer-profile.ts", "utf8"),
  ],
  [
    "retailer-window-options.ts",
    readFileSync("desktop/main/retailers/retailer-window-options.ts", "utf8"),
  ],
  [
    "startup-sync.ts",
    readFileSync("desktop/main/retailers/startup-sync.ts", "utf8"),
  ],
  [
    "submit-queue.ts",
    readFileSync("desktop/main/retailers/submit-queue.ts", "utf8"),
  ],
  [
    "sync-controller.ts",
    readFileSync("desktop/main/retailers/sync-controller.ts", "utf8"),
  ],
  [
    "target-profile.ts",
    readFileSync("desktop/main/retailers/target-profile.ts", "utf8"),
  ],
  [
    "walmart-profile.ts",
    readFileSync("desktop/main/retailers/walmart-profile.ts", "utf8"),
  ],
  [
    "sync-command.ts",
    readFileSync("desktop/shared/retailer-sync/sync-command.ts", "utf8"),
  ],
  [
    "sync-state.ts",
    readFileSync("desktop/shared/retailer-sync/sync-state.ts", "utf8"),
  ],
];

/** Return every import statement of a source text that names the given module. */
function importsOf(source: string, moduleName: string): string[] {
  const pattern = /^import\s[^;]*?from\s+"([^"]+)";/gms;
  return [...source.matchAll(pattern)]
    .filter((match) => match[1] === moduleName)
    .map((match) => match[0]);
}

describe("retailer source scan", () => {
  it("retailer modules import electron as types only", () => {
    // Arrange: the scanned list covers every file of both directories.
    const scanned = SOURCES.map(([name]) => name).sort();
    const present = [
      ...readdirSync("desktop/main/retailers"),
      ...readdirSync("desktop/shared/retailer-sync"),
    ].sort();

    // Act
    const valueImports = SOURCES.flatMap(([file, source]) =>
      importsOf(source, "electron")
        .filter((statement) => !statement.startsWith("import type "))
        .map((statement) => `${file}: ${statement}`),
    );

    // Assert
    expect(scanned).toEqual(present);
    expect(valueImports).toEqual([]);
  });

  it("the scan recognizes a value import and a type import", () => {
    // Arrange
    const source = [
      'import { BrowserWindow } from "electron";',
      'import type { Session } from "electron";',
      'import { x } from "./other";',
    ].join("\n");

    // Act
    const statements = importsOf(source, "electron");

    // Assert
    expect(statements).toEqual([
      'import { BrowserWindow } from "electron";',
      'import type { Session } from "electron";',
    ]);
  });
});
