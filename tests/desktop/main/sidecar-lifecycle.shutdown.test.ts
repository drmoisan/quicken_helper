import { flushPromises, trackPromise } from "../support/fake-scheduler";
import {
  bringToReady,
  createLifecycleHarness,
  handshakeResult,
  missPing,
} from "../support/lifecycle-harness";

describe("SidecarLifecycle shutdown", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("stop() during ready", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);

    // Act
    const stopping = trackPromise(harness.lifecycle.stop());
    await flushPromises();
    const settledBeforeExit = stopping.settled;
    harness.current().exit(0);
    await flushPromises();

    // Assert
    expect(harness.current().methods.at(-1)).toBe("system.shutdown");
    expect(harness.current().stdinEnded).toBe(true);
    expect(settledBeforeExit).toBe(false);
    expect(stopping.settled).toBe(true);
    expect(harness.states().slice(-2)).toEqual(["stopping", "stopped"]);
  });

  it("stop() from a status listener during stopping resolves at once", async () => {
    // Arrange
    const reentrant: Promise<void>[] = [];
    const harness = createLifecycleHarness({
      onStatus: (status) => {
        if (status.state === "stopping") {
          reentrant.push(harness.lifecycle.stop());
        }
      },
    });
    harness.lifecycle.start();
    harness.current().exit(1);
    await flushPromises();

    // Act
    const outer = trackPromise(harness.lifecycle.stop());
    const inner = reentrant.map((promise) => trackPromise(promise));
    await flushPromises();

    // Assert
    expect(inner).toHaveLength(1);
    expect(inner.at(0)?.settled).toBe(true);
    expect(outer.settled).toBe(true);
    expect(harness.states().slice(-3)).toEqual([
      "restarting",
      "stopping",
      "stopped",
    ]);
  });

  it("stop() from a status listener during starting does not spawn", async () => {
    // Arrange
    const reentrant: Promise<void>[] = [];
    const harness = createLifecycleHarness({
      onStatus: (status) => {
        if (status.state === "starting") {
          reentrant.push(harness.lifecycle.stop());
        }
      },
    });

    // Act
    harness.lifecycle.start();
    const stopped = reentrant.map((promise) => trackPromise(promise));
    await flushPromises();

    // Assert
    expect(stopped.at(0)?.settled).toBe(true);
    expect(harness.spawn).not.toHaveBeenCalled();
    expect(harness.states()).toEqual(["starting", "stopping", "stopped"]);
    expect(harness.lifecycle.getStatus()).toEqual({ state: "stopped" });
  });

  it("does not kill a sidecar that exits within shutdownKillTimeoutMs", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    void harness.lifecycle.stop();

    // Act
    harness.scheduler.advanceBy(2999);
    harness.current().exit(0);
    harness.scheduler.advanceBy(10000);
    await flushPromises();

    // Assert
    expect(harness.current().killCount).toBe(0);
    expect(harness.lifecycle.getStatus()).toEqual({ state: "stopped" });
  });

  it("kills a sidecar that does not exit after shutdownKillTimeoutMs", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    const stopping = trackPromise(harness.lifecycle.stop());

    // Act
    harness.scheduler.advanceBy(2999);
    await flushPromises();
    const before = {
      kills: harness.current().killCount,
      settled: stopping.settled,
    };
    harness.scheduler.advanceBy(1);
    await flushPromises();

    // Assert
    expect(before).toEqual({ kills: 0, settled: false });
    expect(harness.current().killCount).toBe(1);
    expect(stopping.settled).toBe(true);
    expect(harness.lifecycle.getStatus()).toEqual({ state: "stopped" });
  });

  it("stop() during degraded", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    await missPing(harness);

    // Act
    void harness.lifecycle.stop();
    harness.current().exit(0);
    await flushPromises();
    harness.scheduler.advanceBy(60000);
    await flushPromises();

    // Assert
    expect(harness.states().slice(-3)).toEqual([
      "degraded",
      "stopping",
      "stopped",
    ]);
    expect(harness.current().methods).toContain("system.shutdown");
  });

  it("stop() during handshaking", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    void harness.lifecycle.stop();
    harness.current().exit(0);
    await flushPromises();
    harness.scheduler.advanceBy(15000);
    await flushPromises();

    // Assert
    expect(harness.states()).toEqual([
      "starting",
      "handshaking",
      "stopping",
      "stopped",
    ]);
    expect(harness.spawn).toHaveBeenCalledTimes(1);
  });

  it("ignores a late handshake answer after stop()", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();
    void harness.lifecycle.stop();

    // Act
    harness.current().respond("system.handshake", handshakeResult());
    await flushPromises();

    // Assert
    expect(harness.lifecycle.getStatus()).toEqual({ state: "stopping" });
  });

  it("stop() during restarting", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);
    const exited = harness.current();
    exited.exit(1);
    await flushPromises();
    const writes = exited.written.length;

    // Act
    await harness.lifecycle.stop();
    harness.scheduler.advanceBy(60000);

    // Assert
    expect(harness.states().slice(-3)).toEqual([
      "restarting",
      "stopping",
      "stopped",
    ]);
    expect(exited.written).toHaveLength(writes);
    expect(harness.spawn).toHaveBeenCalledTimes(1);
  });

  it("second stop() while stopping sends no second system.shutdown", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    await bringToReady(harness);

    // Act
    const first = harness.lifecycle.stop();
    const second = harness.lifecycle.stop();
    harness.current().exit(0);
    await flushPromises();

    // Assert
    expect(second).toBe(first);
    expect(
      harness.current().methods.filter((m) => m === "system.shutdown"),
    ).toHaveLength(1);
  });

  it("stop() from fatal enters stopped", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();
    harness.current().respond("system.handshake", handshakeResult("2.0"));
    await flushPromises();

    // Act
    await harness.lifecycle.stop();
    harness.scheduler.advanceBy(60000);

    // Assert
    expect(harness.states().slice(-2)).toEqual(["fatal", "stopped"]);
    expect(harness.current().killCount).toBe(1);
  });

  it("stop() from fatal without a process enters stopped", async () => {
    // Arrange
    const harness = createLifecycleHarness({
      resolution: { ok: false, error: "sidecar_not_packaged", detail: "d" },
    });
    harness.lifecycle.start();

    // Act
    await harness.lifecycle.stop();

    // Assert
    expect(harness.states()).toEqual(["starting", "fatal", "stopped"]);
  });

  it("stop() when stopped changes nothing", async () => {
    // Arrange
    const harness = createLifecycleHarness();

    // Act
    await harness.lifecycle.stop();

    // Assert
    expect(harness.statuses).toEqual([]);
  });

  it("a request after stop resolves with write_failed", async () => {
    // Arrange
    const harness = createLifecycleHarness();

    // Act
    const outcome = await harness.lifecycle.client.request(
      "convert.run",
      {},
      { timeoutMs: 1000 },
    );

    // Assert
    expect(outcome).toMatchObject({
      ok: false,
      error: { data: { reason: "write_failed" } },
    });
  });
});
