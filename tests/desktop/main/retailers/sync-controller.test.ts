import {
  MAX_BODY_CHARACTERS,
  MAX_CAPTURES,
} from "../../../../desktop/main/retailers/capture-filter";
import type { RetailerProfile } from "../../../../desktop/main/retailers/retailer-profile";
import { createRetailerNavigationGuard } from "../../../../desktop/main/retailers/retailer-window-options";
import {
  createSyncController,
  SETTLE_TIMEOUT_MS,
  type SyncController,
} from "../../../../desktop/main/retailers/sync-controller";
import {
  isRetailerSyncStatus,
  type RetailerSyncStatus,
} from "../../../../desktop/shared/retailer-sync/sync-command";
import {
  createFakeLogger,
  type FakeLogger,
} from "../../support/fake-child-process";
import { FakeRetailerWindow } from "../../support/fake-retailer-window";
import { FakeScheduler, flushPromises } from "../../support/fake-scheduler";
import { FakeSyncSidecar } from "../../support/fake-sync-sidecar";
import {
  SYNTHETIC_API_HOST,
  SYNTHETIC_HOST,
  syntheticProfile,
} from "../../support/synthetic-retailer-profile";

const NOW = "2026-01-15T10:00:00.000Z";
const HISTORY_URL = `https://${SYNTHETIC_API_HOST}/v1/order_history`;
const BODY_MARKER = "synthetic-capture-body-marker";

interface Harness {
  readonly controller: SyncController;
  readonly window: FakeRetailerWindow;
  readonly sidecar: FakeSyncSidecar;
  readonly scheduler: FakeScheduler;
  readonly logger: FakeLogger;
  readonly published: RetailerSyncStatus[];
  readonly profile: RetailerProfile;
  nextRequest: number;
}

/** Build one controller over fakes; shared fakes may be passed in. */
function setup(
  options: {
    profile?: RetailerProfile;
    sidecar?: FakeSyncSidecar;
    scheduler?: FakeScheduler;
    logger?: FakeLogger;
    fillOffered?: boolean;
  } = {},
): Harness {
  const window = new FakeRetailerWindow();
  const sidecar = options.sidecar ?? new FakeSyncSidecar();
  const scheduler = options.scheduler ?? new FakeScheduler();
  const logger = options.logger ?? createFakeLogger();
  const profile = options.profile ?? syntheticProfile();
  const published: RetailerSyncStatus[] = [];
  const controller = createSyncController({
    profile,
    window,
    sender: sidecar,
    onNotification: sidecar.onNotification,
    timers: scheduler,
    clock: { now: () => new Date(NOW) },
    logger,
    publish: (status) => published.push(status),
    isFillOffered: () => options.fillOffered ?? false,
  });
  return {
    controller,
    window,
    sidecar,
    scheduler,
    logger,
    published,
    profile,
    nextRequest: 1,
  };
}

/** Start a sync and let the debugger attach and the start URL load. */
async function start(h: Harness, origin: "user" | "startup"): Promise<void> {
  h.controller.dispatch({ type: "sync_requested", origin });
  await flushPromises();
}

/** Deliver one accepted order-history body. */
async function deliverHistory(h: Harness, body: string): Promise<void> {
  const requestId = `r${String(h.nextRequest)}`;
  h.nextRequest += 1;
  h.window.webContents.debugger.respond(
    requestId,
    { url: HISTORY_URL, status: 200, mimeType: "application/json" },
    { body },
  );
  await flushPromises();
}

/** Report that the main frame stopped loading, at `path` of the synthetic host. */
async function stopAt(h: Harness, path: string): Promise<void> {
  h.window.webContents.currentUrl = `https://${SYNTHETIC_HOST}${path}`;
  h.controller.pageStoppedLoading();
  await flushPromises();
}

/** Run a whole sync of one order-history page that ends in a successful submit. */
async function runSuccessfulSync(
  h: Harness,
  origin: "user" | "startup",
): Promise<void> {
  await start(h, origin);
  await deliverHistory(h, JSON.stringify({ orders: [], note: BODY_MARKER }));
  await stopAt(h, "/orders");
  h.sidecar.succeed("task-1", 2, 1);
  await flushPromises();
}

/** Every logged record of a fake logger. */
function records(logger: FakeLogger): unknown[] {
  const calls: unknown[][] = [
    logger.debug.mock.calls,
    logger.info.mock.calls,
    logger.warn.mock.calls,
    logger.error.mock.calls,
  ];
  return calls.flat();
}

describe("createSyncController", () => {
  it("start loads the start URL and publishes syncing", async () => {
    // Arrange
    const h = setup();

    // Act
    await start(h, "user");

    // Assert
    expect(h.window.webContents.debugger.commands[0]?.method).toBe(
      "Network.enable",
    );
    expect(h.window.webContents.loadedUrls).toEqual([h.profile.startUrl]);
    expect(h.published).toEqual([
      {
        retailer: "target",
        state: "syncing",
        origin: "user",
        phase: "navigating",
        captureCount: 0,
      },
    ]);
    expect(h.controller.status.state).toBe("syncing");
  });

  it("paused state issues no loadURL, input, or retry for any elapsed time", async () => {
    // Arrange
    const h = setup();
    await start(h, "user");
    await stopAt(h, "/login");
    const loadsBefore = h.window.webContents.loadedUrls.length;

    // Act
    h.scheduler.advanceBy(7 * 24 * 60 * 60 * 1000);
    await flushPromises();

    // Assert
    expect(h.controller.status.state).toBe("login_required");
    expect(h.window.webContents.loadedUrls).toHaveLength(loadsBefore);
    expect(h.window.webContents.inputEvents).toEqual([]);
    expect(h.window.webContents.insertedTexts).toEqual([]);
    expect(h.sidecar.requests).toEqual([]);
    expect(h.scheduler.pendingDelays).toEqual([]);
  });

  it("user login pause shows the window and order history hides it and resumes", async () => {
    // Arrange
    const h = setup();
    await start(h, "user");

    // Act: the login page pauses; the user's own login leads to order history, whose
    // body arrives while the state is still paused.
    await stopAt(h, "/login");
    const visibleWhilePaused = h.window.visible;
    await deliverHistory(h, JSON.stringify({ orders: [] }));
    await stopAt(h, "/orders");

    // Assert
    expect(visibleWhilePaused).toBe(true);
    expect(h.window.showCount).toBe(1);
    expect(h.window.hideCount).toBe(1);
    expect(h.sidecar.methods).toEqual(["orders.sync.submit"]);
    expect(h.controller.status).toMatchObject({
      state: "syncing",
      phase: "submitting",
      captureCount: 1,
    });
  });

  it("startup sync with a valid session completes without showing the window", async () => {
    // Arrange
    const h = setup();

    // Act
    await runSuccessfulSync(h, "startup");

    // Assert
    expect(h.window.showCount).toBe(0);
    expect(h.controller.status).toMatchObject({
      state: "idle",
      lastOutcome: "succeeded",
    });
  });

  it("capture limit ends in error and sends no submit", async () => {
    // Arrange
    const oversize = setup();
    const tooMany = setup();
    await start(oversize, "user");
    await start(tooMany, "user");

    // Act
    await deliverHistory(oversize, "x".repeat(MAX_BODY_CHARACTERS + 1));
    await stopAt(oversize, "/orders");
    for (let index = 0; index <= MAX_CAPTURES; index += 1) {
      await deliverHistory(tooMany, "{}");
    }
    await stopAt(tooMany, "/orders");

    // Assert
    for (const h of [oversize, tooMany]) {
      expect(h.controller.status).toEqual({
        retailer: "target",
        state: "error",
        reason: "capture_limit_exceeded",
      });
      expect(h.sidecar.requests).toEqual([]);
    }
  });

  it("rejected identifier appears in no load_url", async () => {
    // Arrange
    const h = setup();
    await start(h, "user");

    // Act: the list names one valid identifier twice and one invalid identifier.
    await deliverHistory(
      h,
      JSON.stringify({
        orders: [
          { order_number: "SYN-ORDER-0001" },
          { order_number: "../rejected-value" },
          { order_number: "SYN-ORDER-0001" },
        ],
      }),
    );
    await stopAt(h, "/orders");
    h.window.webContents.debugger.respond(
      "doc1",
      {
        url: `https://${SYNTHETIC_HOST}/orders/SYN-ORDER-0001`,
        status: 200,
        mimeType: "text/html",
      },
      { body: "<html></html>" },
    );
    await flushPromises();
    await stopAt(h, "/orders/SYN-ORDER-0001");

    // Assert
    expect(h.window.webContents.loadedUrls).toEqual([
      h.profile.startUrl,
      `https://${SYNTHETIC_HOST}/orders/SYN-ORDER-0001`,
    ]);
    expect(h.window.webContents.loadedUrls.join(" ")).not.toContain("rejected");
    expect(JSON.stringify(records(h.logger))).not.toContain("rejected-value");
    expect(h.logger.warn).toHaveBeenCalledWith(
      "Rejected an order identifier.",
      {
        retailer: "target",
      },
    );
    expect(h.sidecar.methods).toEqual(["orders.sync.submit"]);
  });

  it("published status passes isRetailerSyncStatus and holds no URL or body", async () => {
    // Arrange
    const h = setup();

    // Act
    await runSuccessfulSync(h, "user");

    // Assert
    expect(h.published.length).toBeGreaterThan(3);
    expect(h.published.every(isRetailerSyncStatus)).toBe(true);
    const text = JSON.stringify(h.published);
    expect(text).not.toContain("://");
    expect(text).not.toContain(BODY_MARKER);
  });

  it("two controllers are independent in state, window, and submissions", async () => {
    // Arrange
    const sidecar = new FakeSyncSidecar();
    const scheduler = new FakeScheduler();
    const target = setup({ sidecar, scheduler });
    const walmart = setup({
      sidecar,
      scheduler,
      profile: syntheticProfile({ retailer: "walmart" }),
    });
    await start(target, "user");
    await start(walmart, "user");

    // Act
    await stopAt(target, "/login");
    await deliverHistory(walmart, JSON.stringify({ orders: [] }));
    await stopAt(walmart, "/orders");
    sidecar.succeed("task-1", 1, 0);
    await flushPromises();

    // Assert
    expect(target.controller.status.state).toBe("login_required");
    expect(target.window.visible).toBe(true);
    expect(walmart.controller.status.state).toBe("idle");
    expect(walmart.window.showCount).toBe(0);
    expect(sidecar.requests.map((request) => request.params)).toEqual([
      expect.objectContaining({ retailer: "walmart" }),
    ]);
  });

  it("cancel and window close yield idle cancelled and submit nothing", async () => {
    // Arrange
    const cancelled = setup();
    const closed = setup();
    await start(cancelled, "user");
    await deliverHistory(cancelled, "{}");
    await start(closed, "user");
    await stopAt(closed, "/login");

    // Act
    cancelled.controller.dispatch({ type: "cancel_requested" });
    closed.controller.dispatch({ type: "window_closed" });
    await stopAt(cancelled, "/orders");
    cancelled.scheduler.advanceBy(SETTLE_TIMEOUT_MS);

    // Assert
    for (const h of [cancelled, closed]) {
      expect(h.controller.status).toMatchObject({
        state: "idle",
        lastOutcome: "cancelled",
      });
      expect(h.sidecar.requests).toEqual([]);
      expect(h.window.webContents.debugger.isAttached()).toBe(false);
    }
    expect(cancelled.window.hideCount).toBe(1);
  });

  it("successful submit publishes idle with time and imported count", async () => {
    // Arrange
    const h = setup();

    // Act
    await runSuccessfulSync(h, "user");

    // Assert
    expect(h.published.at(-1)).toEqual({
      retailer: "target",
      state: "idle",
      lastOutcome: "succeeded",
      lastSyncedAt: NOW,
      ordersImported: 3,
    });
    expect(h.sidecar.requests[0]?.params).toEqual({
      retailer: "target",
      captured_at: NOW,
      captures: [
        {
          kind: "json",
          rule: "order_history",
          body: JSON.stringify({ orders: [], note: BODY_MARKER }),
        },
      ],
    });
  });

  it("logs hold no capture body", async () => {
    // Arrange
    const h = setup();

    // Act
    await runSuccessfulSync(h, "user");

    // Assert
    expect(records(h.logger).length).toBeGreaterThan(0);
    expect(JSON.stringify(records(h.logger))).not.toContain(BODY_MARKER);
  });

  it("log records hold no URL or query string", async () => {
    // Arrange: one logger shared by every module of three runs; the start URL carries a
    // query string.
    const logger = createFakeLogger();
    const profile = syntheticProfile({
      startUrl: `https://${SYNTHETIC_HOST}/orders?page=2&ref=synthetic-query-value`,
    });
    const counts: number[] = [];

    // Act: a run that ends in a submit.
    const submitted = setup({ logger, profile });
    await runSuccessfulSync(submitted, "user");
    counts.push(records(logger).length);
    // A run whose navigation is blocked for a `.invalid` URL.
    const blocked = setup({ logger, profile });
    await start(blocked, "user");
    const guard = createRetailerNavigationGuard(profile, () => {
      blocked.controller.dispatch({ type: "navigation_blocked" });
    });
    guard(
      { preventDefault: jest.fn() },
      "https://blocked.invalid/orders?page=2&ref=synthetic-query-value",
    );
    counts.push(records(logger).length);
    // A run whose load fails.
    const failed = setup({ logger, profile });
    failed.window.webContents.loadError = new Error(
      `ERR_FAILED https://${SYNTHETIC_HOST}/orders?page=2`,
    );
    await start(failed, "user");
    counts.push(records(logger).length);

    // Assert
    expect(blocked.controller.status).toMatchObject({
      reason: "navigation_blocked",
    });
    expect(failed.controller.status).toMatchObject({ reason: "load_failed" });
    expect(counts[0]).toBeGreaterThan(0);
    expect(counts[1]).toBeGreaterThan(counts[0] ?? 0);
    expect(counts[2]).toBeGreaterThan(counts[1] ?? 0);
    const text = JSON.stringify(records(logger));
    for (const forbidden of [
      "://",
      SYNTHETIC_HOST,
      SYNTHETIC_API_HOST,
      "blocked.invalid",
      "page=2",
      "synthetic-query-value",
    ]) {
      expect(text).not.toContain(forbidden);
    }
  });

  it("settle timeout ends a page without a capture in error and submits a page with one", async () => {
    // Arrange
    const empty = setup();
    const withCapture = setup();
    await start(empty, "user");
    await start(withCapture, "user");
    await deliverHistory(withCapture, "{}");

    // Act
    empty.scheduler.advanceBy(SETTLE_TIMEOUT_MS);
    withCapture.scheduler.advanceBy(SETTLE_TIMEOUT_MS);
    await flushPromises();

    // Assert
    expect(empty.controller.status).toMatchObject({
      state: "error",
      reason: "no_expected_payload",
    });
    expect(withCapture.sidecar.methods).toEqual(["orders.sync.submit"]);
  });

  it("a detach or a failed attach ends the sync in debugger_detached", async () => {
    // Arrange
    const detached = setup();
    const blocked = setup();
    blocked.window.webContents.debugger.attachError = new Error("attached");
    await start(detached, "user");

    // Act
    detached.window.webContents.debugger.emitDetach();
    await start(blocked, "user");

    // Assert
    for (const h of [detached, blocked]) {
      expect(h.controller.status).toMatchObject({
        state: "error",
        reason: "debugger_detached",
      });
    }
    expect(detached.window.hideCount).toBe(1);
    expect(blocked.window.webContents.loadedUrls).toEqual([]);
  });

  it("a cancel while the debugger attaches loads no URL", async () => {
    // Arrange
    const h = setup();

    // Act: the cancel is dispatched before the attach completes.
    h.controller.dispatch({ type: "sync_requested", origin: "user" });
    h.controller.dispatch({ type: "cancel_requested" });
    await flushPromises();

    // Assert
    expect(h.window.webContents.loadedUrls).toEqual([]);
    expect(h.controller.status).toMatchObject({
      state: "idle",
      lastOutcome: "cancelled",
    });
  });

  it("a 403 document status on an order-history URL pauses for a challenge", async () => {
    // Arrange
    const h = setup();
    await start(h, "user");

    // Act
    h.window.webContents.debugger.respond(
      "doc403",
      {
        url: `https://${SYNTHETIC_HOST}/orders`,
        status: 403,
        mimeType: "text/html",
      },
      { type: "Document" },
    );
    await flushPromises();
    await stopAt(h, "/orders");

    // Assert
    expect(h.controller.status.state).toBe("challenge_shown");
    expect(h.window.showCount).toBe(1);
  });

  it("an offered fill runs when the login window is shown", async () => {
    // Arrange
    const h = setup({ fillOffered: true });
    h.sidecar.reply("orders.sync.login_secret", {
      ok: true,
      result: { enabled: false },
    });
    await start(h, "user");

    // Act
    await stopAt(h, "/login");

    // Assert
    expect(h.sidecar.methods).toEqual(["orders.sync.login_secret"]);
    expect(h.controller.status).toMatchObject({ fillAttempted: true });
  });

  it("a limit reached while paused ends the resumed sync in error, and idle ignores page events", async () => {
    // Arrange
    const h = setup();
    const idle = setup();
    await start(h, "user");
    await stopAt(h, "/login");

    // Act
    await deliverHistory(h, "x".repeat(MAX_BODY_CHARACTERS + 1));
    await stopAt(h, "/orders");
    await stopAt(idle, "/orders");

    // Assert
    expect(h.controller.status).toMatchObject({
      state: "error",
      reason: "capture_limit_exceeded",
    });
    expect(h.sidecar.requests).toEqual([]);
    expect(idle.published).toEqual([]);
  });
});
