/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";

import type {
  GroceryServiceStatus,
  GroceryTaskFinished,
} from "../../../../desktop/renderer/grocery/groceryApi";
import {
  ANALYSIS_OFF_TEXT,
  ANALYZING_TEXT,
  GroceryReportView,
  STARTING_TEXT,
} from "../../../../desktop/renderer/grocery/GroceryReportView";
import {
  BUSY_TEXT,
  CORRECTION_APPLIED_TEXT,
  FATAL_TEXT,
} from "../../../../desktop/renderer/grocery/groceryState";
import { MISMATCH_TEXT } from "../../../../desktop/renderer/grocery/GroceryTransactionRows";
import { FakeGroceryApi } from "./fakeGroceryApi";
import {
  DISABLED_SUMMARY,
  OVERRIDES,
  REPORT,
  SUMMARY,
  TRANSACTION_MISMATCH,
  TRANSACTION_OK,
} from "./groceryFixtures";

const BUSY = { code: -32007, message: "busy" };

/** Let the pending promise chains of one request-answer-render step settle inside `act`. */
async function settleRound(): Promise<void> {
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();
  });
}

/**
 * Let pending promise chains settle. The open takes three steps: the status read, the
 * two start-up reads, and the analysis start that follows their answers.
 */
async function settle(): Promise<void> {
  await settleRound();
  await settleRound();
  await settleRound();
}

/** Render the view over `api` and let the open requests settle. */
async function renderView(api: FakeGroceryApi): Promise<{
  rerender: () => void;
  unmount: () => void;
}> {
  const view = render(<GroceryReportView api={api} />);
  await settle();
  return {
    rerender: () => {
      view.rerender(<GroceryReportView api={api} />);
    },
    unmount: view.unmount,
  };
}

/** Deliver the end of a task through the fake and let pending promise chains settle. */
async function finish(
  api: FakeGroceryApi,
  finished: GroceryTaskFinished,
): Promise<void> {
  act(() => {
    api.finish(finished);
  });
  await settle();
}

/** Deliver a status through the fake and let pending promise chains settle. */
async function emitStatus(
  api: FakeGroceryApi,
  status: GroceryServiceStatus,
): Promise<void> {
  act(() => {
    api.emitStatus(status);
  });
  await settle();
}

/** Click the button named `name` and let pending promise chains settle. */
async function click(name: string): Promise<void> {
  fireEvent.click(screen.getByRole("button", { name }));
  await settle();
}

/** The end of the analysis task with a completed summary. */
const COMPLETED: GroceryTaskFinished = {
  taskId: "task-1",
  outcome: "succeeded",
  result: SUMMARY,
};

// Component tests of the grocery report view over a fake port with manual emitters.
describe("GroceryReportView", () => {
  afterEach(() => {
    cleanup();
    jest.resetAllMocks();
  });

  it("invokes grocery.analysis.run once on open across a re-render", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    const view = await renderView(api);

    // Act
    view.rerender();
    await emitStatus(api, "ready");
    view.rerender();
    await settle();

    // Assert
    expect(api.runAnalysis).toHaveBeenCalledTimes(1);
    expect(api.runAnalysis).toHaveBeenCalledWith({});
    expect(screen.getByText(ANALYZING_TEXT)).toBeInTheDocument();
  });

  it("waits for a ready sidecar before it starts the analysis", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    api.status = "starting";
    await renderView(api);
    const callsWhileStarting = api.runAnalysis.mock.calls.length;
    const startingShown = screen.queryByText(STARTING_TEXT) !== null;

    // Act
    await emitStatus(api, "ready");

    // Assert
    expect(callsWhileStarting).toBe(0);
    expect(startingShown).toBe(true);
    expect(api.runAnalysis).toHaveBeenCalledTimes(1);
    expect(screen.queryByText(STARTING_TEXT)).toBeNull();
  });

  it("requests grocery.report.get immediately and again after the task finishes", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    await renderView(api);
    const callsOnOpen = api.getReport.mock.calls.length;
    const reportOrder = api.getReport.mock.invocationCallOrder[0] ?? 0;
    const analysisOrder = api.runAnalysis.mock.invocationCallOrder[0] ?? 0;

    // Act
    await finish(api, COMPLETED);

    // Assert
    expect(callsOnOpen).toBe(1);
    expect(reportOrder).toBeLessThan(analysisOrder);
    expect(api.getReport).toHaveBeenCalledTimes(2);
    expect(api.getReport).toHaveBeenLastCalledWith({});
    expect(
      screen.getByText(
        "Analyzed 2 item(s) in 1 transaction(s); 1 flagged for review; 0 mismatch(es).",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText(ANALYZING_TEXT)).toBeNull();
  });

  it("requests the report again after a busy answer when the task finishes", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    api.getReport.mockResolvedValueOnce({ ok: false, error: BUSY });
    await renderView(api);
    const totalsWhileBusy = screen.queryByLabelText("Grocery totals");
    const alertsWhileBusy = screen.queryAllByRole("alert").length;

    // Act
    await finish(api, COMPLETED);

    // Assert
    expect(totalsWhileBusy).toBeNull();
    expect(alertsWhileBusy).toBe(0);
    expect(api.getReport).toHaveBeenCalledTimes(2);
    expect(screen.getByLabelText("Grocery totals")).toBeInTheDocument();
  });

  it("renders the four totals as the decimal strings received", async () => {
    // Arrange
    const api = new FakeGroceryApi();

    // Act
    await renderView(api);

    // Assert
    const totals = within(screen.getByLabelText("Grocery totals"));
    const values = totals
      .getAllByRole("definition")
      .map((element) => element.textContent);
    const terms = totals
      .getAllByRole("term")
      .map((element) => element.textContent);
    expect(terms).toEqual([
      "Subtotal",
      "Necessary",
      "Premium",
      "Discretionary",
    ]);
    expect(values).toEqual(["21.82", "15.28", "2.45", "4.09"]);
  });

  it("expands a transaction row to its items with classification, source tag, baseline source, and flags", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    await renderView(api);
    const row = "2026-01-05 Synthetic Grocer";
    const itemsBefore = screen.queryByLabelText(`Items of ${row}`);

    // Act
    await click(row);

    // Assert
    const items = within(screen.getByLabelText(`Items of ${row}`))
      .getAllByRole("listitem")
      .map((element) => element.textContent);
    expect(itemsBefore).toBeNull();
    expect(screen.getByRole("button", { name: row })).toHaveAttribute(
      "aria-expanded",
      "true",
    );
    expect(items).toHaveLength(2);
    expect(items[0]).toContain(
      "Large Eggs 12 ct Classification: necessary Source: List Baseline: bls Flags: none",
    );
    expect(items[1]).toContain(
      "Seasonal Snack Mix Classification: discretionary Source: Judgment Baseline: none Flags: review, low_confidence",
    );
  });

  it("renders a mismatch row as an error", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    api.getReport.mockResolvedValue({
      ok: true,
      result: {
        ...REPORT,
        transactions: [TRANSACTION_OK, TRANSACTION_MISMATCH],
      },
    });

    // Act
    await renderView(api);

    // Assert
    const alerts = screen.getAllByRole("alert");
    const rows = within(
      screen.getByLabelText("Grocery transactions"),
    ).getAllByRole("listitem");
    expect(alerts).toHaveLength(1);
    expect(alerts[0]).toHaveTextContent(MISMATCH_TEXT);
    expect(rows[1]).toContainElement(alerts[0] ?? null);
    expect(rows[1]).toHaveTextContent("Discretionary: 2.99");
    expect(rows[0]).not.toHaveTextContent(MISMATCH_TEXT);
  });

  it("submits grocery.lists.correct from the item correction control", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    await renderView(api);
    await finish(api, COMPLETED);
    await click("2026-01-05 Synthetic Grocer");

    // Act
    await click("Mark Seasonal Snack Mix as necessary");

    // Assert
    expect(api.correct).toHaveBeenCalledTimes(1);
    expect(api.correct).toHaveBeenCalledWith({
      description: "Seasonal Snack Mix",
      classification: "necessary",
    });
    expect(screen.getByText(CORRECTION_APPLIED_TEXT)).toBeInTheDocument();
    expect(
      screen.getByRole("button", {
        name: "Mark Large Eggs 12 ct as discretionary",
      }),
    ).toBeEnabled();
  });

  it("shows the error of a rejected correction and disables the control while analyzing", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    api.correct.mockResolvedValueOnce({ ok: false, error: BUSY });
    await renderView(api);
    await click("2026-01-05 Synthetic Grocer");
    const control = "Mark Seasonal Snack Mix as necessary";
    const disabledWhileAnalyzing = screen
      .getByRole("button", { name: control })
      .hasAttribute("disabled");
    await finish(api, COMPLETED);

    // Act
    await click(control);

    // Assert
    expect(disabledWhileAnalyzing).toBe(true);
    expect(screen.getByRole("alert")).toHaveTextContent(BUSY_TEXT);
    expect(screen.queryByText(CORRECTION_APPLIED_TEXT)).toBeNull();
  });

  it("shows override status from grocery.overrides.status", async () => {
    // Arrange
    const api = new FakeGroceryApi();

    // Act
    await renderView(api);

    // Assert
    const panel = within(
      screen.getByRole("region", { name: "Baseline override table" }),
    );
    expect(api.getOverrideStatus).toHaveBeenCalledTimes(1);
    expect(panel.getByText(`Path: ${OVERRIDES.path}`)).toBeInTheDocument();
    expect(panel.getByText("Override entries loaded: 2")).toBeInTheDocument();
  });

  it("requests the override status again after a busy answer", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    api.getOverrideStatus.mockResolvedValueOnce({ ok: false, error: BUSY });
    await renderView(api);
    const notLoaded = screen.queryByText(
      "The override table status is not loaded.",
    );

    // Act
    await finish(api, COMPLETED);

    // Assert
    expect(notLoaded).not.toBeNull();
    expect(api.getOverrideStatus).toHaveBeenCalledTimes(2);
    expect(screen.getByText("Override entries loaded: 2")).toBeInTheDocument();
  });

  it("shows that analysis is turned off when the finished status is disabled", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    await renderView(api);

    // Act
    await finish(api, {
      taskId: "task-1",
      outcome: "succeeded",
      result: DISABLED_SUMMARY,
    });

    // Assert
    expect(screen.getByText(ANALYSIS_OFF_TEXT)).toBeInTheDocument();
    expect(screen.queryByText(ANALYZING_TEXT)).toBeNull();
    expect(screen.queryByText(/^Analyzed /)).toBeNull();
    expect(api.getReport).toHaveBeenCalledTimes(1);
  });

  it("shows the error when the analysis request is rejected", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    api.runAnalysis.mockResolvedValueOnce({
      ok: false,
      error: { code: -32002, message: "storage is not available" },
    });

    // Act
    await renderView(api);

    // Assert
    expect(screen.getByRole("alert")).toHaveTextContent(
      "storage is not available",
    );
    expect(screen.queryByText(ANALYZING_TEXT)).toBeNull();
  });

  it("starts the analysis again after a busy answer when a task finishes", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    api.runAnalysis.mockResolvedValueOnce({ ok: false, error: BUSY });
    await renderView(api);
    const callsWhileBusy = api.runAnalysis.mock.calls.length;
    const alertsWhileBusy = screen.queryAllByRole("alert").length;
    const analyzingWhileBusy = screen.queryByText(ANALYZING_TEXT);

    // Act
    await finish(api, { taskId: "task-9", outcome: "succeeded" });

    // Assert
    expect(callsWhileBusy).toBe(1);
    expect(alertsWhileBusy).toBe(0);
    expect(analyzingWhileBusy).toBeNull();
    expect(api.runAnalysis).toHaveBeenCalledTimes(2);
    expect(screen.queryAllByRole("alert")).toHaveLength(0);
    expect(screen.getByText(ANALYZING_TEXT)).toBeInTheDocument();
  });

  it("shows a report error and the fatal status text", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    api.getReport.mockResolvedValueOnce({
      ok: false,
      error: { code: -32002, message: "storage is not available" },
    });
    await renderView(api);
    const reportError = screen.getByRole("alert").textContent;

    // Act
    await emitStatus(api, "fatal");

    // Assert
    expect(reportError).toBe("storage is not available");
    expect(screen.getAllByText(FATAL_TEXT).length).toBeGreaterThan(0);
  });

  it("offers no export control", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    await renderView(api);
    await finish(api, COMPLETED);
    await click("2026-01-05 Synthetic Grocer");

    // Act
    const names = screen
      .getAllByRole("button")
      .map((button) => button.textContent);
    const view = screen.getByRole("region", { name: "Grocery Report" });

    // Assert
    expect(names).toEqual([
      "2026-01-05 Synthetic Grocer",
      "Mark Large Eggs 12 ct as discretionary",
      "Mark Seasonal Snack Mix as necessary",
    ]);
    expect(view.textContent).not.toMatch(/export/i);
    expect(screen.queryAllByRole("link")).toHaveLength(0);
    expect(screen.queryAllByRole("status")).toHaveLength(0);
    expect(screen.queryAllByRole("tab")).toHaveLength(0);
  });

  it("unsubscribes on unmount and ignores a late status read", async () => {
    // Arrange
    const api = new FakeGroceryApi();
    let resolveStatus: (status: GroceryServiceStatus) => void = () => undefined;
    api.getStatus.mockReturnValueOnce(
      new Promise<GroceryServiceStatus>((resolve) => {
        resolveStatus = resolve;
      }),
    );
    const view = await renderView(api);
    const subscribed = api.statusListeners.size;

    // Act
    view.unmount();
    resolveStatus("ready");
    await settle();

    // Assert
    expect(subscribed).toBe(1);
    expect(api.statusListeners.size).toBe(0);
    expect(api.taskListeners.size).toBe(0);
    expect(api.runAnalysis).not.toHaveBeenCalled();
  });
});
