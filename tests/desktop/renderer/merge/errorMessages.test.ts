import {
  describeError,
  describeTaskError,
  errorMessageText,
  type DescribeErrorOptions,
  type DescribedError,
} from "../../../../desktop/renderer/merge/errorMessages";

describe("describeError", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it.each([-32700, -32600, -32601, -32603])(
    "code %i gives the internal error text",
    (code) => {
      // Arrange
      const message = "bad frame";

      // Act
      const described = describeError(code, message);

      // Assert
      expect(described).toEqual({
        severity: "error",
        text: `Internal error (code ${String(code)}): bad frame`,
      });
    },
  );

  const cases: [string, number, DescribeErrorOptions, DescribedError | null][] =
    [
      ["-32602 invalid params", -32602, {}, { severity: "error", text: "msg" }],
      [
        "-32001 protocol mismatch",
        -32001,
        {},
        {
          severity: "fatal",
          text: "Protocol version mismatch: msg. Every action is disabled.",
        },
      ],
      [
        "-32002 transaction scope",
        -32002,
        { scope: "transactions" },
        { severity: "error", text: "No session loaded. Click 'Load' first." },
      ],
      [
        "-32002 default scope",
        -32002,
        {},
        { severity: "error", text: "No session loaded. Click 'Load' first." },
      ],
      [
        "-32002 category scope",
        -32002,
        { scope: "categories" },
        { severity: "error", text: "Run transaction matching first." },
      ],
      ["-32003 io error", -32003, {}, { severity: "error", text: "msg" }],
      ["-32004 parse error", -32004, {}, { severity: "error", text: "msg" }],
      ["-32005 on cancel", -32005, { cancelling: true }, null],
      [
        "-32005 otherwise",
        -32005,
        { cancelling: false },
        { severity: "error", text: "msg" },
      ],
      [
        "-32006 cancelled",
        -32006,
        {},
        { severity: "info", text: "Cancelled." },
      ],
      [
        "-32007 busy",
        -32007,
        {},
        { severity: "warning", text: "Another operation is running." },
      ],
      [
        "unknown code",
        -1,
        {},
        { severity: "error", text: "Error (code -1): msg" },
      ],
    ];

  it.each(cases)("%s", (_name, code, options, expected) => {
    // Arrange
    const message = "msg";

    // Act
    const described = describeError(code, message, options);

    // Assert
    expect(described).toEqual(expected);
  });

  it("errorMessageText appends a string data.detail", () => {
    // Arrange
    const error = {
      code: -32003,
      message: "io_error",
      data: { detail: "No such file" },
    };

    // Act
    const text = errorMessageText(error);

    // Assert
    expect(text).toBe("io_error: No such file");
  });

  it.each([
    ["no data", undefined],
    ["non-object data", "text"],
    ["non-string detail", { detail: 3 }],
  ])("errorMessageText keeps the message with %s", (_name, data) => {
    // Arrange
    const error = { code: -32003, message: "io_error", data };

    // Act
    const text = errorMessageText(error);

    // Assert
    expect(text).toBe("io_error");
  });

  it("describeTaskError describes the code with the detail text", () => {
    // Arrange
    const error = {
      code: -32004,
      message: "input_parse_error",
      data: { detail: "bad date" },
    };

    // Act
    const described = describeTaskError(error);

    // Assert
    expect(described).toEqual({
      severity: "error",
      text: "input_parse_error: bad date",
    });
  });
});
