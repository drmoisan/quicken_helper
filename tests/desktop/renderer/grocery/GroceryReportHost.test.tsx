/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, render, screen } from "@testing-library/react";

import { GroceryReportHost } from "../../../../desktop/renderer/grocery/GroceryReportHost";
import { FakeQuickenHelperApi } from "../../support/fake-quicken-helper-api";
import { OVERRIDES, REPORT } from "./groceryFixtures";

/** Let the pending promise chains of one request-answer-render step settle inside `act`. */
async function settleRound(): Promise<void> {
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();
  });
}

afterEach(() => {
  cleanup();
  Reflect.deleteProperty(window, "quickenHelper");
  jest.resetAllMocks();
});

describe("GroceryReportHost", () => {
  it("renders nothing outside the desktop shell", () => {
    // Arrange / Act
    const { container } = render(<GroceryReportHost />);

    // Assert
    expect(container).toBeEmptyDOMElement();
  });

  it("renders the grocery report over the bridge with one status listener", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.status = {
      state: "ready",
      protocolVersion: "1.0",
      sidecarVersion: "0",
    };
    bridge.invoke.mockImplementation((method: string) => {
      // Answer each open request with its fixture result.
      if (method === "grocery.report.get") {
        return Promise.resolve({ ok: true, result: REPORT });
      }
      if (method === "grocery.overrides.status") {
        return Promise.resolve({ ok: true, result: OVERRIDES });
      }
      return Promise.resolve({ ok: true, result: { task_id: "task-1" } });
    });
    Reflect.set(window, "quickenHelper", bridge);

    // Act
    render(<GroceryReportHost />);
    // One round per step of the open: the status read, the two start-up reads, and the
    // analysis start that follows their answers.
    await settleRound();
    await settleRound();
    await settleRound();

    // Assert
    const methods = bridge.invoke.mock.calls.map(([method]) => method);
    expect(
      screen.getByRole("region", { name: "Grocery Report" }),
    ).toBeInTheDocument();
    expect(methods).toEqual([
      "grocery.report.get",
      "grocery.overrides.status",
      "grocery.analysis.run",
    ]);
    expect(screen.getByLabelText("Grocery totals")).toHaveTextContent("21.82");
    expect(bridge.statusListeners.size).toBe(1);
  });
});
