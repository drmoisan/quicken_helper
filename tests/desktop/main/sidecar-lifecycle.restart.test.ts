import { flushPromises } from "../support/fake-scheduler";
import {
  answerPing,
  createLifecycleHarness,
  handshakeResult,
  type LifecycleHarness,
} from "../support/lifecycle-harness";

/** Answer the handshake of the current child, leaving the lifecycle ready. */
async function handshake(harness: LifecycleHarness): Promise<void> {
  harness.current().respond("system.handshake", handshakeResult());
  await flushPromises();
}

/** Make the current child exit and let the lifecycle react. */
async function exitCurrent(harness: LifecycleHarness): Promise<void> {
  harness.current().exit(1);
  await flushPromises();
}

describe("SidecarLifecycle restart", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("spawn error enters restarting", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    harness.current().emit("error", new Error("spawn python ENOENT"));
    await flushPromises();

    // Assert
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "restarting",
      attempt: 1,
      reason: "spawn_error",
    });
  });

  it("spawn throwing synchronously enters restarting", () => {
    // Arrange
    const harness = createLifecycleHarness({ spawnThrows: true });

    // Act
    harness.lifecycle.start();

    // Assert
    expect(harness.states()).toEqual(["starting", "restarting"]);
    expect(harness.lifecycle.getStatus()).toMatchObject({
      reason: "spawn_error",
    });
  });

  it("backs off 1000, 2000, 3000 ms before each attempt", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();
    const observed: { before: number; after: number; status: unknown }[] = [];

    // Act
    for (const backoff of [1000, 2000, 3000]) {
      await exitCurrent(harness);
      harness.scheduler.advanceBy(backoff - 1);
      const before = harness.spawn.mock.calls.length;
      harness.scheduler.advanceBy(1);
      observed.push({
        before,
        after: harness.spawn.mock.calls.length,
        status: harness.statuses.at(-2),
      });
    }

    // Assert
    expect(observed).toEqual([
      { before: 1, after: 2, status: { state: "starting", attempt: 2 } },
      { before: 2, after: 3, status: { state: "starting", attempt: 3 } },
      { before: 3, after: 4, status: { state: "starting", attempt: 4 } },
    ]);
  });

  it("fatal restart_limit_reached after the third restart attempt", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    for (const backoff of [1000, 2000, 3000]) {
      await exitCurrent(harness);
      harness.scheduler.advanceBy(backoff);
    }
    await exitCurrent(harness);
    harness.scheduler.advanceBy(60000);

    // Assert
    expect(harness.spawn).toHaveBeenCalledTimes(4);
    expect(harness.lifecycle.getStatus()).toMatchObject({
      state: "fatal",
      reason: "restart_limit_reached",
    });
    expect(
      harness.statuses.filter((status) => status.state === "restarting"),
    ).toHaveLength(3);
  });

  it("handshake timeout after the third attempt enters fatal", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    for (const backoff of [1000, 2000, 3000]) {
      harness.scheduler.advanceBy(15000);
      await flushPromises();
      harness.scheduler.advanceBy(backoff);
    }
    harness.scheduler.advanceBy(15000);
    await flushPromises();

    // Assert
    expect(harness.spawn).toHaveBeenCalledTimes(4);
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "fatal",
      reason: "restart_limit_reached",
      detail: "Last failure: handshake_timeout. No handshake response.",
    });
    expect(harness.current().killCount).toBe(1);
  });

  it("spawn throwing on every attempt ends in fatal", () => {
    // Arrange
    const harness = createLifecycleHarness({ spawnThrows: true });

    // Act
    harness.lifecycle.start();
    harness.scheduler.advanceBy(1000);
    harness.scheduler.advanceBy(2000);
    harness.scheduler.advanceBy(3000);

    // Assert
    expect(harness.lifecycle.getStatus()).toMatchObject({
      state: "fatal",
      reason: "restart_limit_reached",
    });
  });

  it("records a non-Error spawn failure as text", () => {
    // Arrange
    const harness = createLifecycleHarness({
      spawnThrows: true,
      spawnError: "spawn denied",
    });

    // Act
    harness.lifecycle.start();
    harness.scheduler.advanceBy(1000);
    harness.scheduler.advanceBy(2000);
    harness.scheduler.advanceBy(3000);

    // Assert
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "fatal",
      reason: "restart_limit_reached",
      detail: "Last failure: spawn_error. spawn denied",
    });
  });

  it("handshake success does not reset the counter", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    for (const backoff of [1000, 2000, 3000]) {
      await handshake(harness);
      await exitCurrent(harness);
      harness.scheduler.advanceBy(backoff);
    }
    await handshake(harness);
    await exitCurrent(harness);

    // Assert
    expect(harness.lifecycle.getStatus()).toMatchObject({
      state: "fatal",
      reason: "restart_limit_reached",
    });
  });

  it("first ok ping resets the counter", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();
    for (const backoff of [1000, 2000]) {
      await handshake(harness);
      await exitCurrent(harness);
      harness.scheduler.advanceBy(backoff);
    }
    await handshake(harness);

    // Act
    await answerPing(harness);
    await exitCurrent(harness);

    // Assert
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "restarting",
      attempt: 1,
      reason: "process_exit",
    });
  });

  it("logs transitions at info, restarts at warn, and fatal at error", async () => {
    // Arrange
    const harness = createLifecycleHarness({
      config: { maxRestartAttempts: 1 },
    });
    harness.lifecycle.start();

    // Act
    await exitCurrent(harness);
    harness.scheduler.advanceBy(1000);
    await exitCurrent(harness);

    // Assert
    expect(harness.logger.info).toHaveBeenCalledWith("Sidecar state changed.", {
      from: "stopped",
      to: "starting",
    });
    expect(harness.logger.warn).toHaveBeenCalledWith(
      "Restarting the sidecar.",
      {
        attempt: 1,
        reason: "process_exit",
      },
    );
    expect(harness.logger.error).toHaveBeenCalledWith(
      "The sidecar entered a fatal state.",
      expect.objectContaining({ reason: "restart_limit_reached" }),
    );
    const transitions = harness.logger.info.mock.calls.filter(
      (call: unknown[]) => call[0] === "Sidecar state changed.",
    );
    expect(transitions).toHaveLength(harness.statuses.length);
  });
});
