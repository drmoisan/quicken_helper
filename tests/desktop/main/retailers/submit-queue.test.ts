import {
  submitCaptures,
  SUBMIT_MAX_ATTEMPTS,
  SUBMIT_RETRY_INTERVAL_MS,
  SUBMIT_TASK_TIMEOUT_MS,
  type SubmitQueueDeps,
} from "../../../../desktop/main/retailers/submit-queue";
import type { SyncEvent } from "../../../../desktop/shared/retailer-sync/sync-state";
import { createFakeLogger } from "../../support/fake-child-process";
import { FakeScheduler, flushPromises } from "../../support/fake-scheduler";
import { BUSY, FakeSyncSidecar } from "../../support/fake-sync-sidecar";

const CAPTURED_AT = "2026-01-15T10:00:00.000Z";

/** Build submit dependencies over a fake sidecar that record dispatched events. */
function setup(): {
  deps: SubmitQueueDeps;
  sidecar: FakeSyncSidecar;
  scheduler: FakeScheduler;
  events: SyncEvent[];
} {
  const sidecar = new FakeSyncSidecar();
  const scheduler = new FakeScheduler();
  const events: SyncEvent[] = [];
  return {
    sidecar,
    scheduler,
    events,
    deps: {
      sender: sidecar,
      onNotification: sidecar.onNotification,
      timers: scheduler,
      logger: createFakeLogger(),
      dispatch: (event) => events.push(event),
      params: {
        retailer: "target",
        captured_at: CAPTURED_AT,
        captures: [{ kind: "json", rule: "order_history", body: "{}" }],
      },
    },
  };
}

describe("submitCaptures", () => {
  it("busy reply waits and retries through Timers", async () => {
    // Arrange
    const { deps, sidecar, scheduler, events } = setup();
    sidecar.reply("orders.sync.submit", BUSY, {
      ok: true,
      result: { task_id: "task-9" },
    });

    // Act
    const done = submitCaptures(deps);
    await flushPromises();
    const requestsBeforeRetry = sidecar.requests.length;
    scheduler.advanceBy(SUBMIT_RETRY_INTERVAL_MS - 1);
    await flushPromises();
    const requestsJustBefore = sidecar.requests.length;
    scheduler.advanceBy(1);
    await flushPromises();
    sidecar.succeed("task-9", 2, 1);
    await done;

    // Assert
    expect(requestsBeforeRetry).toBe(1);
    expect(requestsJustBefore).toBe(1);
    expect(sidecar.requests).toHaveLength(2);
    expect(events).toEqual([
      { type: "submit_busy" },
      { type: "submit_started" },
      {
        type: "submit_succeeded",
        result: { orders_created: 2, orders_updated: 1 },
        at: CAPTURED_AT,
      },
    ]);
    expect(sidecar.listenerCount).toBe(0);
  });

  it("attempt limit yields sidecar_unavailable", async () => {
    // Arrange
    const { deps, sidecar, scheduler, events } = setup();
    sidecar.reply("orders.sync.submit", BUSY);

    // Act
    const done = submitCaptures(deps);
    for (let index = 0; index < SUBMIT_MAX_ATTEMPTS; index += 1) {
      await flushPromises();
      scheduler.advanceBy(SUBMIT_RETRY_INTERVAL_MS);
    }
    await done;

    // Assert
    expect(sidecar.requests).toHaveLength(SUBMIT_MAX_ATTEMPTS);
    expect(events.filter((event) => event.type === "submit_busy")).toHaveLength(
      SUBMIT_MAX_ATTEMPTS,
    );
    expect(events.at(-1)).toEqual({
      type: "submit_failed",
      reason: "sidecar_unavailable",
    });
  });

  it("task failure -32004 yields unknown_shape and other failures sidecar_unavailable", async () => {
    // Arrange
    const shape = setup();
    const other = setup();
    const refused = setup();
    refused.sidecar.reply("orders.sync.submit", {
      ok: false,
      error: { code: -32602, message: "invalid params" },
    });

    // Act
    const shapeDone = submitCaptures(shape.deps);
    const otherDone = submitCaptures(other.deps);
    await flushPromises();
    shape.sidecar.finish({
      task_id: "task-1",
      outcome: "failed",
      error: { code: -32004, message: "input_parse_error" },
    });
    other.sidecar.finish({
      task_id: "task-1",
      outcome: "failed",
      error: { code: -32002, message: "invalid_state" },
    });
    await Promise.all([shapeDone, otherDone, submitCaptures(refused.deps)]);

    // Assert
    expect(shape.events.at(-1)).toEqual({
      type: "submit_failed",
      reason: "unknown_shape",
    });
    expect(other.events.at(-1)).toEqual({
      type: "submit_failed",
      reason: "sidecar_unavailable",
    });
    expect(refused.events).toEqual([
      { type: "submit_failed", reason: "sidecar_unavailable" },
    ]);
  });

  it("a task that never finishes times out as sidecar_unavailable", async () => {
    // Arrange
    const { deps, scheduler, events } = setup();

    // Act
    const done = submitCaptures(deps);
    await flushPromises();
    scheduler.advanceBy(SUBMIT_TASK_TIMEOUT_MS);
    await done;

    // Assert
    expect(events).toEqual([
      { type: "submit_started" },
      { type: "submit_failed", reason: "sidecar_unavailable" },
    ]);
  });

  it("a finish that precedes the response, other notifications, and a bad task id are handled", async () => {
    // Arrange: the finish of task-1 arrives before the request resolves.
    const early = setup();
    const originalRequest = early.sidecar.request.bind(early.sidecar);
    jest
      .spyOn(early.sidecar, "request")
      .mockImplementation(async (method, params, options) => {
        early.sidecar.finish({ task_id: "task-0", outcome: "succeeded" });
        early.sidecar.succeed("task-1", 1, 0);
        early.sidecar.finish({ task_id: 7, outcome: "succeeded" });
        return originalRequest(method, params, options);
      });
    const malformed = setup();
    malformed.sidecar.reply("orders.sync.submit", {
      ok: true,
      result: { task: "none" },
    });

    // Act
    await submitCaptures(early.deps);
    await submitCaptures(malformed.deps);

    // Assert
    expect(early.events.at(-1)).toEqual({
      type: "submit_succeeded",
      result: { orders_created: 1, orders_updated: 0 },
      at: CAPTURED_AT,
    });
    expect(malformed.events).toEqual([
      { type: "submit_failed", reason: "sidecar_unavailable" },
    ]);
  });

  it("counts that are not integers read as zero", async () => {
    // Arrange
    const { deps, sidecar, events } = setup();

    // Act
    const done = submitCaptures(deps);
    await flushPromises();
    sidecar.finish({
      task_id: "task-1",
      outcome: "succeeded",
      result: { orders_created: "3", orders_updated: -1 },
    });
    await done;

    // Assert
    expect(events.at(-1)).toEqual({
      type: "submit_succeeded",
      result: { orders_created: 0, orders_updated: 0 },
      at: CAPTURED_AT,
    });
  });
});
