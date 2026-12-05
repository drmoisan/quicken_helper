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

import { CostSummary } from "../../../../desktop/renderer/categorize/CostSummary";
import { flushPromises } from "../../support/fake-scheduler";
import {
  costSummary,
  createFakeCategorizeApi,
  failed,
  preciseCost,
} from "./categorizeFixtures";

describe("CostSummary", () => {
  afterEach(() => {
    cleanup();
    jest.resetAllMocks();
  });

  it("renders run and total cost strings verbatim", async () => {
    // Arrange
    const api = createFakeCategorizeApi();

    // Act
    render(<CostSummary api={api} />);
    await act(flushPromises);

    // Assert
    const rows = within(
      screen.getByRole("table", { name: "Categorization runs" }),
    ).getAllByRole("row");
    expect(rows).toHaveLength(3);
    expect(rows[2]).toHaveTextContent("0.021760");
    expect(rows[2]).toHaveTextContent("synthetic-model-1");
    // The total keeps every digit: a number conversion would change the text.
    expect(screen.getByText(preciseCost)).toBeVisible();
    expect(String(Number(preciseCost))).not.toBe(preciseCost);
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("renders Unpriced for a null cost", async () => {
    // Arrange
    const api = createFakeCategorizeApi();
    api.costSummary.mockResolvedValue({
      ok: true,
      result: {
        ...costSummary,
        total: { ...costSummary.total, cost: null },
      },
    });

    // Act
    render(<CostSummary api={api} />);
    await act(flushPromises);

    // Assert
    const rows = within(
      screen.getByRole("table", { name: "Categorization runs" }),
    ).getAllByRole("row");
    expect(rows[1]).toHaveTextContent("Unpriced");
    expect(screen.getAllByText("Unpriced")).toHaveLength(2);
  });

  it("shows an error when the call fails and recovers on refresh", async () => {
    // Arrange
    const api = createFakeCategorizeApi();
    api.costSummary.mockResolvedValueOnce(failed("invalid_state"));
    render(<CostSummary api={api} />);
    await act(flushPromises);
    const before = screen.getByRole("alert").textContent;
    const tableBefore = screen.queryByRole("table");

    // Act
    fireEvent.click(screen.getByRole("button", { name: "Refresh cost" }));
    await act(flushPromises);

    // Assert
    expect(before).toBe("The cost summary could not be loaded: invalid_state");
    expect(tableBefore).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
    expect(api.costSummary).toHaveBeenCalledTimes(2);
    expect(screen.getByText(preciseCost)).toBeVisible();
  });
});
