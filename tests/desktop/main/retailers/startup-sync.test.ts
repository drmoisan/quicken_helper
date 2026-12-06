import { createStartupSync } from "../../../../desktop/main/retailers/startup-sync";
import {
  createSyncController,
  type SyncController,
} from "../../../../desktop/main/retailers/sync-controller";
import type {
  InvokeOutcome,
  SidecarStatus,
} from "../../../../desktop/shared/ipc/bridge-api";
import type { SyncRetailer } from "../../../../desktop/shared/protocol/v1-methods";
import type { SyncEvent } from "../../../../desktop/shared/retailer-sync/sync-state";
import { createFakeLogger } from "../../support/fake-child-process";
import { FakeRetailerWindow } from "../../support/fake-retailer-window";
import { FakeScheduler } from "../../support/fake-scheduler";
import { FakeSyncSidecar } from "../../support/fake-sync-sidecar";
import { syntheticProfile } from "../../support/synthetic-retailer-profile";

const READY: SidecarStatus = {
  state: "ready",
  protocolVersion: "1.0",
  sidecarVersion: "0.0.0",
};

/** A status entry of one retailer. */
function entry(retailer: string, lastSuccessAt: string | null): object {
  return {
    retailer,
    last_success_at: lastSuccessAt,
    last_result: null,
    last_error: null,
    sync_start_date: "2025-01-01",
    store_password: false,
    login_stored: false,
  };
}

/** Build the routine with a recorded dispatch and a status reply. */
function setup(reply: InvokeOutcome<unknown>): {
  dispatched: [SyncRetailer, SyncEvent][];
  requestStatus: jest.Mock;
  routine: ReturnType<typeof createStartupSync>;
} {
  const dispatched: [SyncRetailer, SyncEvent][] = [];
  const requestStatus = jest.fn(() => Promise.resolve(reply));
  const routine = createStartupSync({
    requestStatus,
    dispatch: (retailer, event) => dispatched.push([retailer, event]),
  });
  return { dispatched, requestStatus, routine };
}

describe("createStartupSync", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("dispatches for retailers with a recorded success only", async () => {
    // Arrange
    const { dispatched, routine } = setup({
      ok: true,
      result: {
        retailers: [
          entry("target", null),
          entry("walmart", "2026-01-15T10:00:00Z"),
          entry("example-retailer", "2026-01-15T10:00:00Z"),
          "not an entry",
        ],
      },
    });

    // Act
    routine.onSidecarStatus({ state: "starting", attempt: 1 });
    routine.onSidecarStatus(READY);
    await routine.done;

    // Assert
    expect(dispatched).toEqual([
      ["walmart", { type: "sync_requested", origin: "startup" }],
    ]);
  });

  it("dispatches at most once across sidecar restarts", async () => {
    // Arrange
    const { dispatched, requestStatus, routine } = setup({
      ok: true,
      result: { retailers: [entry("target", "2026-01-15T10:00:00Z")] },
    });

    // Act
    routine.onSidecarStatus(READY);
    await routine.done;
    routine.onSidecarStatus({
      state: "restarting",
      attempt: 1,
      reason: "process_exit",
    });
    routine.onSidecarStatus(READY);
    await routine.done;

    // Assert
    expect(requestStatus).toHaveBeenCalledTimes(1);
    expect(dispatched).toHaveLength(1);
  });

  it("dispatches nothing when the status call fails", async () => {
    // Arrange
    const failed = setup({
      ok: false,
      error: { code: -32002, message: "invalid_state" },
    });
    const malformed = setup({ ok: true, result: { retailers: "none" } });
    const notObject = setup({ ok: true, result: "none" });

    // Act
    failed.routine.onSidecarStatus(READY);
    malformed.routine.onSidecarStatus(READY);
    notObject.routine.onSidecarStatus(READY);
    await Promise.all([
      failed.routine.done,
      malformed.routine.done,
      notObject.routine.done,
    ]);

    // Assert
    expect(failed.dispatched).toEqual([]);
    expect(malformed.dispatched).toEqual([]);
    expect(notObject.dispatched).toEqual([]);
  });

  it("no sync is requested when the scheduler advances while idle", async () => {
    // Arrange: two idle controllers and a routine that has not seen `ready`.
    const scheduler = new FakeScheduler();
    const sidecar = new FakeSyncSidecar();
    const controllers = new Map<SyncRetailer, SyncController>(
      (["target", "walmart"] as const).map((retailer) => [
        retailer,
        createSyncController({
          profile: syntheticProfile({ retailer }),
          window: new FakeRetailerWindow(),
          sender: sidecar,
          onNotification: sidecar.onNotification,
          timers: scheduler,
          clock: { now: () => new Date("2026-01-15T10:00:00.000Z") },
          logger: createFakeLogger(),
          publish: jest.fn(),
          isFillOffered: () => false,
        }),
      ]),
    );
    const { dispatched, requestStatus, routine } = setup({
      ok: true,
      result: { retailers: [] },
    });

    // Act
    scheduler.advanceBy(24 * 60 * 60 * 1000);
    await routine.done;

    // Assert
    expect(dispatched).toEqual([]);
    expect(requestStatus).not.toHaveBeenCalled();
    expect(sidecar.requests).toEqual([]);
    expect(scheduler.pendingDelays).toEqual([]);
    expect(
      [...controllers.values()].map((controller) => controller.status.state),
    ).toEqual(["idle", "idle"]);
  });
});
