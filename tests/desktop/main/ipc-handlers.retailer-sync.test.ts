import { fakeEvent } from "../support/fake-ipc-main";
import { createIpcHarness, trustedUrl } from "../support/ipc-handlers-harness";
import { CHANNEL_RETAILER_SYNC } from "../../../desktop/shared/ipc/channels";
import type { SyncState } from "../../../desktop/shared/retailer-sync/sync-state";

const untrustedOutcome = {
  ok: false,
  error: {
    code: -32600,
    message: "invalid request",
    data: { reason: "untrusted_sender" },
  },
};

const invalidParamsOutcome = {
  ok: false,
  error: { code: -32602, message: "invalid params" },
};

describe("registerIpcHandlers retailer sync channel", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("checks the sender before the payload and calls no controller for an untrusted sender", async () => {
    // Arrange: a retailer window's contents loads a retailer page, never index.html, and
    // another window is an unknown sender; both are untrusted.
    const harness = createIpcHarness();
    const retailerContents = { id: "retailer-target" };
    const retailerEvent = fakeEvent(
      retailerContents,
      "https://shop.example/orders",
    );
    const retailerAtIndex = fakeEvent(retailerContents, trustedUrl);

    // Act
    const outcomes = [
      await harness.ipcMain.invoke(CHANNEL_RETAILER_SYNC, retailerEvent, {
        action: "start",
        retailer: "target",
      }),
      await harness.ipcMain.invoke(CHANNEL_RETAILER_SYNC, retailerAtIndex, {
        action: "start",
        retailer: "target",
      }),
      await harness.untrusted(CHANNEL_RETAILER_SYNC, "not a command"),
    ];

    // Assert: the malformed payload of the last call is never read either.
    expect(outcomes).toEqual([
      untrustedOutcome,
      untrustedOutcome,
      untrustedOutcome,
    ]);
    expect(harness.controllers.target.events).toEqual([]);
    expect(harness.controllers.walmart.events).toEqual([]);
  });

  it.each<[string, unknown]>([
    ["unknown action", { action: "submit", retailer: "target" }],
    ["unknown retailer", { action: "start", retailer: "example-retailer" }],
    ["non-object payload", "start"],
    ["missing payload", undefined],
  ])(
    "resolves -32602 and calls no controller (%s)",
    async (_label, payload) => {
      // Arrange
      const harness = createIpcHarness();

      // Act
      const outcome = await harness.trusted(CHANNEL_RETAILER_SYNC, payload);

      // Assert
      expect(outcome).toEqual(invalidParamsOutcome);
      expect(harness.controllers.target.events).toEqual([]);
      expect(harness.controllers.walmart.events).toEqual([]);
    },
  );

  it("start dispatches user origin to the named retailer only", async () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    const outcome = await harness.trusted(CHANNEL_RETAILER_SYNC, {
      action: "start",
      retailer: "walmart",
    });

    // Assert
    expect(harness.controllers.walmart.events).toEqual([
      { type: "sync_requested", origin: "user" },
    ]);
    expect(harness.controllers.target.events).toEqual([]);
    expect(outcome).toEqual({
      ok: true,
      result: {
        retailer: "walmart",
        state: "syncing",
        origin: "user",
        phase: "navigating",
        captureCount: 0,
      },
    });
  });

  it("cancel dispatches cancel_requested to the named retailer", async () => {
    // Arrange
    const harness = createIpcHarness();
    await harness.trusted(CHANNEL_RETAILER_SYNC, {
      action: "start",
      retailer: "target",
    });

    // Act
    const outcome = await harness.trusted(CHANNEL_RETAILER_SYNC, {
      action: "cancel",
      retailer: "target",
    });

    // Assert
    expect(harness.controllers.target.events.at(-1)).toEqual({
      type: "cancel_requested",
    });
    expect(outcome).toMatchObject({
      ok: true,
      result: { retailer: "target", state: "idle", lastOutcome: "cancelled" },
    });
  });

  it("show_window outside a paused state leaves the state unchanged", async () => {
    // Arrange
    const harness = createIpcHarness();
    const before = harness.controllers.target.state;

    // Act
    const outcome = await harness.trusted(CHANNEL_RETAILER_SYNC, {
      action: "show_window",
      retailer: "target",
    });

    // Assert
    expect(harness.controllers.target.events).toEqual([
      { type: "show_window_requested" },
    ]);
    expect(harness.controllers.target.state).toBe(before);
    expect(outcome).toEqual({
      ok: true,
      result: { ...before, retailer: "target" },
    });
  });

  it("show_window in a hidden paused state reports the window visible", async () => {
    // Arrange: a start-up sync paused at a login page with the window hidden.
    const harness = createIpcHarness();
    const paused: SyncState = {
      state: "login_required",
      origin: "startup",
      windowVisible: false,
      fillOffered: false,
      fillAttempted: false,
    };
    harness.controllers.walmart.state = paused;

    // Act
    const outcome = await harness.trusted(CHANNEL_RETAILER_SYNC, {
      action: "show_window",
      retailer: "walmart",
    });

    // Assert
    expect(outcome).toMatchObject({
      ok: true,
      result: {
        retailer: "walmart",
        state: "login_required",
        windowVisible: true,
      },
    });
  });

  it("get_status returns the current status", async () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    const outcome = await harness.trusted(CHANNEL_RETAILER_SYNC, {
      action: "get_status",
      retailer: "target",
    });

    // Assert
    expect(harness.controllers.target.events).toEqual([]);
    expect(outcome).toEqual({
      ok: true,
      result: {
        retailer: "target",
        state: "idle",
        lastOutcome: "none",
        lastSyncedAt: null,
        ordersImported: null,
      },
    });
  });
});
