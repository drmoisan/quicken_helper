import type { GroceryTaskFinished } from "../../../../desktop/renderer/grocery/groceryApi";
import {
  createGroceryApiAdapter,
  MALFORMED_RESULT_MESSAGE,
  REQUEST_NOT_SENT_MESSAGE,
} from "../../../../desktop/renderer/grocery/groceryApiAdapter";
import {
  groceryReducer,
  INITIAL_STATE,
} from "../../../../desktop/renderer/grocery/groceryState";
import type { SidecarStatus } from "../../../../desktop/shared/ipc/bridge-api";
import { FakeQuickenHelperApi } from "../../support/fake-quicken-helper-api";
import {
  CORRECTION,
  LISTS,
  OVERRIDES,
  REPORT,
  SUMMARY,
} from "./groceryFixtures";

/** A bridge whose next `invoke` resolves with `result`. */
function bridgeAnswering(result: unknown): FakeQuickenHelperApi {
  const bridge = new FakeQuickenHelperApi();
  bridge.invoke.mockResolvedValueOnce({ ok: true, result });
  return bridge;
}

describe("createGroceryApiAdapter requests", () => {
  it("starts the analysis and returns the task id", async () => {
    // Arrange
    const bridge = bridgeAnswering({ task_id: "task-1" });
    const params = { date_from: "2026-01-01", reanalyze: false };

    // Act
    const outcome = await createGroceryApiAdapter(bridge).runAnalysis(params);

    // Assert
    expect(bridge.invoke).toHaveBeenCalledWith("grocery.analysis.run", params);
    expect(outcome).toEqual({ ok: true, result: "task-1" });
  });

  it("loads the report with its range params", async () => {
    // Arrange
    const bridge = bridgeAnswering(REPORT);
    const params = { date_from: "2026-01-01", date_to: "2026-01-31" };

    // Act
    const outcome = await createGroceryApiAdapter(bridge).getReport(params);

    // Assert
    expect(bridge.invoke).toHaveBeenCalledWith("grocery.report.get", params);
    expect(outcome).toEqual({ ok: true, result: REPORT });
  });

  it("loads the lists with empty params", async () => {
    // Arrange
    const bridge = bridgeAnswering(LISTS);

    // Act
    const outcome = await createGroceryApiAdapter(bridge).getLists();

    // Assert
    expect(bridge.invoke).toHaveBeenCalledWith("grocery.lists.get", {});
    expect(outcome).toEqual({ ok: true, result: LISTS });
  });

  it("submits a correction with its params", async () => {
    // Arrange
    const bridge = bridgeAnswering(CORRECTION);
    const params = {
      description: "Seasonal Snack Mix",
      classification: "necessary",
    } as const;

    // Act
    const outcome = await createGroceryApiAdapter(bridge).correct(params);

    // Assert
    expect(bridge.invoke).toHaveBeenCalledWith("grocery.lists.correct", params);
    expect(outcome).toEqual({ ok: true, result: CORRECTION });
  });

  it("loads the override status with empty params", async () => {
    // Arrange
    const bridge = bridgeAnswering(OVERRIDES);

    // Act
    const outcome = await createGroceryApiAdapter(bridge).getOverrideStatus();

    // Assert
    expect(bridge.invoke).toHaveBeenCalledWith("grocery.overrides.status", {});
    expect(outcome).toEqual({ ok: true, result: OVERRIDES });
  });

  it("passes a failed outcome through unchanged", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    const error = { code: -32007, message: "busy" };
    bridge.invoke.mockResolvedValueOnce({ ok: false, error });

    // Act
    const outcome = await createGroceryApiAdapter(bridge).getReport({});

    // Assert
    expect(outcome).toEqual({ ok: false, error });
  });

  it("maps a rejected invocation to internal error -32603", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.invoke.mockRejectedValueOnce(new Error("closed"));

    // Act
    const outcome = await createGroceryApiAdapter(bridge).getLists();

    // Assert
    expect(outcome).toEqual({
      ok: false,
      error: { code: -32603, message: REQUEST_NOT_SENT_MESSAGE },
    });
  });

  it("rejects a malformed result as an error state", async () => {
    // Arrange
    const malformed = {
      ...REPORT,
      totals: { ...REPORT.totals, premium: 2.45 },
    };
    const api = createGroceryApiAdapter(bridgeAnswering(malformed));

    // Act
    const outcome = await api.getReport({});
    const state = outcome.ok
      ? INITIAL_STATE
      : groceryReducer(INITIAL_STATE, {
          type: "report_failed",
          error: outcome.error,
        });

    // Assert
    expect(outcome).toEqual({
      ok: false,
      error: { code: -32603, message: MALFORMED_RESULT_MESSAGE },
    });
    expect(state.errorText).toBe(MALFORMED_RESULT_MESSAGE);
    expect(state.report).toBeNull();
  });

  it("keeps every decimal a string", async () => {
    // Arrange
    const api = createGroceryApiAdapter(bridgeAnswering(REPORT));

    // Act
    const outcome = await api.getReport({});
    const state = outcome.ok
      ? groceryReducer(INITIAL_STATE, {
          type: "report_loaded",
          report: outcome.result,
        })
      : INITIAL_STATE;
    const row = state.report?.transactions[0];
    const amounts = [
      state.report?.totals.subtotal,
      state.report?.totals.necessary,
      state.report?.totals.premium,
      state.report?.totals.discretionary,
      row?.subtotal,
      row?.necessary,
      row?.premium,
      row?.discretionary,
    ];

    // Assert
    expect(state.report?.totals.premium).toBe("2.45");
    expect(amounts).toEqual([
      "21.82",
      "15.28",
      "2.45",
      "4.09",
      "21.82",
      "15.28",
      "2.45",
      "4.09",
    ]);
    expect(amounts.every((amount) => typeof amount === "string")).toBe(true);
  });
});

describe("createGroceryApiAdapter notifications and status", () => {
  it("delivers task ends and ignores progress", () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    const received: GroceryTaskFinished[] = [];
    const stop = createGroceryApiAdapter(bridge).onTaskFinished((finished) => {
      received.push(finished);
    });

    // Act
    bridge.emitNotification({
      method: "task.progress",
      params: { task_id: "task-1", fraction: 0.5, message: "Analyzing" },
    });
    bridge.emitNotification({
      method: "task.finished",
      params: {
        task_id: "task-1",
        outcome: "succeeded",
        result: { ...SUMMARY },
      },
    });
    bridge.emitNotification({
      method: "task.finished",
      params: {
        task_id: "task-2",
        outcome: "cancelled",
        error: { code: -32006, message: "cancelled" },
      },
    });
    stop();

    // Assert
    expect(received).toEqual([
      { taskId: "task-1", outcome: "succeeded", result: SUMMARY },
      {
        taskId: "task-2",
        outcome: "cancelled",
        error: { code: -32006, message: "cancelled" },
      },
    ]);
    expect(bridge.notificationListeners.size).toBe(0);
  });

  const cases: [SidecarStatus, string][] = [
    [{ state: "ready", protocolVersion: "1.0", sidecarVersion: "0" }, "ready"],
    [{ state: "degraded", missedPings: 1 }, "ready"],
    [{ state: "fatal", reason: "python_not_resolved", detail: "" }, "fatal"],
    [{ state: "stopped" }, "starting"],
  ];

  it.each(cases)("maps the status %j to %s", async (status, expected) => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.status = status;

    // Act
    const mapped = await createGroceryApiAdapter(bridge).getStatus();

    // Assert
    expect(mapped).toBe(expected);
  });

  it("reports fatal when the status cannot be read", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.getStatus.mockRejectedValueOnce(new Error("closed"));

    // Act
    const mapped = await createGroceryApiAdapter(bridge).getStatus();

    // Assert
    expect(mapped).toBe("fatal");
  });

  it("uses only the existing bridge members and subscribes to status once", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    const accessed = new Set<string>();
    const recording = new Proxy(bridge, {
      get(target, member, receiver): unknown {
        accessed.add(String(member));
        return Reflect.get(target, member, receiver);
      },
    });
    const statuses: string[] = [];
    const api = createGroceryApiAdapter(recording);

    // Act
    const stopStatus = api.onStatusChange((status) => {
      statuses.push(status);
    });
    const stopTasks = api.onTaskFinished(() => undefined);
    await api.runAnalysis({});
    await api.getStatus();
    const listenersWhileSubscribed = bridge.statusListeners.size;
    bridge.emitStatus({ state: "starting", attempt: 1 });
    stopStatus();
    stopTasks();

    // Assert
    expect([...accessed].sort()).toEqual([
      "getStatus",
      "invoke",
      "onNotification",
      "onStatus",
    ]);
    expect(listenersWhileSubscribed).toBe(1);
    expect(statuses).toEqual(["starting"]);
    expect(bridge.statusListeners.size).toBe(0);
  });
});
