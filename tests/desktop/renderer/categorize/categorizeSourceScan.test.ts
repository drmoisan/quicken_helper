import { readdirSync, readFileSync } from "node:fs";

/** The kinds of forbidden token the scanner reports. */
type FindingKind = "Number" | "parseFloat" | "parseInt" | "arithmetic";

/** One forbidden token found in a source text. */
interface Finding {
  readonly kind: FindingKind;
  readonly text: string;
}

/**
 * Report every token of `source` that could turn a cost string into a binary number: a
 * `Number(` call, a `parseFloat` or `parseInt` reference, and an arithmetic operator
 * applied to a `.cost` member on either side.
 *
 * @param source The source text.
 * @returns The findings in order of kind, then position.
 */
function scanSource(source: string): Finding[] {
  const tokens = (pattern: RegExp, kind: FindingKind): Finding[] =>
    Array.from(source.matchAll(pattern), (match) => ({ kind, text: match[0] }));
  return [
    ...tokens(/\bNumber\s*\(/g, "Number"),
    ...tokens(/\bparseFloat\b/g, "parseFloat"),
    ...tokens(/\bparseInt\b/g, "parseInt"),
    ...tokens(/\.cost\b\s*[-+*/%]/g, "arithmetic"),
    ...tokens(/[-+*/%]\s*[\w.]*\.cost\b/g, "arithmetic"),
  ];
}

/**
 * Read every Categorize view source as `[file name, text]`. Each path is a literal relative
 * to the repository root, which is the Jest working directory, so no fs call takes a
 * computed path; the first test keeps this list equal to the directory.
 */
function readCategorizeSources(): [string, string][] {
  return [
    [
      "CategorizeView.tsx",
      readFileSync("desktop/renderer/categorize/CategorizeView.tsx", "utf8"),
    ],
    [
      "CostSummary.tsx",
      readFileSync("desktop/renderer/categorize/CostSummary.tsx", "utf8"),
    ],
    [
      "LearnedRulesList.tsx",
      readFileSync("desktop/renderer/categorize/LearnedRulesList.tsx", "utf8"),
    ],
    [
      "categorizeApi.ts",
      readFileSync("desktop/renderer/categorize/categorizeApi.ts", "utf8"),
    ],
  ];
}

describe("Categorize source scan", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("lists every Categorize source", () => {
    // Arrange
    const present = readdirSync("desktop/renderer/categorize").filter((name) =>
      /\.tsx?$/.test(name),
    );

    // Act
    const listed = readCategorizeSources().map(([name]) => name);

    // Assert
    expect([...listed].sort()).toEqual([...present].sort());
    expect(listed).toHaveLength(4);
  });

  it("converts no cost value to a number and applies no arithmetic to one", () => {
    // Arrange
    const sources = readCategorizeSources();

    // Act
    const findings = sources.flatMap(([name, source]) =>
      scanSource(source).map(
        (finding) => `${name}: ${finding.kind} ${finding.text}`,
      ),
    );

    // Assert
    expect(findings).toEqual([]);
  });

  it("scanner reports each forbidden token in an in-memory sample", () => {
    // Arrange
    const sample = [
      "const a = Number(run.cost);",
      "const b = parseFloat(text);",
      "const c = parseInt(text, 10);",
      "const d = run.cost * 2;",
      "const e = base + summary.total.cost;",
      "const f = +run.cost;",
      'const id = "categorize-cost-heading";',
      "const g = costText(run.cost);",
    ].join("\n");

    // Act
    const findings = scanSource(sample);

    // Assert
    expect(findings).toEqual([
      { kind: "Number", text: "Number(" },
      { kind: "parseFloat", text: "parseFloat" },
      { kind: "parseInt", text: "parseInt" },
      { kind: "arithmetic", text: ".cost *" },
      { kind: "arithmetic", text: "+ summary.total.cost" },
      { kind: "arithmetic", text: "+run.cost" },
    ]);
  });
});
