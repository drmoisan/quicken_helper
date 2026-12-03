/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, fireEvent, screen } from "@testing-library/react";

import { MergeView } from "../../../../desktop/renderer/merge/MergeView";
import {
  autoMatch,
  createFakeMergeApi,
  loadSession,
  renderWithApi,
  sampleList,
  selectRow,
  settle,
  type FakeMergeApi,
} from "./fakeMergeApi";

/** Render the Merge view, load both files, and auto-match with one pair. */
async function mergeWithPair(): Promise<FakeMergeApi> {
  const api = createFakeMergeApi();
  renderWithApi(api, <MergeView />);
  await loadSession(api);
  await autoMatch(api);
  return api;
}

const tab = (name: string): HTMLElement => screen.getByRole("tab", { name });

describe("MergeView", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("categories tab disabled until a pair exists", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderWithApi(api, <MergeView />);
    const initially = tab("Categories").hasAttribute("disabled");
    await loadSession(api);
    await autoMatch(api);
    const afterPair = tab("Categories").hasAttribute("disabled");
    selectRow("Matched pairs", 0);
    fireEvent.click(tab("Categories"));
    api.respond("match.transactions.unpair", { pairs: [] });
    api.respond("match.transactions.list", { ...sampleList, pairs: [] });

    // Act: unpair the last pair while the Categories tab is shown.
    fireEvent.click(
      screen.getByRole("button", { name: "Unpair", hidden: true }),
    );
    await settle();

    // Assert
    expect(initially).toBe(true);
    expect(afterPair).toBe(false);
    expect(tab("Categories")).toBeDisabled();
    expect(tab("Transactions")).toHaveAttribute("aria-selected", "true");
  });

  it("categories tab enabled after a pair and shows the category view", async () => {
    // Arrange
    await mergeWithPair();

    // Act
    fireEvent.click(tab("Categories"));

    // Assert
    expect(tab("Categories")).toBeEnabled();
    expect(
      screen.getByRole("region", { name: "Category matching" }),
    ).toBeVisible();
    expect(
      screen.queryByRole("region", { name: "Transaction matching" }),
    ).toBeNull();
  });

  it("tabs expose tab roles and selection", async () => {
    // Arrange
    await mergeWithPair();

    // Act
    fireEvent.click(tab("Categories"));
    const categoriesSelected = tab("Categories").getAttribute("aria-selected");
    fireEvent.click(tab("Transactions"));

    // Assert
    expect(screen.getByRole("tablist", { name: "Merge views" })).toBeVisible();
    expect(screen.getAllByRole("tab")).toHaveLength(2);
    expect(categoriesSelected).toBe("true");
    expect(tab("Transactions")).toHaveAttribute("aria-selected", "true");
    expect(tab("Categories")).toHaveAttribute("aria-selected", "false");
    const panel = screen.getByRole("tabpanel");
    expect(panel).toHaveAttribute("aria-labelledby", tab("Transactions").id);
    expect(tab("Transactions")).toHaveAttribute("aria-controls", panel.id);
  });
});
