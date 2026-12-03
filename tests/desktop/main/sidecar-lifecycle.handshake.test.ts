import {
  type LifecycleState,
  projectStatus,
} from "../../../desktop/main/lifecycle-status";
import { DEFAULT_LIFECYCLE_CONFIG } from "../../../desktop/main/sidecar-lifecycle";
import { flushPromises } from "../support/fake-scheduler";
import {
  bringToReady,
  createLifecycleHarness,
  handshakeResult,
} from "../support/lifecycle-harness";

describe("SidecarLifecycle handshake", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("DEFAULT_LIFECYCLE_CONFIG equals the spec table", () => {
    // Arrange
    const config = DEFAULT_LIFECYCLE_CONFIG;

    // Act
    const backoffs = [1, 2, 3].map((attempt) =>
      config.restartBackoffMs(attempt),
    );

    // Assert
    expect(config).toMatchObject({
      handshakeTimeoutMs: 15000,
      pingIntervalMs: 10000,
      pingTimeoutMs: 5000,
      maxMissedPings: 2,
      maxRestartAttempts: 3,
      shutdownKillTimeoutMs: 3000,
      requestTimeoutMs: 30000,
    });
    expect(backoffs).toEqual([1000, 2000, 3000]);
  });

  it("start() publishes starting then handshaking", () => {
    // Arrange
    const harness = createLifecycleHarness();

    // Act
    harness.lifecycle.start();

    // Assert
    expect(harness.statuses).toEqual([
      { state: "starting", attempt: 1 },
      { state: "handshaking", attempt: 1 },
    ]);
    expect(harness.spawn).toHaveBeenCalledWith(
      "python",
      ["-m", "quicken_helper.sidecar"],
      { cwd: "app-root", windowsHide: true, shell: false },
    );
    expect(harness.current().messages[0]).toMatchObject({
      method: "system.handshake",
      params: {
        protocol_version: "1.0",
        client_name: "quicken-helper-desktop",
      },
    });
  });

  it("start() outside stopped changes nothing", () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    harness.lifecycle.start();

    // Assert
    expect(harness.spawn).toHaveBeenCalledTimes(1);
    expect(harness.states()).toEqual(["starting", "handshaking"]);
  });

  it("accepts protocol versions 1.0 and 1.4", async () => {
    // Arrange
    const versions = ["1.0", "1.4"];
    const results: unknown[] = [];

    // Act
    for (const version of versions) {
      const harness = createLifecycleHarness();
      harness.lifecycle.start();
      harness.current().respond("system.handshake", handshakeResult(version));
      await flushPromises();
      results.push(harness.lifecycle.getStatus());
    }

    // Assert
    expect(results).toEqual([
      { state: "ready", protocolVersion: "1.0", sidecarVersion: "0.1.0" },
      { state: "ready", protocolVersion: "1.4", sidecarVersion: "0.1.0" },
    ]);
  });

  it("refuses major 2 with protocol_version_mismatch", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    harness.current().respond("system.handshake", handshakeResult("2.0"));
    await flushPromises();
    harness.scheduler.advanceBy(60000);

    // Assert
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "fatal",
      reason: "protocol_version_mismatch",
      detail: "Sidecar protocol 2.0.",
    });
    expect(harness.current().methods).toContain("system.shutdown");
    expect(harness.spawn).toHaveBeenCalledTimes(1);
  });

  it("refuses error -32001 with protocol_version_mismatch", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    harness
      .current()
      .respondError("system.handshake", -32001, "protocol_version_mismatch");
    await flushPromises();
    harness.scheduler.advanceBy(60000);

    // Assert
    expect(harness.states()).toEqual(["starting", "handshaking", "fatal"]);
    expect(harness.lifecycle.getStatus()).toMatchObject({
      reason: "protocol_version_mismatch",
    });
    expect(harness.current().methods).toContain("system.shutdown");
    expect(harness.current().stdinEnded).toBe(true);
    expect(harness.spawn).toHaveBeenCalledTimes(1);
  });

  it("kills a mismatched sidecar after shutdownKillTimeoutMs", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();
    harness.current().respond("system.handshake", handshakeResult("2.1"));
    await flushPromises();

    // Act
    harness.scheduler.advanceBy(2999);
    const killsBefore = harness.current().killCount;
    harness.scheduler.advanceBy(1);

    // Assert
    expect(killsBefore).toBe(0);
    expect(harness.current().killCount).toBe(1);
  });

  it("does not kill a mismatched sidecar that exits in time", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();
    harness.current().respond("system.handshake", handshakeResult("2.1"));
    await flushPromises();

    // Act
    harness.current().exit(0);
    harness.scheduler.advanceBy(3000);

    // Assert
    expect(harness.current().killCount).toBe(0);
    expect(harness.states()).toEqual(["starting", "handshaking", "fatal"]);
  });

  it("handshake timeout at handshakeTimeoutMs and not before", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    harness.scheduler.advanceBy(14999);
    await flushPromises();
    const before = harness.lifecycle.getStatus();
    harness.scheduler.advanceBy(1);
    await flushPromises();

    // Assert
    expect(before).toEqual({ state: "handshaking", attempt: 1 });
    expect(harness.lifecycle.getStatus()).toEqual({
      state: "restarting",
      attempt: 1,
      reason: "handshake_timeout",
    });
    expect(harness.children[0]?.killCount).toBe(1);
  });

  it("process exit while handshaking enters restarting", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    harness.current().exit(1);
    await flushPromises();

    // Assert
    expect(harness.states()).toEqual(["starting", "handshaking", "restarting"]);
    expect(harness.lifecycle.getStatus()).toMatchObject({
      reason: "process_exit",
    });
  });

  it("restarts on a malformed handshake result or another handshake error", async () => {
    // Arrange
    const malformed = createLifecycleHarness();
    const failed = createLifecycleHarness();
    malformed.lifecycle.start();
    failed.lifecycle.start();

    // Act
    malformed.current().respond("system.handshake", { protocol_version: 1 });
    failed.current().respondError("system.handshake", -32603, "internal error");
    await flushPromises();

    // Assert
    expect(malformed.lifecycle.getStatus()).toMatchObject({
      state: "restarting",
      reason: "handshake_failed",
    });
    expect(failed.lifecycle.getStatus()).toMatchObject({
      state: "restarting",
      reason: "handshake_failed",
    });
  });

  it("accepts a handshake result without a method list", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    harness.current().respond("system.handshake", {
      protocol_version: "1.0",
      sidecar_version: "0.2.0",
    });
    await flushPromises();

    // Assert
    expect(harness.lifecycle.getStatus()).toMatchObject({ state: "ready" });
  });

  it("command resolution error enters fatal without spawn", () => {
    // Arrange
    const errors = ["sidecar_not_packaged", "python_not_resolved"] as const;

    // Act
    const results = errors.map((error) => {
      const harness = createLifecycleHarness({
        resolution: { ok: false, error, detail: `detail of ${error}` },
      });
      harness.lifecycle.start();
      harness.scheduler.advanceBy(60000);
      return { harness, status: harness.lifecycle.getStatus() };
    });

    // Assert
    expect(results.map((result) => result.status)).toEqual([
      {
        state: "fatal",
        reason: "sidecar_not_packaged",
        detail: "detail of sidecar_not_packaged",
      },
      {
        state: "fatal",
        reason: "python_not_resolved",
        detail: "detail of python_not_resolved",
      },
    ]);
    for (const result of results) {
      expect(result.harness.spawn).not.toHaveBeenCalled();
      expect(result.harness.states()).toEqual(["starting", "fatal"]);
    }
  });

  it("forwards standard error lines to the logger only", async () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();
    const statusCount = harness.statuses.length;

    // Act
    harness.current().stderr.write("Traceback line one\r\nline two\n");
    await flushPromises();

    // Assert
    expect(harness.logger.info).toHaveBeenCalledWith(
      "Sidecar standard error.",
      { line: "Traceback line one" },
    );
    expect(harness.logger.info).toHaveBeenCalledWith(
      "Sidecar standard error.",
      { line: "line two" },
    );
    expect(harness.statuses).toHaveLength(statusCount);
    expect(harness.lifecycle.client.pendingCount).toBe(1);
  });

  it("logs a standard input error", () => {
    // Arrange
    const harness = createLifecycleHarness();
    harness.lifecycle.start();

    // Act
    harness.current().stdin.emit("error", new Error("EPIPE"));

    // Assert
    expect(harness.logger.warn).toHaveBeenCalledWith(
      "Sidecar standard input failed.",
      { detail: "EPIPE" },
    );
  });

  it("projects every state to the SidecarStatus shape", async () => {
    // Arrange
    const states: LifecycleState[] = [
      { kind: "stopped" },
      { kind: "starting", attempt: 1 },
      { kind: "handshaking", attempt: 1 },
      {
        kind: "ready",
        protocolVersion: "1.0",
        sidecarVersion: "0.1.0",
        methods: ["system.ping"],
      },
      { kind: "degraded", missedPings: 1 },
      { kind: "restarting", attempt: 2, reason: "process_exit" },
      { kind: "fatal", reason: "restart_limit_reached", detail: "d" },
      { kind: "stopping" },
    ];
    const harness = createLifecycleHarness();

    // Act
    const keys = states.map((state) =>
      Object.keys(projectStatus(state)).sort(),
    );
    await bringToReady(harness);

    // Assert
    expect(keys).toEqual([
      ["state"],
      ["attempt", "state"],
      ["attempt", "state"],
      ["protocolVersion", "sidecarVersion", "state"],
      ["missedPings", "state"],
      ["attempt", "reason", "state"],
      ["detail", "reason", "state"],
      ["state"],
    ]);
    expect(harness.statuses.at(-1)).toEqual({
      state: "ready",
      protocolVersion: "1.0",
      sidecarVersion: "0.1.0",
    });
  });
});
