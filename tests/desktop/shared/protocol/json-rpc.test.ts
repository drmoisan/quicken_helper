import {
  isJsonObject,
  isNotification,
  isResponse,
} from "../../../../desktop/shared/protocol/json-rpc";

describe("json-rpc guards", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("isResponse accepts success and failure and rejects a notification", () => {
    // Arrange
    const success = { jsonrpc: "2.0", id: 1, result: { status: "ok" } };
    const failure = {
      jsonrpc: "2.0",
      id: null,
      error: { code: -32700, message: "parse error" },
    };
    const notification = {
      jsonrpc: "2.0",
      method: "task.progress",
      params: {},
    };

    // Act
    const results = [
      isResponse(success),
      isResponse(failure),
      isResponse(notification),
    ];

    // Assert
    expect(results).toEqual([true, true, false]);
  });

  it("isResponse rejects malformed responses", () => {
    // Arrange
    const candidates: unknown[] = [
      null,
      [],
      "text",
      { jsonrpc: "1.0", id: 1, result: {} },
      { jsonrpc: "2.0", id: true, result: {} },
      { jsonrpc: "2.0", id: "a" },
      { jsonrpc: "2.0", id: 2, error: { code: "x", message: "m" } },
      { jsonrpc: "2.0", id: 2, error: { code: 1 } },
    ];

    // Act
    const results = candidates.map((candidate) => isResponse(candidate));

    // Assert
    expect(results.every((result) => !result)).toBe(true);
  });

  it("isNotification accepts a notification and rejects a response", () => {
    // Arrange
    const notification = {
      jsonrpc: "2.0",
      method: "task.finished",
      params: {},
    };
    const response = { jsonrpc: "2.0", id: 4, result: {} };
    const noMethod = { jsonrpc: "2.0", params: {} };
    const wrongVersion = {
      jsonrpc: "1.0",
      method: "task.progress",
      params: {},
    };

    // Act
    const results = [
      isNotification(notification),
      isNotification(response),
      isNotification(noMethod),
      isNotification(wrongVersion),
      isNotification(7),
    ];

    // Assert
    expect(results).toEqual([true, false, false, false, false]);
  });

  it("isJsonObject accepts objects only", () => {
    // Arrange
    const candidates: unknown[] = [{}, [], null, "s", 1];

    // Act
    const results = candidates.map((candidate) => isJsonObject(candidate));

    // Assert
    expect(results).toEqual([true, false, false, false, false]);
  });
});
