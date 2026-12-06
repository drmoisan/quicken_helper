import {
  errorSentence,
  lastSyncSentence,
  notImportedRows,
  viewOfState,
  type RetailerSyncAction,
} from "../../../../../desktop/renderer/orders/retailer-sync/retailerSyncView";
import type {
  SyncCounts,
  SyncStatusEntry,
} from "../../../../../desktop/shared/protocol/v1-methods";
import type {
  SyncErrorReason,
  SyncState,
} from "../../../../../desktop/shared/retailer-sync/sync-state";

/** A status entry of `target` with the given last success and result. */
function statusEntry(
  lastSuccessAt: string | null,
  lastResult: SyncCounts | null,
): SyncStatusEntry {
  return {
    retailer: "target",
    last_success_at: lastSuccessAt,
    last_result: lastResult,
    last_error: null,
    sync_start_date: "2025-01-01",
    store_password: false,
    login_stored: false,
  };
}

/** Counts of a sync with two created, one updated, and the given not-imported entries. */
function counts(notImported: SyncCounts["not_imported"] = []): SyncCounts {
  return {
    orders_parsed: 4,
    orders_created: 2,
    orders_updated: 1,
    orders_unchanged: 0,
    orders_before_start_date: 0,
    orders_not_imported: notImported.length,
    not_imported: notImported,
  };
}

describe("retailerSyncView", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it.each<[string, SyncState, string, readonly RetailerSyncAction[]]>([
    [
      "idle before any sync",
      {
        state: "idle",
        lastOutcome: "none",
        lastSyncedAt: null,
        ordersImported: null,
      },
      "idle",
      ["Sync now"],
    ],
    [
      "idle after success",
      {
        state: "idle",
        lastOutcome: "succeeded",
        lastSyncedAt: "2026-01-15T10:00:00.000Z",
        ordersImported: 3,
      },
      "idle",
      ["Sync now"],
    ],
    [
      "syncing",
      {
        state: "syncing",
        origin: "user",
        phase: "capturing",
        captureCount: 1,
      },
      "syncing",
      ["Cancel"],
    ],
    [
      "login required with a hidden window",
      {
        state: "login_required",
        origin: "startup",
        windowVisible: false,
        fillOffered: false,
        fillAttempted: false,
      },
      "login required",
      ["Show window", "Cancel"],
    ],
    [
      "login required with a visible window",
      {
        state: "login_required",
        origin: "user",
        windowVisible: true,
        fillOffered: true,
        fillAttempted: true,
      },
      "login required",
      ["Cancel"],
    ],
    [
      "challenge shown with a hidden window",
      { state: "challenge_shown", origin: "startup", windowVisible: false },
      "challenge shown",
      ["Show window", "Cancel"],
    ],
    [
      "challenge shown with a visible window",
      { state: "challenge_shown", origin: "user", windowVisible: true },
      "challenge shown",
      ["Cancel"],
    ],
    [
      "error",
      { state: "error", reason: "unknown_shape" },
      "error",
      ["Sync now"],
    ],
  ])(
    "maps each state to its label and actions (%s)",
    (_name, state, label, actions) => {
      // Act
      const view = viewOfState(state);

      // Assert
      expect(view.label).toBe(label);
      expect(view.actions).toEqual(actions);
      expect(view.detail).toMatch(/\.$/);
    },
  );

  it("gives each idle outcome and sync phase its own detail sentence", () => {
    // Arrange
    const idleStates: SyncState[] = (
      ["none", "succeeded", "cancelled"] as const
    ).map((lastOutcome) => ({
      state: "idle",
      lastOutcome,
      lastSyncedAt: null,
      ordersImported: null,
    }));
    const syncingStates: SyncState[] = (
      ["navigating", "capturing", "submitting", "waiting_for_sidecar"] as const
    ).map((phase) => ({
      state: "syncing",
      origin: "user",
      phase,
      captureCount: 0,
    }));

    // Act
    const idle = idleStates.map((state) => viewOfState(state).detail);
    const syncing = syncingStates.map((state) => viewOfState(state).detail);

    // Assert
    expect(new Set(idle).size).toBe(3);
    expect(new Set(syncing).size).toBe(4);
  });

  it("selects the error sentence by reason code", () => {
    // Arrange
    const reasons: SyncErrorReason[] = [
      "no_expected_payload",
      "unknown_shape",
      "debugger_detached",
      "navigation_blocked",
      "load_failed",
      "sidecar_unavailable",
      "window_closed",
      "capture_limit_exceeded",
    ];

    // Act
    const sentences = reasons.map(errorSentence);
    const fromState = viewOfState({ state: "error", reason: "unknown_shape" });

    // Assert
    expect(new Set(sentences).size).toBe(reasons.length);
    expect(fromState.detail).toBe(errorSentence("unknown_shape"));
    expect(errorSentence("unknown_shape")).toBe(
      "The order data has an unknown shape, so no order was imported.",
    );
  });

  it("states the last successful sync time and the imported count", () => {
    // Arrange
    const recorded = statusEntry("2026-01-15T10:00:00Z", counts());

    // Act
    const sentences = [
      lastSyncSentence(recorded),
      lastSyncSentence(null),
      lastSyncSentence(statusEntry(null, null)),
      lastSyncSentence(statusEntry("2026-01-15T10:00:00Z", null)),
    ];

    // Assert
    expect(sentences).toEqual([
      "Last successful sync: 2026-01-15T10:00:00Z. Orders imported: 3.",
      "No successful sync is recorded.",
      "No successful sync is recorded.",
      "No successful sync is recorded.",
    ]);
  });

  it("maps not-imported entries to rows", () => {
    // Arrange
    const entry = statusEntry(
      "2026-01-15T10:00:00Z",
      counts([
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
        {
          order_identifier: "SYN-ORDER-0003",
          reason: "order_total",
          flags: [],
          stated: {
            subtotal: null,
            tax: null,
            shipping: null,
            fees: null,
            discounts: null,
            total: null,
          },
        },
      ]),
    );

    // Act
    const rows = notImportedRows(entry);

    // Assert
    expect(rows).toEqual([
      {
        orderIdentifier: "SYN-ORDER-0002",
        reason: "items_subtotal",
        amounts: "subtotal 9.00, tax 0.50, shipping 0.00, total 9.50",
      },
      {
        orderIdentifier: "SYN-ORDER-0003",
        reason: "order_total",
        amounts: "no stated amounts",
      },
    ]);
    expect(notImportedRows(null)).toEqual([]);
    expect(notImportedRows(statusEntry(null, null))).toEqual([]);
  });
});
