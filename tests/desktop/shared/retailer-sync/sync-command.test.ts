import {
  isRetailerSyncCommand,
  isRetailerSyncStatus,
  RETAILERS,
  SYNC_ACTIONS,
} from "../../../../desktop/shared/retailer-sync/sync-command";

describe("sync-command guards", () => {
  it("command guard accepts the literal sets only", () => {
    // Arrange: every valid pair, then each kind of invalid payload.
    const valid = SYNC_ACTIONS.flatMap((action) =>
      RETAILERS.map((retailer) => ({ action, retailer })),
    );
    const invalid: unknown[] = [
      { action: "delete", retailer: "target" },
      { action: "start", retailer: "example-retailer" },
      { action: "start" },
      { retailer: "walmart" },
      { action: "start", retailer: "target", url: "https://shop.example/" },
      ["start", "target"],
      "start",
      null,
    ];

    // Act
    const validResults = valid.map(isRetailerSyncCommand);
    const invalidResults = invalid.map(isRetailerSyncCommand);

    // Assert
    expect(valid).toHaveLength(8);
    expect(validResults.every(Boolean)).toBe(true);
    expect(invalidResults.some(Boolean)).toBe(false);
  });

  it("status guard accepts the exact field set of each state", () => {
    // Arrange
    const statuses: unknown[] = [
      {
        retailer: "target",
        state: "idle",
        lastOutcome: "none",
        lastSyncedAt: null,
        ordersImported: null,
      },
      {
        retailer: "walmart",
        state: "idle",
        lastOutcome: "succeeded",
        lastSyncedAt: "2026-01-15T10:00:00.000Z",
        ordersImported: 4,
      },
      {
        retailer: "target",
        state: "syncing",
        origin: "user",
        phase: "waiting_for_sidecar",
        captureCount: 3,
      },
      {
        retailer: "target",
        state: "login_required",
        origin: "startup",
        windowVisible: false,
        fillOffered: true,
        fillAttempted: false,
      },
      {
        retailer: "walmart",
        state: "challenge_shown",
        origin: "user",
        windowVisible: true,
      },
      { retailer: "walmart", state: "error", reason: "capture_limit_exceeded" },
    ];

    // Act
    const results = statuses.map(isRetailerSyncStatus);

    // Assert
    expect(results).toEqual([true, true, true, true, true, true]);
  });

  it("status guard rejects an extra key, a body, a URL, and free text", () => {
    // Arrange
    const idle = {
      retailer: "target",
      state: "idle",
      lastOutcome: "none",
      lastSyncedAt: null,
      ordersImported: null,
    };
    const invalid: unknown[] = [
      { ...idle, body: '{"orders": []}' },
      { ...idle, url: "https://shop.example/orders?page=2" },
      { ...idle, lastSyncedAt: "synthetic free text" },
      { ...idle, lastOutcome: "synthetic free text" },
      { ...idle, ordersImported: -1 },
      { ...idle, ordersImported: 1.5 },
      { retailer: "target", state: "error", reason: "synthetic free text" },
      {
        retailer: "target",
        state: "syncing",
        origin: "user",
        phase: "navigating",
      },
      {
        retailer: "target",
        state: "challenge_shown",
        origin: "user",
        windowVisible: "yes",
      },
      {
        retailer: "target",
        state: "syncing",
        origin: "robot",
        phase: "navigating",
        captureCount: 0,
      },
      { ...idle, retailer: "example-retailer" },
      { ...idle, state: "paused" },
      null,
      "idle",
    ];

    // Act
    const results = invalid.map(isRetailerSyncStatus);

    // Assert
    expect(results.some(Boolean)).toBe(false);
  });
});
