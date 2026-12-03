import { flushPromises, trackPromise } from "../support/fake-scheduler";
import {
  answerPing,
  bringToReady,
  createLifecycleHarness,
  missPing,
} from "../support/lifecycle-harness";

describe("SidecarLifecycle health", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("sends system.ping after pingIntervalMs and not before", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);

    // Act
    harness.scheduler.advanceBy(9999);
    const before = [...harness.current().methods];
    harness.scheduler.advanceBy(1);

    // Assert
    expect(before).toEqual(["system.handshake"]);
    expect(harness.current().methods).toEqual([
      "system.handshake",
      "system.ping",
    ]);
  });

  it("missed ping at pingTimeoutMs enters degraded with missedPings 1", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    harness.scheduler.advanceBy(10000);

    // Act
    harness.scheduler.advanceBy(4999);
    await flushPromises();
    const before = harness.lifecycle.getStatus();
    harness.scheduler.advanceBy(1);
    await flushPromises();

    // Assert
    expect(before).toMatchObject({ state: "ready" });
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "degraded",
      missedPings: 1,
    });
  });

  it("ok ping in degraded returns to ready", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    await missPing(harness);

    // Act
    await answerPing(harness);

    // Assert
    expect(harness.states().slice(-2)).toEqual(["degraded", "ready"]);
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "ready",
      protocolVersion: "1.0",
      sidecarVersion: "0.1.0",
    });
  });

  it("ok ping in ready publishes no status", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    const count = harness.statuses.length;

    // Act
    await answerPing(harness);
    await answerPing(harness);

    // Assert
    expect(harness.statuses).toHaveLength(count);
    expect(
      harness.current().methods.filter((m) => m === "system.ping"),
    ).toHaveLength(2);
  });

  it("second consecutive missed ping kills and restarts", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    await missPing(harness);

    // Act
    await missPing(harness);

    // Assert
    expect(harness.states().slice(-2)).toEqual(["degraded", "restarting"]);
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "restarting",
      attempt: 1,
      reason: "ping_timeout",
    });
    expect(harness.children[0]?.killCount).toBe(1);
  });

  it("unexpected exit from ready enters restarting", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);

    // Act
    harness.current().exit(3);
    await flushPromises();

    // Assert
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "restarting",
      attempt: 1,
      reason: "process_exit",
    });
    expect(harness.current().killCount).toBe(0);
  });

  it("unexpected exit from degraded enters restarting", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    await missPing(harness);

    // Act
    harness.current().exit(null);
    await flushPromises();

    // Assert
    expect(harness.states().slice(-2)).toEqual(["degraded", "restarting"]);
  });

  it("rejects pending requests with sidecar_exited on unexpected exit", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    const pending = trackPromise(
      harness.lifecycle.client.request("convert.run", {}, { timeoutMs: 30000 }),
    );

    // Act
    harness.current().exit(1);
    await flushPromises();

    // Assert
    expect(pending.value).toMatchObject({
      ok: false,
      error: { code: -32603, data: { reason: "sidecar_exited" } },
    });
  });

  it("ignores a ping answer after the sidecar exited", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    harness.scheduler.advanceBy(10000);
    const child = harness.current();

    // Act
    child.exit(1);
    child.respond("system.ping", { status: "ok" });
    await flushPromises();

    // Assert
    expect(harness.lifecycle.getStatus()).toMatchObject({
      state: "restarting",
    });
  });

  it("an error event from a running sidecar enters restarting", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    const child = harness.current();

    // Act
    child.emit("error", new Error("pipe broken"));
    child.exit(1);
    await flushPromises();

    // Assert
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "restarting",
      attempt: 1,
      reason: "spawn_error",
    });
    expect(harness.states().filter((s) => s === "restarting")).toHaveLength(1);
  });
});
