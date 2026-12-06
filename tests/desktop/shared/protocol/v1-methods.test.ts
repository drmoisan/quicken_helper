import {
  ERROR_MESSAGES,
  ErrorCode,
  isMethodName,
  METHOD_NAMES,
  PROTOCOL_VERSION,
} from "../../../../desktop/shared/protocol/v1-methods";

describe("v1-methods", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("PROTOCOL_VERSION is 1.0", () => {
    // Arrange
    const expected = "1.0";

    // Act
    const actual = PROTOCOL_VERSION;

    // Assert
    expect(actual).toBe(expected);
  });

  it("D4 error code constants equal the spec values", () => {
    // Arrange
    const expected = {
      parseError: -32700,
      invalidRequest: -32600,
      methodNotFound: -32601,
      invalidParams: -32602,
      internalError: -32603,
      protocolVersionMismatch: -32001,
      invalidState: -32002,
      ioError: -32003,
      inputParseError: -32004,
      taskNotFound: -32005,
      taskCancelled: -32006,
      busy: -32007,
    };

    // Act
    const actual = { ...ErrorCode };

    // Assert
    expect(actual).toEqual(expected);
  });

  it("ERROR_MESSAGES holds the errors.schema.json message of every code", () => {
    // Arrange
    const codes = Object.values(ErrorCode);

    // Act
    const messages = codes.map((code) => ERROR_MESSAGES.get(code));

    // Assert
    expect(messages).toEqual([
      "parse error",
      "invalid request",
      "method not found",
      "invalid params",
      "internal error",
      "protocol_version_mismatch",
      "invalid_state",
      "io_error",
      "input_parse_error",
      "task_not_found",
      "task_cancelled",
      "busy",
    ]);
  });

  it("METHOD_NAMES lists the fifty-seven v1 methods", () => {
    // Arrange
    const expectedCount = 57;

    // Act
    const names = [...METHOD_NAMES];

    // Assert
    expect(names).toHaveLength(expectedCount);
    expect(names).toContain("system.handshake");
    expect(names).toContain("task.cancel");
    expect(names).toEqual(
      expect.arrayContaining([
        "orders.amazon.import",
        "orders.receipts.import",
        "orders.sync.clear_login",
        "orders.sync.login_secret",
        "orders.sync.set_login",
        "orders.sync.status",
        "orders.sync.submit",
      ]),
    );
  });

  it("isMethodName rejects unknown and inherited names", () => {
    // Arrange
    const candidates = [
      "convert.run",
      "unknown.method",
      "toString",
      "__proto__",
    ];

    // Act
    const results = candidates.map((name) => isMethodName(name));

    // Assert
    expect(results).toEqual([true, false, false, false]);
  });
});
