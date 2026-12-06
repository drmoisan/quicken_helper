import {
  buildProbeParams,
  EMPTY_FORM,
  QDX_DIALOG_OPTIONS,
  QIF_DIALOG_OPTIONS,
  readProbeResult,
  REPORT_DIALOG_OPTIONS,
  summaryLines,
} from "../../../../desktop/renderer/probe/probeParams";
import {
  REPORT_TEXT,
  RESULT_WITH_ARTIFACTS,
  RESULT_WITHOUT_OUTPUT,
} from "./fakeProbeApi";

describe("probe dialog options", () => {
  it("name the qdx, qif, and txt filters", () => {
    // Arrange / Act
    const extensions = [
      QDX_DIALOG_OPTIONS,
      QIF_DIALOG_OPTIONS,
      REPORT_DIALOG_OPTIONS,
    ].map((options) => options.filters.flatMap((filter) => filter.extensions));

    // Assert
    expect(extensions).toEqual([["qdx"], ["qif"], ["txt"]]);
  });
});

describe("buildProbeParams", () => {
  it("sends the three typed paths", () => {
    // Arrange
    const form = {
      qdxPath: " C:\\data\\in.qdx ",
      dataModelPath: "C:\\data\\model.qif",
      outPath: "C:\\out\\report.txt",
    };

    // Act
    const params = buildProbeParams(form);

    // Assert
    expect(params).toEqual({
      qdx_path: "C:\\data\\in.qdx",
      data_model_path: "C:\\data\\model.qif",
      out_path: "C:\\out\\report.txt",
    });
  });

  it("omits a blank data-model or output field", () => {
    // Arrange
    const form = { ...EMPTY_FORM, qdxPath: "in.qdx", outPath: "   " };

    // Act
    const params = buildProbeParams(form);

    // Assert
    expect(params).toEqual({ qdx_path: "in.qdx" });
    expect(Object.keys(params)).toEqual(["qdx_path"]);
  });
});

describe("readProbeResult", () => {
  it("returns a well-formed result with its members unchanged", () => {
    // Arrange / Act
    const withOutput = readProbeResult({ ...RESULT_WITH_ARTIFACTS });
    const withoutOutput = readProbeResult({ ...RESULT_WITHOUT_OUTPUT });

    // Assert
    expect(withOutput).toEqual(RESULT_WITH_ARTIFACTS);
    expect(withoutOutput).toEqual(RESULT_WITHOUT_OUTPUT);
  });

  it.each([
    ["a value that is not an object", "report"],
    ["null", null],
    ["a report text that is not a string", { report_text: 1 }],
    ["a report path that is a number", { report_path: 1 }],
    ["a missing artifacts directory", { artifacts_dir: undefined }],
    ["artifacts that are not an array", { artifacts: "a.bin" }],
    ["an artifact that is not a string", { artifacts: ["a.bin", 2] }],
  ])("returns null for %s", (_label, change) => {
    // Arrange
    const result: unknown =
      typeof change === "object" && change !== null
        ? { ...RESULT_WITH_ARTIFACTS, ...change }
        : change;

    // Act
    const parsed = readProbeResult(result);

    // Assert
    expect(parsed).toBeNull();
  });
});

describe("summaryLines", () => {
  it("returns the report, directory, and saved lines when artifacts were written", () => {
    // Arrange / Act
    const lines = summaryLines(RESULT_WITH_ARTIFACTS);

    // Assert
    expect(lines).toEqual([
      "Wrote report: C:\\out\\report.txt",
      "Artifacts dir: C:\\out",
      "Saved 2 artifact(s).",
    ]);
  });

  it("omits the saved line when no artifact was written", () => {
    // Arrange
    const result = { ...RESULT_WITH_ARTIFACTS, artifacts: [] };

    // Act
    const lines = summaryLines(result);

    // Assert
    expect(lines).toEqual([
      "Wrote report: C:\\out\\report.txt",
      "Artifacts dir: C:\\out",
    ]);
  });

  it.each([
    ["no output path", RESULT_WITHOUT_OUTPUT],
    [
      "no artifacts directory",
      { ...RESULT_WITH_ARTIFACTS, artifacts_dir: null },
    ],
  ])("returns no line for a result with %s", (_label, result) => {
    // Arrange / Act
    const lines = summaryLines(result);

    // Assert
    expect(lines).toEqual([]);
    expect(result.report_text).toBe(REPORT_TEXT);
  });
});
