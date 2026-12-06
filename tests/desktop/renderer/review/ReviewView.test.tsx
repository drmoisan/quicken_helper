/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import {
  act,
  cleanup,
  fireEvent,
  screen,
  within,
} from "@testing-library/react";

import { QIF_REQUIRED_TEXT } from "../../../../desktop/renderer/review/reviewFormat";
import { UNREADABLE_LIST_ALERT } from "../../../../desktop/renderer/review/reviewReducer";
import {
  clickButton,
  createFakeMergeApi,
  regionLines,
  settle,
} from "../merge/fakeMergeApi";
import {
  flaggedRow,
  pendingRow,
  queueRows,
  renderReview,
  row,
  rowButton,
  rowEntry,
  rowSummaries,
  split,
} from "./reviewViewFixtures";

/** The split mode selector. */
function splitModeSelect(): HTMLSelectElement {
  return screen.getByRole<HTMLSelectElement>("combobox", {
    name: "Split mode",
  });
}

/** The text of the alert of the review status region. */
function alertText(): string {
  const region = screen.getByRole("region", { name: "Review status" });
  return within(region).getByRole("alert").textContent;
}

// Row-level rendering (splits, items, editors) is tested in ReviewRow.test.tsx.
describe("ReviewView", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("lists one row per transaction in sidecar order with the flagged row first", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);

    // Act
    await renderReview(api);

    // Assert
    expect(api.paramsOf("review.rows.list")).toEqual([{}]);
    expect(rowSummaries()).toEqual([
      "2025-03-04 Example Store -42.10, Flagged",
      "2025-03-04 Example Store -42.10, Pending",
    ]);
    expect(
      within(rowEntry("txn-0002")).getByText("Flags: Category needs review"),
    ).toBeVisible();
    expect(splitModeSelect().value).toBe("per_category_tag");
  });

  it("shows an undated row without a date", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api, [row("txn-0003", { date: null })]);

    // Act
    await renderReview(api);

    // Assert
    expect(rowSummaries()).toEqual(["Example Store -42.10, Pending"]);
  });

  it("does not list rows before the sidecar is ready and disables every control", async () => {
    // Arrange
    const api = createFakeMergeApi({ status: null });

    // Act
    await renderReview(api);

    // Assert
    expect(api.calls).toEqual([]);
    expect(screen.getByText("No built transactions.")).toBeVisible();
    expect(screen.getByRole("button", { name: "Build splits" })).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Approve all unflagged" }),
    ).toBeDisabled();
    expect(splitModeSelect()).toBeDisabled();
    expect(splitModeSelect().value).toBe("per_category_tag");
  });

  it("expands a row to its splits and items and collapses it again", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);

    // Act
    fireEvent.click(rowButton("txn-0001", "Expand"));
    const expanded = within(rowEntry("txn-0001"));
    const splits = expanded.getByRole("list", { name: "Splits" });
    const items = expanded.getByRole("list", { name: "Items" });
    fireEvent.click(rowButton("txn-0001", "Collapse"));

    // Assert
    expect(splits).toHaveTextContent("Household: Example Widget -42.10");
    expect(items).toHaveTextContent("Example Widget: Household 42.10");
    expect(
      within(rowEntry("txn-0001")).queryByRole("list", { name: "Splits" }),
    ).toBeNull();
    expect(
      within(rowEntry("txn-0002")).queryByRole("list", { name: "Splits" }),
    ).toBeNull();
  });

  it("approves one row through review.rows.approve and shows the returned row", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    api.respond("review.rows.approve", {
      row: { ...pendingRow, review_state: "approved" },
    });

    // Act
    fireEvent.click(rowButton("txn-0001", "Approve"));
    await settle();

    // Assert
    expect(api.paramsOf("review.rows.approve")).toEqual([
      { transaction_key: "txn-0001" },
    ]);
    expect(rowSummaries()).toEqual([
      "2025-03-04 Example Store -42.10, Flagged",
      "2025-03-04 Example Store -42.10, Approved",
    ]);
  });

  it("approves every unflagged row, reports the count, and reloads the rows", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    api.respond("review.rows.approve_unflagged", { approved_count: 1 });
    queueRows(api, [flaggedRow, { ...pendingRow, review_state: "approved" }]);

    // Act
    await clickButton("Approve all unflagged");

    // Assert
    expect(api.paramsOf("review.rows.approve_unflagged")).toEqual([{}]);
    expect(regionLines("Review status")).toEqual([
      "Approved 1 unflagged rows.",
    ]);
    expect(rowSummaries()[1]).toBe("2025-03-04 Example Store -42.10, Approved");
  });

  it("edits an item category through review.items.set_category", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    fireEvent.click(rowButton("txn-0001", "Expand"));
    const entry = within(rowEntry("txn-0001"));
    fireEvent.change(
      entry.getByRole("textbox", { name: "Category for Example Widget" }),
      { target: { value: "Garden" } },
    );
    api.respond("review.items.set_category", {
      row: row("txn-0001", { splits: [split({ category: "Garden" })] }),
    });

    // Act
    fireEvent.click(
      entry.getByRole("button", { name: "Save category for Example Widget" }),
    );
    await settle();

    // Assert
    expect(api.paramsOf("review.items.set_category")).toEqual([
      {
        transaction_key: "txn-0001",
        item_key: "item-0001",
        category: "Garden",
      },
    ]);
    expect(
      within(rowEntry("txn-0001")).getByRole("list", { name: "Splits" }),
    ).toHaveTextContent("Garden: Example Widget -42.10");
  });

  it("edits a split tag through review.splits.set_tag", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    fireEvent.click(rowButton("txn-0001", "Expand"));
    const entry = within(rowEntry("txn-0001"));
    fireEvent.change(entry.getByRole("textbox", { name: "Tag for split 0" }), {
      target: { value: "Gift" },
    });
    api.respond("review.splits.set_tag", {
      row: row("txn-0001", { splits: [split({ tag: "Gift" })] }),
    });

    // Act
    fireEvent.click(entry.getByRole("button", { name: "Set tag for split 0" }));
    await settle();

    // Assert
    expect(api.paramsOf("review.splits.set_tag")).toEqual([
      { transaction_key: "txn-0001", position: 0, tag: "Gift" },
    ]);
    expect(
      within(rowEntry("txn-0001")).getByRole("list", { name: "Splits" }),
    ).toHaveTextContent("Household/Gift: Example Widget -42.10");
  });

  it("changes the split mode through review.settings.set_split_mode, then builds", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    api.respond("review.settings.set_split_mode", { split_mode: "per_item" });
    api.task("review.splits.build", {
      finish: {
        outcome: "succeeded",
        result: { built: 2, unchanged: 0, flagged: 1 },
      },
    });
    queueRows(api, [flaggedRow, pendingRow], "per_item");

    // Act
    fireEvent.change(splitModeSelect(), { target: { value: "per_item" } });
    await settle();

    // Assert
    expect(api.calls.map((call) => call.method)).toEqual([
      "review.rows.list",
      "review.settings.set_split_mode",
      "review.splits.build",
      "review.rows.list",
    ]);
    expect(api.paramsOf("review.settings.set_split_mode")).toEqual([
      { split_mode: "per_item" },
    ]);
    expect(api.paramsOf("review.splits.build")).toEqual([{}]);
    expect(splitModeSelect().value).toBe("per_item");
    expect(regionLines("Review status")).toEqual([
      "Built 2, unchanged 0, flagged 1.",
    ]);
  });

  it("does not build when the split mode change is rejected", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    api.fail("review.settings.set_split_mode", {
      code: -32003,
      message: "io_error",
    });

    // Act
    fireEvent.change(splitModeSelect(), { target: { value: "per_item" } });
    await settle();

    // Assert
    expect(api.paramsOf("review.splits.build")).toEqual([]);
    expect(alertText()).toBe("Error: io_error");
  });

  it("ignores a split mode value that is not a split mode", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);

    // Act
    fireEvent.change(splitModeSelect(), { target: { value: "per_order" } });
    await settle();

    // Assert
    expect(api.paramsOf("review.settings.set_split_mode")).toEqual([]);
  });

  it("disables every control while the build task runs", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    api.task("review.splits.build");

    // Act
    await clickButton("Build splits");

    // Assert
    expect(screen.getByRole("button", { name: "Build splits" })).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Approve all unflagged" }),
    ).toBeDisabled();
    expect(rowButton("txn-0001", "Approve")).toBeDisabled();
    expect(splitModeSelect()).toBeDisabled();
    expect(
      screen.getByRole("progressbar", { name: "Task progress" }),
    ).toBeVisible();
  });

  it("reports the build counts and reloads the rows when the build task ends", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    const taskId = api.task("review.splits.build");
    queueRows(api, [pendingRow]);
    await clickButton("Build splits");

    // Act
    act(() => {
      api.finish(taskId, {
        outcome: "succeeded",
        result: { built: 1, unchanged: 0, flagged: 0 },
      });
    });
    await settle();

    // Assert
    expect(screen.getByRole("button", { name: "Build splits" })).toBeEnabled();
    expect(rowSummaries()).toEqual([
      "2025-03-04 Example Store -42.10, Pending",
    ]);
    expect(regionLines("Review status")).toEqual([
      "Built 1, unchanged 0, flagged 0.",
    ]);
  });

  it("asks for a loaded QIF file when the build reports qif_loaded", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    api.fail("review.splits.build", {
      code: -32002,
      message: "invalid_state",
      data: { required: "qif_loaded" },
    });
    queueRows(api);

    // Act
    await clickButton("Build splits");

    // Assert
    expect(alertText()).toBe(`Error: ${QIF_REQUIRED_TEXT}`);
  });

  it("shows a cancelled build as a status line and reloads the committed rows", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    const taskId = api.task("review.splits.build");
    api.respond("task.cancel", {});
    queueRows(api, [pendingRow]);
    await clickButton("Build splits");

    // Act
    await clickButton("Cancel");
    act(() => {
      api.finish(taskId, {
        outcome: "cancelled",
        error: { code: -32006, message: "task_cancelled" },
      });
    });
    await settle();

    // Assert
    expect(api.paramsOf("task.cancel")).toEqual([{ task_id: taskId }]);
    expect(regionLines("Review status")).toEqual(["Cancelled."]);
    expect(rowSummaries()).toEqual([
      "2025-03-04 Example Store -42.10, Pending",
    ]);
  });

  it("displays a sidecar error of the list call", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.fail("review.rows.list", {
      code: -32002,
      message: "invalid_state",
      data: { detail: "storage is not ready", required: "storage" },
    });

    // Act
    await renderReview(api);

    // Assert
    expect(alertText()).toBe("Error: invalid_state: storage is not ready");
    expect(screen.getByText("No built transactions.")).toBeVisible();
  });

  it("displays an error for a list result without rows", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.respond("review.rows.list", { task_id: "t" });

    // Act
    await renderReview(api);

    // Assert
    expect(alertText()).toBe(`Error: ${UNREADABLE_LIST_ALERT.text}`);
    expect(screen.getByText("No built transactions.")).toBeVisible();
  });

  it("keeps the row when approval is rejected and shows the error", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    api.fail("review.rows.approve", {
      code: -32002,
      message: "invalid_state",
      data: { detail: "flagged row has no splits" },
    });

    // Act
    fireEvent.click(rowButton("txn-0002", "Approve"));
    await settle();

    // Assert
    expect(alertText()).toBe("Error: invalid_state: flagged row has no splits");
    expect(rowSummaries()[0]).toBe("2025-03-04 Example Store -42.10, Flagged");
  });

  it("keeps the rows when approve-all, category, or tag calls are rejected", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueRows(api);
    await renderReview(api);
    fireEvent.click(rowButton("txn-0001", "Expand"));
    const entry = within(rowEntry("txn-0001"));
    const error = { code: -32003, message: "io_error" };
    api.fail("review.rows.approve_unflagged", error);
    api.fail("review.items.set_category", error);
    api.fail("review.splits.set_tag", error);

    // Act
    await clickButton("Approve all unflagged");
    fireEvent.click(
      entry.getByRole("button", { name: "Save category for Example Widget" }),
    );
    await settle();
    fireEvent.click(entry.getByRole("button", { name: "Set tag for split 0" }));
    await settle();

    // Assert
    expect(api.paramsOf("review.rows.list")).toHaveLength(1);
    expect(alertText()).toBe("Error: io_error");
    expect(rowSummaries()).toEqual([
      "2025-03-04 Example Store -42.10, Flagged",
      "2025-03-04 Example Store -42.10, Pending",
    ]);
  });
});
