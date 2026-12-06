/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, screen, within } from "@testing-library/react";
import { createElement } from "react";

import { AmazonImportPanel } from "../../../../../desktop/renderer/orders/amazon/AmazonImportPanel";
import {
  clickButton,
  createFakeMergeApi,
  regionLines,
  renderWithApi,
  settle,
  type FakeMergeApi,
} from "../../merge/fakeMergeApi";
import {
  cancelledError,
  importResult,
  importResultLines,
  valueError,
} from "./amazonImportFixtures";

const EXPORT_PATH = "exports/amazon-export.zip";
const PARTIAL_NOTE =
  "Orders already saved remain saved. Importing the same export again completes the import.";
const STATUS = "Amazon import status";

/**
 * Render the panel over `api` with a recording `onImported` and settle.
 *
 * @param api The fake port.
 * @returns The recording `onImported` mock.
 */
async function renderPanel(api: FakeMergeApi): Promise<jest.Mock> {
  const onImported = jest.fn();
  renderWithApi(api, createElement(AmazonImportPanel, { onImported }));
  await settle();
  return onImported;
}

/**
 * Choose the export through the dialog and start the import task.
 *
 * @param api The fake port.
 * @returns The task id of the started import.
 */
async function startImport(api: FakeMergeApi): Promise<string> {
  api.queueOpen([EXPORT_PATH]);
  const taskId = api.task("orders.amazon.import");
  await clickButton("Import Amazon export");
  return taskId;
}

describe("AmazonImportPanel", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("selects a ZIP through openFile and starts orders.amazon.import with its path", async () => {
    // Arrange
    const api = createFakeMergeApi();
    await renderPanel(api);

    // Act
    await startImport(api);

    // Assert
    expect(api.openCalls).toEqual([
      { filters: [{ name: "Amazon export", extensions: ["zip"] }] },
    ]);
    expect(api.paramsOf("orders.amazon.import")).toEqual([
      { path: EXPORT_PATH },
    ]);
  });

  it("starts no import when the dialog is cancelled", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const onImported = await renderPanel(api);
    api.queueOpen(null);

    // Act
    await clickButton("Import Amazon export");

    // Assert
    expect(api.calls).toEqual([]);
    expect(onImported).not.toHaveBeenCalled();
  });

  it("shows task progress and disables Import while the task runs", async () => {
    // Arrange
    const api = createFakeMergeApi();
    await renderPanel(api);
    const taskId = await startImport(api);

    // Act
    act(() => {
      api.progress(taskId, 0.25, "Reading Amazon export");
    });

    // Assert
    const region = screen.getByRole("region", { name: STATUS });
    expect(
      within(region).getByRole("progressbar", { name: "Task progress" }),
    ).toHaveAttribute("aria-valuenow", "25");
    expect(within(region).getByText("Reading Amazon export")).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Import Amazon export" }),
    ).toBeDisabled();
  });

  it("shows the result summary and calls onImported after a succeeded import", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const onImported = await renderPanel(api);
    const taskId = await startImport(api);

    // Act
    act(() => {
      api.finish(taskId, { outcome: "succeeded", result: importResult });
    });
    await settle();

    // Assert
    expect(regionLines(STATUS)).toEqual(importResultLines);
    expect(screen.queryByRole("alert")).toBeNull();
    expect(onImported).toHaveBeenCalledTimes(1);
    expect(
      screen.getByRole("button", { name: "Import Amazon export" }),
    ).toBeEnabled();
  });

  it("shows an alert when the finished result cannot be read", async () => {
    // Arrange
    const api = createFakeMergeApi();
    await renderPanel(api);
    const taskId = await startImport(api);

    // Act
    act(() => {
      api.finish(taskId, { outcome: "succeeded", result: {} });
    });
    await settle();

    // Assert
    expect(screen.getByRole("alert")).toHaveTextContent(
      "The import finished, but its result could not be read.",
    );
  });

  it("cancel sends task.cancel and states that saved orders remain", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const onImported = await renderPanel(api);
    const taskId = await startImport(api);
    api.respond("task.cancel", { task_id: taskId, cancel_requested: true });

    // Act
    await clickButton("Cancel");
    act(() => {
      api.finish(taskId, { outcome: "cancelled", error: cancelledError });
    });
    await settle();

    // Assert
    expect(api.paramsOf("task.cancel")).toEqual([{ task_id: taskId }]);
    expect(screen.queryByRole("progressbar")).toBeNull();
    expect(regionLines(STATUS)).toEqual([PARTIAL_NOTE]);
    expect(screen.getByRole("alert")).toHaveTextContent("Cancelled.");
    expect(onImported).toHaveBeenCalledTimes(1);
  });

  it("a failed cancel request shows its alert and keeps the progress", async () => {
    // Arrange
    const api = createFakeMergeApi();
    await renderPanel(api);
    await startImport(api);
    api.fail("task.cancel", { code: -32603, message: "internal error" });

    // Act
    await clickButton("Cancel");

    // Assert
    const region = screen.getByRole("region", { name: STATUS });
    expect(within(region).getByRole("alert")).toHaveTextContent("-32603");
    expect(within(region).getByRole("progressbar")).toBeVisible();
  });

  it("shows the precise error with file, column, and row, and states that saved orders remain", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const onImported = await renderPanel(api);
    const taskId = await startImport(api);

    // Act
    act(() => {
      api.finish(taskId, { outcome: "failed", error: valueError });
    });
    await settle();

    // Assert
    expect(regionLines(STATUS)).toEqual([
      "File: Retail.OrderHistory.1.csv",
      "Column: Unit Price",
      "Row: 4",
      PARTIAL_NOTE,
    ]);
    expect(screen.getByRole("alert")).toHaveTextContent(
      "input_parse_error: Retail.OrderHistory.1.csv: column Unit Price, row 4: not an amount",
    );
    expect(onImported).toHaveBeenCalledTimes(1);
  });
});
