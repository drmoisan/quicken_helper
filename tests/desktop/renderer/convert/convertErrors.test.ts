import {
  describeError,
  describeStatus,
  type ErrorPresentation,
} from "../../../../desktop/renderer/convert/convertErrors";

const NONE = "none";

describe("describeError for a response", () => {
  // Each row: label, error value, submitted output path, expected presentation.
  const cases: readonly [string, unknown, string, ErrorPresentation][] = [
    [
      "-32602 input_path via data.field",
      {
        code: -32602,
        message: "invalid params",
        data: { field: "input_path" },
      },
      "",
      {
        text: "Please select a valid input QIF file.",
        action: "show_input_field_error",
        outcome: "error",
      },
    ],
    [
      "-32602 output_path via data.field",
      {
        code: -32602,
        message: "invalid params",
        data: { field: "output_path" },
      },
      "",
      {
        text: "Please choose an output file.",
        action: "show_output_field_error",
        outcome: "error",
      },
    ],
    [
      "-32602 input_path via data.param",
      {
        code: -32602,
        message: "invalid params",
        data: { param: "input_path" },
      },
      "",
      {
        text: "Please select a valid input QIF file.",
        action: "show_input_field_error",
        outcome: "error",
      },
    ],
    [
      "-32602 other field shows the message",
      { code: -32602, message: "bad date", data: { field: "date_from" } },
      "",
      { text: "bad date", action: NONE, outcome: "error" },
    ],
    [
      "-32602 without data shows the message",
      { code: -32602, message: "invalid params" },
      "",
      { text: "invalid params", action: NONE, outcome: "error" },
    ],
    [
      "-32602 without data or message is generic",
      { code: -32602, message: "" },
      "",
      {
        text: "The conversion could not be started.",
        action: NONE,
        outcome: "error",
      },
    ],
    [
      "-32007 busy",
      { code: -32007, message: "busy" },
      "",
      {
        text: "Another operation is running. Try again when it finishes.",
        action: NONE,
        outcome: "error",
      },
    ],
    [
      "-32002 invalid_state",
      { code: -32002, message: "invalid_state" },
      "",
      { text: "invalid_state", action: NONE, outcome: "error" },
    ],
    [
      "-32002 without message is generic",
      { code: -32002, message: "" },
      "",
      {
        text: "The conversion could not be started.",
        action: NONE,
        outcome: "error",
      },
    ],
    [
      "-32003 reason exists with data.path",
      {
        code: -32003,
        message: "io_error",
        data: { path: "C:\\o.csv", reason: "exists" },
      },
      "other",
      {
        text: "The file already exists: C:\\o.csv. Do you want to overwrite it?",
        action: "confirm_overwrite",
        outcome: "error",
      },
    ],
    [
      "-32003 reason output_exists uses the submitted path",
      { code: -32003, message: "io_error", data: { reason: "output_exists" } },
      "out.csv",
      {
        text: "The file already exists: out.csv. Do you want to overwrite it?",
        action: "confirm_overwrite",
        outcome: "error",
      },
    ],
    [
      "-32003 message output_exists",
      { code: -32003, message: "output_exists" },
      "o.qif",
      {
        text: "The file already exists: o.qif. Do you want to overwrite it?",
        action: "confirm_overwrite",
        outcome: "error",
      },
    ],
    [
      "-32003 other io_error",
      { code: -32003, message: "io_error", data: { reason: "denied" } },
      "",
      { text: "io_error", action: NONE, outcome: "error" },
    ],
    [
      "-32006 cancelled",
      { code: -32006, message: "task_cancelled" },
      "",
      { text: "Conversion cancelled.", action: NONE, outcome: "cancelled" },
    ],
    [
      "-32005 ignored",
      { code: -32005, message: "task_not_found" },
      "",
      { text: "", action: NONE, outcome: "ignored" },
    ],
    [
      "-32700 with a message",
      { code: -32700, message: "parse error" },
      "",
      {
        text: "The conversion could not be started. parse error",
        action: NONE,
        outcome: "error",
      },
    ],
    [
      "-32600 without a message",
      { code: -32600, message: "" },
      "",
      {
        text: "The conversion could not be started.",
        action: NONE,
        outcome: "error",
      },
    ],
    [
      "-32601 with a message",
      { code: -32601, message: "method not found" },
      "",
      {
        text: "The conversion could not be started. method not found",
        action: NONE,
        outcome: "error",
      },
    ],
    [
      "-32603 with a message",
      { code: -32603, message: "internal error" },
      "",
      {
        text: "The conversion could not be started. internal error",
        action: NONE,
        outcome: "error",
      },
    ],
    [
      "unknown code",
      { code: 12345, message: "odd" },
      "",
      {
        text: "The conversion could not be started. odd",
        action: NONE,
        outcome: "error",
      },
    ],
    [
      "code without a message member",
      { code: -32603 },
      "",
      {
        text: "The conversion could not be started.",
        action: NONE,
        outcome: "error",
      },
    ],
  ];

  test.each(cases)("%s", (_label, error, path, expected) => {
    // Arrange / Act
    const presentation = describeError(error, "response", path);

    // Assert
    expect(presentation).toEqual(expected);
  });

  test.each([null, undefined, "text", 42, {}, { code: "x" }])(
    "malformed value %j gives the generic presentation",
    (error) => {
      // Arrange / Act
      const presentation = describeError(error, "response");

      // Assert
      expect(presentation).toEqual({
        text: "The conversion could not be started.",
        action: NONE,
        outcome: "error",
      });
    },
  );
});

describe("describeError for a failed task", () => {
  const cases: readonly [string, unknown, ErrorPresentation][] = [
    [
      "-32003 without step",
      { code: -32003, message: "io_error" },
      { text: "io_error", action: NONE, outcome: "error" },
    ],
    [
      "-32003 with step and detail",
      {
        code: -32003,
        message: "io_error",
        data: { detail: "disk full", step: "write" },
      },
      {
        text: "Conversion failed at step write: disk full",
        action: NONE,
        outcome: "error",
      },
    ],
    [
      "-32004 without step uses detail",
      {
        code: -32004,
        message: "input_parse_error",
        data: { detail: "line 4" },
      },
      { text: "line 4", action: NONE, outcome: "error" },
    ],
    [
      "-32004 with step and no detail",
      {
        code: -32004,
        message: "input_parse_error",
        data: { step: "load" },
      },
      {
        text: "Conversion failed at step load: input_parse_error",
        action: NONE,
        outcome: "error",
      },
    ],
    [
      "-32006 cancelled",
      { code: -32006, message: "task_cancelled" },
      { text: "Conversion cancelled.", action: NONE, outcome: "cancelled" },
    ],
    [
      "-32603 without a message",
      { code: -32603, message: "" },
      { text: "The conversion failed.", action: NONE, outcome: "error" },
    ],
    [
      "unknown code with a message",
      { code: 999, message: "odd" },
      { text: "odd", action: NONE, outcome: "error" },
    ],
  ];

  test.each(cases)("%s", (_label, error, expected) => {
    // Arrange / Act
    const presentation = describeError(error, "finished");

    // Assert
    expect(presentation).toEqual(expected);
  });

  it("gives the generic failure for a malformed error", () => {
    expect(describeError(undefined, "finished")).toEqual({
      text: "The conversion failed.",
      action: NONE,
      outcome: "error",
    });
  });
});

describe("describeStatus", () => {
  it("describes starting, fatal, and ready", () => {
    expect(describeStatus("starting")).toBe(
      "Waiting for the conversion service...",
    );
    expect(describeStatus("fatal")).toBe(
      "The conversion service is not available. Restart the application.",
    );
    expect(describeStatus("ready")).toBeNull();
  });
});
