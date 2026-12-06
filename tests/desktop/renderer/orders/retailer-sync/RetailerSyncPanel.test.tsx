/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";

import { FakeQuickenHelperApi } from "../../../support/fake-quicken-helper-api";
import { flushPromises } from "../../../support/fake-scheduler";
import { RetailerSyncPanel } from "../../../../../desktop/renderer/orders/retailer-sync/RetailerSyncPanel";
import { TargetSyncPanel } from "../../../../../desktop/renderer/orders/target/TargetSyncPanel";
import { WalmartSyncPanel } from "../../../../../desktop/renderer/orders/walmart/WalmartSyncPanel";
import type { InvokeOutcome } from "../../../../../desktop/shared/ipc/bridge-api";
import type {
  SyncRetailer,
  SyncStatusEntry,
} from "../../../../../desktop/shared/protocol/v1-methods";
import type {
  RetailerSyncCommand,
  RetailerSyncStatus,
} from "../../../../../desktop/shared/retailer-sync/sync-command";
import type { SyncState } from "../../../../../desktop/shared/retailer-sync/sync-state";

/** The status of `retailer` in `state`. */
function statusOf(
  retailer: SyncRetailer,
  state: SyncState,
): RetailerSyncStatus {
  return { ...state, retailer };
}

const idle: SyncState = {
  state: "idle",
  lastOutcome: "none",
  lastSyncedAt: null,
  ordersImported: null,
};
const syncing: SyncState = {
  state: "syncing",
  origin: "user",
  phase: "navigating",
  captureCount: 0,
};
const hiddenLogin: SyncState = {
  state: "login_required",
  origin: "startup",
  windowVisible: false,
  fillOffered: false,
  fillAttempted: false,
};

/** The `orders.sync.status` entry of `target` with one recorded sync. */
const targetEntry: SyncStatusEntry = {
  retailer: "target",
  last_success_at: "2026-01-15T10:00:00Z",
  last_result: {
    orders_parsed: 3,
    orders_created: 1,
    orders_updated: 1,
    orders_unchanged: 0,
    orders_before_start_date: 0,
    orders_not_imported: 1,
    not_imported: [
      {
        order_identifier: "SYN-ORDER-0002",
        reason: "items_subtotal",
        flags: [],
        stated: {
          subtotal: "9.00",
          tax: "0.50",
          shipping: "0.00",
          fees: null,
          discounts: null,
          total: "9.50",
        },
      },
    ],
  },
  last_error: null,
  sync_start_date: "2025-01-01",
  store_password: true,
  login_stored: true,
};

/** Answer `get_status` with `state` and every other command with `onCommand`. */
function answerCommands(
  api: FakeQuickenHelperApi,
  state: SyncState,
  onCommand: (command: RetailerSyncCommand) => SyncState = () => state,
): void {
  api.retailerSync.mockImplementation((command) =>
    Promise.resolve({
      ok: true,
      result: statusOf(
        command.retailer,
        command.action === "get_status" ? state : onCommand(command),
      ),
    }),
  );
}

/** Answer `orders.sync.status` with `outcome`, and every other method as the default. */
function answerStatusRead(
  api: FakeQuickenHelperApi,
  outcome: () => Promise<InvokeOutcome<unknown>>,
): void {
  api.invoke.mockImplementation((method) =>
    method === "orders.sync.status"
      ? outcome()
      : Promise.resolve({ ok: true, result: { task_id: "t" } }),
  );
}

/** Render the panel of `retailer` and let the mount calls settle. */
async function renderPanel(
  api: FakeQuickenHelperApi,
  retailer: SyncRetailer = "target",
  onImported: () => void = jest.fn(),
): Promise<void> {
  render(
    <RetailerSyncPanel
      api={api}
      retailer={retailer}
      label="Example Retailer"
      onImported={onImported}
    />,
  );
  await act(flushPromises);
}

/** The panel region. */
function panel(): HTMLElement {
  return screen.getByRole("region", { name: "Example Retailer" });
}

/** The commands sent through `retailerSync`, without the mount's `get_status`. */
function sentCommands(api: FakeQuickenHelperApi): RetailerSyncCommand[] {
  return api.retailerSync.mock.calls
    .map(([command]) => command)
    .filter((command) => command.action !== "get_status");
}

describe("RetailerSyncPanel", () => {
  afterEach(() => {
    cleanup();
    jest.resetAllMocks();
  });

  it.each<[string, SyncState, string]>([
    ["idle", idle, "No sync has run since the application started."],
    [
      "syncing",
      syncing,
      "The order history is loading in the hidden retailer window.",
    ],
    [
      "login required",
      hiddenLogin,
      "The retailer asks for a login in the retailer window.",
    ],
    [
      "challenge shown",
      { state: "challenge_shown", origin: "user", windowVisible: true },
      "The retailer shows a verification page in the retailer window.",
    ],
    [
      "error",
      { state: "error", reason: "load_failed" },
      "A retailer page could not be loaded.",
    ],
  ])(
    "renders the label and detail of each state (%s)",
    async (label, state, detail) => {
      // Arrange
      const api = new FakeQuickenHelperApi();
      answerCommands(api, state);

      // Act
      await renderPanel(api);

      // Assert
      expect(within(panel()).getByText(`Status: ${label}`)).toBeVisible();
      expect(within(panel()).getByText(detail)).toBeVisible();
    },
  );

  it("Sync now sends start for its retailer only and shows syncing when the status arrives", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, idle);
    await renderPanel(api, "walmart");

    // Act
    fireEvent.click(within(panel()).getByRole("button", { name: "Sync now" }));
    await act(flushPromises);
    act(() => {
      api.emitRetailerSyncStatus(
        statusOf("target", { state: "error", reason: "load_failed" }),
      );
      api.emitRetailerSyncStatus(statusOf("walmart", syncing));
    });

    // Assert
    expect(sentCommands(api)).toEqual([
      { action: "start", retailer: "walmart" },
    ]);
    expect(within(panel()).getByText("Status: syncing")).toBeVisible();
    expect(
      within(panel()).getByRole("button", { name: "Cancel" }),
    ).toBeVisible();
  });

  it("Show window sends show_window and keeps the status", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, hiddenLogin, () => ({
      ...hiddenLogin,
      windowVisible: true,
    }));
    await renderPanel(api);

    // Act
    fireEvent.click(
      within(panel()).getByRole("button", { name: "Show window" }),
    );
    await act(flushPromises);

    // Assert
    expect(sentCommands(api)).toEqual([
      { action: "show_window", retailer: "target" },
    ]);
    expect(within(panel()).getByText("Status: login required")).toBeVisible();
    expect(
      within(panel()).queryByRole("button", { name: "Show window" }),
    ).toBeNull();
  });

  it("Cancel sends cancel", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, syncing, () => ({ ...idle, lastOutcome: "cancelled" }));
    await renderPanel(api);

    // Act
    fireEvent.click(within(panel()).getByRole("button", { name: "Cancel" }));
    await act(flushPromises);

    // Assert
    expect(sentCommands(api)).toEqual([
      { action: "cancel", retailer: "target" },
    ]);
    expect(
      within(panel()).getByText("The last sync was cancelled."),
    ).toBeVisible();
  });

  it("keeps the shown status when a command fails or the bridge rejects", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, idle);
    await renderPanel(api);
    api.retailerSync.mockResolvedValueOnce({
      ok: false,
      error: { code: -32602, message: "invalid params" },
    });
    api.retailerSync.mockRejectedValueOnce(new Error("bridge closed"));

    // Act
    fireEvent.click(within(panel()).getByRole("button", { name: "Sync now" }));
    await act(flushPromises);
    fireEvent.click(within(panel()).getByRole("button", { name: "Sync now" }));
    await act(flushPromises);

    // Assert
    expect(sentCommands(api)).toHaveLength(2);
    expect(within(panel()).getByText("Status: idle")).toBeVisible();
  });

  it("shows the last sync time and imported count", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, idle);
    answerStatusRead(api, () =>
      Promise.resolve({ ok: true, result: { retailers: [targetEntry] } }),
    );

    // Act
    await renderPanel(api);

    // Assert
    expect(
      within(panel()).getByText(
        "Last successful sync: 2026-01-15T10:00:00Z. Orders imported: 2.",
      ),
    ).toBeVisible();
  });

  it("lists each not-imported order with its reason and stated amounts", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, idle);
    answerStatusRead(api, () =>
      Promise.resolve({ ok: true, result: { retailers: [targetEntry] } }),
    );

    // Act
    await renderPanel(api);

    // Assert
    const list = within(panel()).getByRole("list", {
      name: "Example Retailer orders not imported",
    });
    expect(
      within(list)
        .getAllByRole("listitem")
        .map((item) => item.textContent),
    ).toEqual([
      "SYN-ORDER-0002: items_subtotal; stated subtotal 9.00, tax 0.50, shipping 0.00, total 9.50",
    ]);
  });

  it("shows nothing recorded when the status lists no entry for the retailer", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, idle);
    answerStatusRead(api, () =>
      Promise.resolve({ ok: true, result: { retailers: [targetEntry] } }),
    );

    // Act
    await renderPanel(api, "walmart");

    // Assert
    expect(
      within(panel()).getByText("No successful sync is recorded."),
    ).toBeVisible();
    expect(within(panel()).getByText("Stored login: off")).toBeVisible();
  });

  it("re-reads the sync status when the state becomes idle", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    const onImported = jest.fn();
    answerCommands(api, syncing);
    await renderPanel(api, "target", onImported);
    const readsBefore = api.invoke.mock.calls.filter(
      ([method]) => method === "orders.sync.status",
    ).length;

    // Act
    act(() => {
      api.emitRetailerSyncStatus(
        statusOf("target", {
          state: "idle",
          lastOutcome: "succeeded",
          lastSyncedAt: "2026-01-15T10:00:00.000Z",
          ordersImported: 2,
        }),
      );
    });
    await act(flushPromises);

    // Assert
    const readsAfter = api.invoke.mock.calls.filter(
      ([method]) => method === "orders.sync.status",
    ).length;
    expect(readsBefore).toBe(1);
    expect(readsAfter).toBe(2);
    expect(onImported).toHaveBeenCalledTimes(1);
  });

  it("does not report an import when a sync ends cancelled", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    const onImported = jest.fn();
    answerCommands(api, syncing);
    await renderPanel(api, "target", onImported);

    // Act
    act(() => {
      api.emitRetailerSyncStatus(
        statusOf("target", { ...idle, lastOutcome: "cancelled" }),
      );
    });
    await act(flushPromises);

    // Assert
    expect(onImported).not.toHaveBeenCalled();
  });

  it("shows the status-unavailable sentence on -32007", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, idle);
    answerStatusRead(api, () =>
      Promise.resolve({ ok: false, error: { code: -32007, message: "busy" } }),
    );

    // Act
    await renderPanel(api);

    // Assert
    expect(
      within(panel()).getByText(
        "The sync status is unavailable while another task runs.",
      ),
    ).toBeVisible();
  });

  it("shows the read-failure sentence for another error or a rejected call", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, idle);
    answerStatusRead(api, () => Promise.reject(new Error("bridge closed")));

    // Act
    await renderPanel(api);

    // Assert
    expect(
      within(panel()).getByText("The sync status could not be read."),
    ).toBeVisible();
  });

  it("unknown_shape error shows its sentence and offers Sync now", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, { state: "error", reason: "unknown_shape" });

    // Act
    await renderPanel(api);

    // Assert
    expect(
      within(panel()).getByText(
        "The order data has an unknown shape, so no order was imported.",
      ),
    ).toBeVisible();
    expect(
      within(panel()).getByRole("button", { name: "Sync now" }),
    ).toBeVisible();
  });

  it("the host shows the desktop-only sentence without the bridge", () => {
    // Arrange
    Reflect.deleteProperty(window, "quickenHelper");

    // Act
    render(<TargetSyncPanel onImported={jest.fn()} />);

    // Assert
    expect(
      within(screen.getByRole("region", { name: "Target" })).getByText(
        "Retailer sync is available in the desktop application only.",
      ),
    ).toBeVisible();
  });

  it("the host mounts the panel over the bridge", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    Reflect.set(window, "quickenHelper", api);

    // Act
    render(<WalmartSyncPanel onImported={jest.fn()} />);
    await act(flushPromises);
    Reflect.deleteProperty(window, "quickenHelper");

    // Assert
    expect(
      within(screen.getByRole("region", { name: "Walmart" })).getByText(
        "Status: idle",
      ),
    ).toBeVisible();
    expect(api.retailerSync).toHaveBeenCalledWith({
      action: "get_status",
      retailer: "walmart",
    });
  });

  it("unsubscribes from status changes on unmount", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    answerCommands(api, idle);
    await renderPanel(api);

    // Act
    cleanup();

    // Assert
    expect(api.retailerSyncListeners.size).toBe(0);
  });
});
