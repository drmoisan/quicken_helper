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
} from "@testing-library/react";

import { LearnedRulesList } from "../../../../desktop/renderer/categorize/LearnedRulesList";
import { flushPromises } from "../../support/fake-scheduler";
import {
  createFakeCategorizeApi,
  failed,
  gadgetRule,
  widgetRule,
} from "./categorizeFixtures";

describe("LearnedRulesList", () => {
  afterEach(() => {
    cleanup();
    jest.resetAllMocks();
  });

  it("renders each learned rule", async () => {
    // Arrange
    const api = createFakeCategorizeApi();

    // Act
    render(<LearnedRulesList api={api} />);
    await act(flushPromises);

    // Assert
    const table = screen.getByRole("table", { name: "Learned rules" });
    expect(table).toHaveTextContent(widgetRule.description_key);
    expect(table).toHaveTextContent(widgetRule.merchant_key);
    expect(table).toHaveTextContent(widgetRule.category);
    expect(table).toHaveTextContent(widgetRule.created_at);
    expect(table).toHaveTextContent(gadgetRule.description_key);
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("shows a message when there is no rule", async () => {
    // Arrange
    const api = createFakeCategorizeApi();
    api.listRules.mockResolvedValue({ ok: true, result: [] });

    // Act
    render(<LearnedRulesList api={api} />);
    await act(flushPromises);

    // Assert
    expect(screen.getByText("No learned rules.")).toBeVisible();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("delete calls deleteRule and refreshes the list", async () => {
    // Arrange
    const api = createFakeCategorizeApi();
    render(<LearnedRulesList api={api} />);
    await act(flushPromises);
    api.listRules.mockResolvedValue({ ok: true, result: [gadgetRule] });

    // Act
    fireEvent.click(
      screen.getByRole("button", { name: "Delete rule synthetic widget" }),
    );
    await act(flushPromises);

    // Assert
    expect(api.deleteRule.mock.calls).toEqual([["rule-0001"]]);
    expect(api.listRules).toHaveBeenCalledTimes(2);
    const table = screen.getByRole("table", { name: "Learned rules" });
    expect(table).not.toHaveTextContent(widgetRule.description_key);
    expect(table).toHaveTextContent(gadgetRule.description_key);
  });

  it("refresh loads the list again and clears an earlier error", async () => {
    // Arrange
    const api = createFakeCategorizeApi();
    api.listRules.mockResolvedValueOnce(failed("invalid_state"));
    render(<LearnedRulesList api={api} />);
    await act(flushPromises);
    const before = screen.getByRole("alert").textContent;

    // Act
    fireEvent.click(screen.getByRole("button", { name: "Refresh rules" }));
    await act(flushPromises);

    // Assert
    expect(before).toBe("The learned rules could not be loaded: invalid_state");
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.getByRole("table", { name: "Learned rules" })).toBeVisible();
  });

  it("shows an error and keeps the rules when a delete fails", async () => {
    // Arrange
    const api = createFakeCategorizeApi();
    api.deleteRule.mockResolvedValue(failed("invalid params"));
    render(<LearnedRulesList api={api} />);
    await act(flushPromises);

    // Act
    fireEvent.click(
      screen.getByRole("button", { name: "Delete rule synthetic widget" }),
    );
    await act(flushPromises);

    // Assert
    expect(screen.getByRole("alert")).toHaveTextContent(
      "The rule could not be deleted: invalid params",
    );
    expect(api.listRules).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("table")).toHaveTextContent(
      widgetRule.description_key,
    );
  });
});
