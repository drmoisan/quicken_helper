import {
  CHANNEL_GET_STATUS,
  CHANNEL_INVOKE,
  CHANNEL_NOTIFICATION,
  CHANNEL_OPEN_FILE,
  CHANNEL_RETAILER_SYNC,
  CHANNEL_RETAILER_SYNC_STATUS,
  CHANNEL_SAVE_FILE,
  CHANNEL_STATUS,
  isAllowedMethod,
  RENDERER_METHOD_ALLOWLIST,
} from "../../../../desktop/shared/ipc/channels";

describe("ipc channels", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("channel constants equal the spec channel names", () => {
    // Arrange
    const expected = [
      "quicken-helper:invoke",
      "quicken-helper:get-status",
      "quicken-helper:open-file",
      "quicken-helper:save-file",
      "quicken-helper:notification",
      "quicken-helper:status",
      "quicken-helper:retailer-sync",
      "quicken-helper:retailer-sync-status",
    ];

    // Act
    const actual = [
      CHANNEL_INVOKE,
      CHANNEL_GET_STATUS,
      CHANNEL_OPEN_FILE,
      CHANNEL_SAVE_FILE,
      CHANNEL_NOTIFICATION,
      CHANNEL_STATUS,
      CHANNEL_RETAILER_SYNC,
      CHANNEL_RETAILER_SYNC_STATUS,
    ];

    // Assert
    expect(actual).toEqual(expected);
  });

  it("isAllowedMethod accepts every allowlisted method", () => {
    // Arrange
    const methods = [...RENDERER_METHOD_ALLOWLIST];

    // Act
    const results = methods.map((method) => isAllowedMethod(method));

    // Assert
    expect(methods).toHaveLength(38);
    expect(results.every((result) => result)).toBe(true);
  });

  it("isAllowedMethod rejects system methods and unknown names", () => {
    // Arrange
    const candidates: unknown[] = [
      "system.handshake",
      "system.ping",
      "system.shutdown",
      "orders.sync.submit",
      "orders.sync.login_secret",
      "unknown.method",
      42,
    ];

    // Act
    const results = candidates.map((name) => isAllowedMethod(name));

    // Assert
    expect(results).toEqual([false, false, false, false, false, false, false]);
    expect(isAllowedMethod("orders.sync.status")).toBe(true);
  });
});
