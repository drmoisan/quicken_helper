/**
 * @jest-environment jsdom
 */
import { FakeQuickenHelperApi } from "../../support/fake-quicken-helper-api";
import {
  getQuickenHelperApi,
  hasQuickenHelperApi,
  QuickenHelperClient,
} from "../../../../desktop/renderer/api/quicken-helper-client";

describe("quicken-helper-client", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("throws naming window.quickenHelper when the bridge is absent", () => {
    // Arrange
    const globals: unknown[] = [
      window,
      {},
      { quickenHelper: { invoke: 1 } },
      null,
    ];

    // Act
    const attempts = globals.map(
      (globalObject) => () => getQuickenHelperApi(globalObject),
    );

    // Assert
    for (const attempt of attempts) {
      expect(attempt).toThrow("window.quickenHelper");
    }
    expect(globals.map(hasQuickenHelperApi)).toEqual([
      false,
      false,
      false,
      false,
    ]);
  });

  it("returns the bridge when it is present", () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    const globalObject = { quickenHelper: api };

    // Act
    const found = getQuickenHelperApi(globalObject);

    // Assert
    expect(found).toBe(api);
    expect(hasQuickenHelperApi(globalObject)).toBe(true);
  });

  it("call returns the invoke outcome", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    const outcome = {
      ok: true as const,
      result: { qif: [], excel: [] },
    };
    api.invoke.mockResolvedValueOnce(outcome);
    const client = new QuickenHelperClient(api);

    // Act
    const result = await client.call("match.categories.list", {});

    // Assert
    expect(result).toBe(outcome);
    expect(api.invoke).toHaveBeenCalledWith("match.categories.list", {});
  });

  it("narrows task.progress and task.finished notifications", () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    const client = new QuickenHelperClient(api);
    const progress = jest.fn();
    const finished = jest.fn();
    const offProgress = client.onTaskProgress(progress);
    client.onTaskFinished(finished);
    const progressParams = { task_id: "t", fraction: 0.5, message: "Reading" };
    const finishedParams = {
      task_id: "t",
      outcome: "succeeded" as const,
      result: {},
    };

    // Act
    api.emitNotification({ method: "task.progress", params: progressParams });
    api.emitNotification({ method: "task.finished", params: finishedParams });
    offProgress();
    api.emitNotification({ method: "task.progress", params: progressParams });

    // Assert
    expect(progress.mock.calls).toEqual([[progressParams]]);
    expect(finished.mock.calls).toEqual([[finishedParams]]);
  });

  it("fires onInFlightTasksCancelled once on restarting and not for other states", () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    const client = new QuickenHelperClient(api);
    const cancelled = jest.fn();
    client.onInFlightTasksCancelled(cancelled);

    // Act
    api.emitStatus({
      state: "ready",
      protocolVersion: "1.0",
      sidecarVersion: "0.1.0",
    });
    api.emitStatus({ state: "degraded", missedPings: 1 });
    api.emitStatus({ state: "restarting", attempt: 1, reason: "ping_timeout" });
    api.emitStatus({ state: "restarting", attempt: 1, reason: "ping_timeout" });
    const afterFirstRestart = cancelled.mock.calls.length;
    api.emitStatus({ state: "starting", attempt: 2 });
    api.emitStatus({
      state: "fatal",
      reason: "restart_limit_reached",
      detail: "d",
    });

    // Assert
    expect(afterFirstRestart).toBe(1);
    expect(cancelled).toHaveBeenCalledTimes(1);
  });
});
