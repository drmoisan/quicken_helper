import { readdirSync, readFileSync } from "node:fs";
import { builtinModules } from "node:module";

/** Every Node built-in module name, with and without the `node:` prefix. */
const builtinNames: ReadonlySet<string> = new Set(
  builtinModules.flatMap((name) => {
    const bare = name.replace(/^node:/, "");
    return [bare, `node:${bare}`];
  }),
);

/** The kinds of forbidden token the scanner reports. */
type FindingKind =
  "window" | "indexOf" | "findIndex" | "import" | "Number" | "parseFloat";

/** One forbidden token found in a source text. */
interface Finding {
  readonly kind: FindingKind;
  readonly text: string;
}

/** Whether a module specifier names Electron or a Node built-in module. */
function isForbiddenModule(specifier: string): boolean {
  return (
    specifier === "electron" ||
    specifier.startsWith("electron/") ||
    builtinNames.has(specifier)
  );
}

/**
 * Report every forbidden token of `source`: a `window` reference, an `indexOf` or
 * `findIndex` call, an import or require of Electron or a Node built-in module, and a
 * `Number(` or `parseFloat` use, which would parse a money amount (SB28).
 *
 * @param source The source text.
 * @returns The findings in order of kind, then position.
 */
function scanSource(source: string): Finding[] {
  const tokens = (pattern: RegExp, kind: FindingKind): Finding[] =>
    Array.from(source.matchAll(pattern), (match) => ({ kind, text: match[0] }));
  const specifiers = Array.from(
    source.matchAll(/(?:\bfrom|\bimport|\brequire\s*\()\s*"([^"]+)"/g),
    (match) => match[1] ?? "",
  );
  return [
    ...tokens(/\bwindow\b/g, "window"),
    ...tokens(/\bindexOf\s*\(/g, "indexOf"),
    ...tokens(/\bfindIndex\s*\(/g, "findIndex"),
    ...specifiers
      .filter(isForbiddenModule)
      .map((specifier): Finding => ({ kind: "import", text: specifier })),
    ...tokens(/\bNumber\s*\(/g, "Number"),
    ...tokens(/\bparseFloat\b/g, "parseFloat"),
  ];
}

/**
 * Read every review view source as `[file name, text]`. Each path is a literal relative
 * to the repository root, which is the Jest working directory, so no fs call takes a
 * computed path; `lists every review source` keeps this list equal to the directory.
 */
function readReviewSources(): [string, string][] {
  return [
    [
      "CategoryEditor.tsx",
      readFileSync("desktop/renderer/review/CategoryEditor.tsx", "utf8"),
    ],
    [
      "ReviewRow.tsx",
      readFileSync("desktop/renderer/review/ReviewRow.tsx", "utf8"),
    ],
    [
      "ReviewView.tsx",
      readFileSync("desktop/renderer/review/ReviewView.tsx", "utf8"),
    ],
    [
      "TagEditor.tsx",
      readFileSync("desktop/renderer/review/TagEditor.tsx", "utf8"),
    ],
    [
      "reviewFormat.ts",
      readFileSync("desktop/renderer/review/reviewFormat.ts", "utf8"),
    ],
    [
      "reviewReducer.ts",
      readFileSync("desktop/renderer/review/reviewReducer.ts", "utf8"),
    ],
  ];
}

/** The findings of `kinds` across every review source, as `<file>: <text>`. */
function findingsOfKind(...kinds: readonly FindingKind[]): string[] {
  return readReviewSources().flatMap(([name, source]) =>
    scanSource(source)
      .filter((finding) => kinds.includes(finding.kind))
      .map((finding) => `${name}: ${finding.text}`),
  );
}

describe("Review source scan", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("lists every review source", () => {
    // Arrange: the scanned list must name every .ts and .tsx file of the directory.
    const present = readdirSync("desktop/renderer/review").filter((name) =>
      /\.tsx?$/.test(name),
    );

    // Act
    const listed = readReviewSources().map(([name]) => name);

    // Assert
    expect([...listed].sort()).toEqual([...present].sort());
    expect(listed).toHaveLength(6);
  });

  it("contains no window reference", () => {
    // Arrange
    const kind: FindingKind = "window";

    // Act
    const findings = findingsOfKind(kind);

    // Assert
    expect(findings).toEqual([]);
  });

  it("contains no indexOf or findIndex call", () => {
    // Arrange
    const kinds: FindingKind[] = ["indexOf", "findIndex"];

    // Act
    const findings = findingsOfKind(...kinds);

    // Assert
    expect(findings).toEqual([]);
  });

  it("imports nothing from electron or a Node built-in", () => {
    // Arrange
    const kind: FindingKind = "import";

    // Act
    const findings = findingsOfKind(kind);

    // Assert
    expect(findings).toEqual([]);
  });

  it("parses no amount with Number or parseFloat", () => {
    // Arrange
    const kinds: FindingKind[] = ["Number", "parseFloat"];

    // Act
    const findings = findingsOfKind(...kinds);

    // Assert
    expect(findings).toEqual([]);
  });

  it("scanner reports each forbidden token in an in-memory sample", () => {
    // Arrange
    const sample = [
      'import { ipcRenderer } from "electron";',
      'import path from "node:path";',
      'const os = require("os");',
      'import { useState } from "react";',
      "const width = window.innerWidth;",
      "const at = rows.indexOf(row);",
      "const found = rows.findIndex((row) => row.position === 1);",
      "const cents = Number(split.amount);",
      "const total = parseFloat(row.amount);",
      "const label = splitNumber(row);",
    ].join("\n");

    // Act
    const findings = scanSource(sample);

    // Assert
    expect(findings).toEqual([
      { kind: "window", text: "window" },
      { kind: "indexOf", text: "indexOf(" },
      { kind: "findIndex", text: "findIndex(" },
      { kind: "import", text: "electron" },
      { kind: "import", text: "node:path" },
      { kind: "import", text: "os" },
      { kind: "Number", text: "Number(" },
      { kind: "parseFloat", text: "parseFloat" },
    ]);
  });
});
