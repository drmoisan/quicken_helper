import {
  buildConvertParams,
  deriveOutputPath,
  INPUT_DIALOG_OPTIONS,
  INPUT_PATH_MESSAGE,
  OUTPUT_PATH_MESSAGE,
  outputDialogOptions,
  parseChoice,
  parsePayeeFilters,
  validateForm,
} from "../../../../desktop/renderer/convert/convertParams";
import {
  DEFAULT_FORM,
  type ConvertForm,
  type OutputFormat,
} from "../../../../desktop/renderer/convert/convertTypes";

function form(overrides: Partial<ConvertForm>): ConvertForm {
  return { ...DEFAULT_FORM, ...overrides };
}

describe("file dialog options", () => {
  it("matches the Tk input Browse button", () => {
    expect(INPUT_DIALOG_OPTIONS.title).toBe("Select input file");
    expect(INPUT_DIALOG_OPTIONS.filters.map((filter) => filter.name)).toEqual([
      "QIF / QFX files",
      "QIF files",
      "QFX/OFX files",
      "All files",
    ]);
    expect(INPUT_DIALOG_OPTIONS.filters[0]?.extensions).toEqual([
      "qif",
      "qfx",
      "ofx",
    ]);
  });

  it("selects the QIF output dialog for format qif", () => {
    const options = outputDialogOptions("qif");
    expect(options.title).toBe("Select output file");
    expect(options.defaultExtension).toBe(".qif");
    expect(options.filters.map((filter) => filter.name)).toEqual([
      "QIF files",
      "All files",
    ]);
  });

  it("selects the CSV output dialog for format csv", () => {
    const options = outputDialogOptions("csv");
    expect(options.defaultExtension).toBe(".csv");
    expect(options.filters.map((filter) => filter.name)).toEqual([
      "CSV files",
      "All files",
    ]);
  });
});

describe("parseChoice", () => {
  it("returns the matching member", () => {
    expect(parseChoice(["a", "b"], "b")).toBe("b");
  });

  it("falls back to the first member for an unknown value", () => {
    expect(parseChoice(["a", "b"], "z")).toBe("a");
  });
});

describe("deriveOutputPath", () => {
  // Each row: input path, output path, format, expected output path.
  const cases: readonly [string, string, OutputFormat, string][] = [
    ["", "", "csv", ""],
    ["   ", "  ", "qif", "  "],
    ["C:\\data\\in.qif", "", "csv", "C:\\data\\in.csv"],
    ["C:\\data\\in.qif", "", "qif", "C:\\data\\in.qif"],
    ["/data/in.QFX", "  ", "qif", "/data/in.qif"],
    ["/data/in", "", "csv", "/data/in.csv"],
    ["/data.v1/in", "", "csv", "/data.v1/in.csv"],
    ["C:\\dot.dir\\in", "", "qif", "C:\\dot.dir\\in.qif"],
    ["/data/.qif", "", "csv", "/data/.qif.csv"],
    ["/data/", "", "csv", "/data/.csv"],
    ["in.qif", "out.csv", "qif", "out.qif"],
    ["in.qif", "out.QIF", "csv", "out.csv"],
    ["in.qif", "out.Csv", "qif", "out.qif"],
    ["in.qif", "out", "csv", "out.csv"],
    ["in.qif", "out.txt", "csv", "out.txt"],
    ["in.qif", "out.txt ", "qif", "out.txt "],
    ["in.qif", "C:\\a.b\\out", "qif", "C:\\a.b\\out.qif"],
    ["in.qif", "/a.csv/out", "csv", "/a.csv/out.csv"],
    ["in.qif", "/a/.qif", "csv", "/a/.qif.csv"],
    ["in.qif", "  out.csv  ", "qif", "out.qif"],
  ];

  test.each(cases)(
    "input %j output %j format %s gives %j",
    (inputPath, outputPath, format, expected) => {
      // Arrange / Act
      const actual = deriveOutputPath(inputPath, outputPath, format);

      // Assert
      expect(actual).toBe(expected);
    },
  );
});

describe("parsePayeeFilters", () => {
  const cases: readonly [string, string[]][] = [
    ["", []],
    ["   \n  ", []],
    ["a,b", ["a", "b"]],
    ["a\nb", ["a", "b"]],
    ["a, b\nc ,d", ["a", "b", "c", "d"]],
    [" a ,, \n , b\r\nc\rd", ["a", "b", "c", "d"]],
    [" , ,", []],
  ];

  test.each(cases)("text %j gives %j", (text, expected) => {
    // Arrange / Act
    const filters = parsePayeeFilters(text);

    // Assert
    expect(filters).toEqual(expected);
  });
});

describe("validateForm", () => {
  it("rejects an empty input path first", () => {
    // Arrange
    const value = form({ inputPath: "", outputPath: "" });

    // Act
    const result = validateForm(value);

    // Assert
    expect(result).toEqual({
      field: "input_path",
      message: INPUT_PATH_MESSAGE,
    });
    expect(INPUT_PATH_MESSAGE).toBe("Please select a valid input QIF file.");
  });

  it("rejects a whitespace input path", () => {
    expect(
      validateForm(form({ inputPath: "  ", outputPath: "o" }))?.field,
    ).toBe("input_path");
  });

  it("rejects an empty or whitespace output path", () => {
    // Arrange
    const empty = form({ inputPath: "i.qif", outputPath: "" });
    const blank = form({ inputPath: "i.qif", outputPath: "  " });

    // Act / Assert
    expect(validateForm(empty)).toEqual({
      field: "output_path",
      message: OUTPUT_PATH_MESSAGE,
    });
    expect(validateForm(blank)?.message).toBe("Please choose an output file.");
  });

  it("accepts a form with both paths", () => {
    expect(validateForm(form({ inputPath: "i", outputPath: "o" }))).toBeNull();
  });
});

describe("buildConvertParams", () => {
  it("trims paths, omits encoding, and sends payees as an array", () => {
    // Arrange
    const value = form({
      inputPath: " in.qif ",
      outputPath: " out.csv ",
      payeeText: "a, b",
      dateFrom: " 2020-01-01 ",
      dateTo: "2020-12-31",
    });

    // Act
    const params = buildConvertParams(value);

    // Assert
    expect(params).toEqual({
      input_path: "in.qif",
      output_path: "out.csv",
      output_format: "csv",
      csv_profile: "default",
      explode_splits: false,
      date_from: "2020-01-01",
      date_to: "2020-12-31",
      payee_queries: ["a", "b"],
      payee_match_mode: "contains",
      payee_case_sensitive: false,
      payee_combine: "any",
    });
    expect(params).not.toHaveProperty("encoding");
    expect(params).not.toHaveProperty("overwrite");
  });

  it("omits blank dates", () => {
    const params = buildConvertParams(
      form({ inputPath: "i", outputPath: "o" }),
    );
    expect(params).not.toHaveProperty("date_from");
    expect(params).not.toHaveProperty("date_to");
  });

  it("sends overwrite true only for a dialog-chosen output", () => {
    // Arrange
    const chosen = form({
      inputPath: "i",
      outputPath: "o",
      outputFromDialog: true,
    });
    const typed = form({ inputPath: "i", outputPath: "o" });

    // Act / Assert
    expect(buildConvertParams(chosen).overwrite).toBe(true);
    expect(buildConvertParams(typed).overwrite).toBeUndefined();
  });

  it("sends overwrite true when a confirmation is passed", () => {
    expect(buildConvertParams(form({}), true).overwrite).toBe(true);
  });

  it("builds a complete request for format QIF", () => {
    // Arrange
    const value = form({
      inputPath: "i",
      outputPath: "o.qif",
      outputFormat: "qif",
    });

    // Act
    const params = buildConvertParams(value);

    // Assert
    expect(params.output_format).toBe("qif");
    expect(params.csv_profile).toBe("default");
    expect(params.explode_splits).toBe(false);
    expect(params.payee_queries).toEqual([]);
  });
});
