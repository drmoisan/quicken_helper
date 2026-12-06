/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, render, screen, within } from "@testing-library/react";

import { FakeQuickenHelperApi } from "../support/fake-quicken-helper-api";
import { flushPromises } from "../support/fake-scheduler";
import { App } from "../../../desktop/renderer/app";
import type { InvokeOutcome } from "../../../desktop/shared/ipc/bridge-api";
import { OVERRIDES, REPORT, SUMMARY } from "./grocery/groceryFixtures";

const CODE_BUSY = -32007;
/** The text every view shows for a busy answer starts with this sentence. */
const BUSY_SENTENCE = "Another operation is running.";
/** The methods the sidecar answers while a task is running. */
const ALWAYS_ANSWERED = new Set(["task.cancel", "system.handshake"]);
const GROCERY_TASK = "task-grocery";
const OTHER_TASK = "task-other";

/**
 * A bridge that models the busy rule of the sidecar: while a task is running, every
 * method except `task.cancel` and `system.handshake` is answered with -32007. The rule
 * is applied when a request arrives, in arrival order. As over the real bridge, an
 * answer does not reach the renderer in the step that sent the request: the test
 * delivers the answers one at a time, in arrival order, with a render between them.
 */
class BusyRuleBridge {
  readonly api = new FakeQuickenHelperApi();
  /** Every requested method, in request order. */
  readonly requests: string[] = [];
  /** Every method that was answered with -32007. */
  readonly busyAnswers: string[] = [];
  /** The answers that were decided and not yet delivered, in arrival order. */
  private readonly undelivered: (() => void)[] = [];
  /** The running task, or null when the sidecar is free. */
  private running: string | null = null;

  /**
   * @param otherTaskStartsFirst When true, another task becomes the running task just
   *   before the first `grocery.analysis.run` request arrives.
   */
  constructor(private otherTaskStartsFirst: boolean) {
    const answerDefault = this.api.invoke.getMockImplementation();
    this.api.status = {
      state: "ready",
      protocolVersion: "1.0",
      sidecarVersion: "0",
    };
    this.api.invoke.mockImplementation((method: string, params: unknown) => {
      this.requests.push(method);
      if (method === "grocery.analysis.run" && this.otherTaskStartsFirst) {
        this.otherTaskStartsFirst = false;
        this.running = OTHER_TASK;
      }
      const answered = this.decide(method, params, answerDefault);
      return new Promise<InvokeOutcome<unknown>>((resolve) => {
        this.undelivered.push(() => {
          resolve(answered);
        });
      });
    });
  }

  /** Decide the answer of a request at its arrival: busy while a task is running. */
  private decide(
    method: string,
    params: unknown,
    answerDefault:
      | ((method: string, params: unknown) => Promise<InvokeOutcome<unknown>>)
      | undefined,
  ): Promise<InvokeOutcome<unknown>> {
    if (this.running !== null && !ALWAYS_ANSWERED.has(method)) {
      this.busyAnswers.push(method);
      return Promise.resolve({
        ok: false,
        error: { code: CODE_BUSY, message: "busy" },
      });
    }
    return this.answer(method, params, answerDefault);
  }

  /**
   * Deliver the oldest undelivered answer.
   *
   * @returns False when no answer was waiting.
   */
  deliverNext(): boolean {
    const deliver = this.undelivered.shift();
    deliver?.();
    return deliver !== undefined;
  }

  /** Answer a request of a free sidecar; the analysis start makes it busy. */
  private answer(
    method: string,
    params: unknown,
    answerDefault:
      | ((method: string, params: unknown) => Promise<InvokeOutcome<unknown>>)
      | undefined,
  ): Promise<InvokeOutcome<unknown>> {
    if (method === "grocery.analysis.run") {
      this.running = GROCERY_TASK;
      return Promise.resolve({ ok: true, result: { task_id: GROCERY_TASK } });
    }
    if (method === "grocery.report.get") {
      return Promise.resolve({ ok: true, result: REPORT });
    }
    if (method === "grocery.overrides.status") {
      return Promise.resolve({ ok: true, result: OVERRIDES });
    }
    return answerDefault === undefined
      ? Promise.resolve({ ok: true, result: {} })
      : answerDefault(method, params);
  }

  /** End the running task and deliver its `task.finished` notification. */
  finishRunningTask(result: Readonly<Record<string, unknown>>): void {
    const taskId = this.running ?? "";
    this.running = null;
    this.api.emitNotification({
      method: "task.finished",
      params: { task_id: taskId, outcome: "succeeded", result },
    });
  }

  /** The number of requests of `method` so far. */
  count(method: string): number {
    return this.requests.filter((requested) => requested === method).length;
  }
}

/**
 * Deliver every waiting answer, one per render step, until no request is unanswered.
 * A delivered answer can cause further requests; they are answered in the same call.
 * A request can follow a render by one more step (the status read precedes the first
 * requests), so the call ends only after three steps in a row delivered nothing.
 */
async function settle(bridge: BusyRuleBridge, idleSteps = 0): Promise<void> {
  const step = { delivered: false };
  await act(async () => {
    await flushPromises();
    step.delivered = bridge.deliverNext();
    await flushPromises();
  });
  if (step.delivered) {
    await settle(bridge);
  } else if (idleSteps < 2) {
    await settle(bridge, idleSteps + 1);
  }
}

/** Render the application over `bridge` and let the start-up requests settle. */
async function renderApp(bridge: BusyRuleBridge): Promise<void> {
  Reflect.set(window, "quickenHelper", bridge.api);
  render(<App title="Quicken Helper" />);
  await settle(bridge);
}

// App-level tests of the start-up order: the analysis task must not make the sidecar
// busy while a start-up read of any view is unanswered.
describe("App start-up with the busy rule", () => {
  afterEach(() => {
    cleanup();
    Reflect.deleteProperty(window, "quickenHelper");
    jest.resetAllMocks();
  });

  it("no view shows a busy error after start-up", async () => {
    // Arrange
    const bridge = new BusyRuleBridge(false);
    await renderApp(bridge);

    // Act
    act(() => {
      bridge.finishRunningTask({ ...SUMMARY });
    });
    await settle(bridge);

    // Assert
    const main = screen.getByRole("main");
    const matchList = bridge.requests.indexOf("orders.match.list");
    const analysisRun = bridge.requests.indexOf("grocery.analysis.run");
    expect(matchList).toBeGreaterThanOrEqual(0);
    expect(analysisRun).toBeGreaterThan(matchList);
    expect(bridge.busyAnswers).toEqual([]);
    expect(main.textContent).not.toContain(BUSY_SENTENCE);
    expect(screen.getByRole("region", { name: "Orders" })).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Grocery Report" }),
    ).toBeInTheDocument();
  });

  it("the analysis start waits when another task is running", async () => {
    // Arrange
    const bridge = new BusyRuleBridge(true);
    await renderApp(bridge);
    const grocery = within(
      screen.getByRole("region", { name: "Grocery Report" }),
    );
    const startsWhileBusy = bridge.count("grocery.analysis.run");
    const alertsWhileBusy = grocery.queryAllByRole("alert").length;

    // Act
    act(() => {
      bridge.finishRunningTask({});
    });
    await settle(bridge);

    // Assert
    expect(bridge.busyAnswers).toEqual(["grocery.analysis.run"]);
    expect(startsWhileBusy).toBe(1);
    expect(alertsWhileBusy).toBe(0);
    expect(bridge.count("grocery.analysis.run")).toBe(2);
    expect(grocery.queryAllByRole("alert")).toHaveLength(0);
  });
});
