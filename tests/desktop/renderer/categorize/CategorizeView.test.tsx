/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, render, screen, within } from "@testing-library/react";

import { CategorizeView } from "../../../../desktop/renderer/categorize/CategorizeView";
import { flushPromises } from "../../support/fake-scheduler";
import {
  createFakeCategorizeApi,
  preciseCost,
  widgetRule,
} from "./categorizeFixtures";

describe("CategorizeView", () => {
  afterEach(() => {
    cleanup();
    jest.resetAllMocks();
  });

  it("renders the learned rules and the cost summary over one port", async () => {
    // Arrange
    const api = createFakeCategorizeApi();

    // Act
    render(<CategorizeView api={api} />);
    await act(flushPromises);

    // Assert
    const view = screen.getByRole("region", { name: "Categorize" });
    expect(
      within(view).getByRole("region", { name: "Learned rules" }),
    ).toHaveTextContent(widgetRule.description_key);
    expect(
      within(view).getByRole("region", { name: "Categorization cost" }),
    ).toHaveTextContent(preciseCost);
    expect(api.listRules).toHaveBeenCalledTimes(1);
    expect(api.costSummary).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("status")).toBeNull();
  });
});
