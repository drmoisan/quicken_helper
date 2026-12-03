/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, screen } from "@testing-library/react";

import type { StatusSnapshot } from "../../../../desktop/renderer/api/sidecar-status-store";
import { CategoryMatchView } from "../../../../desktop/renderer/merge/CategoryMatchView";
import {
  clickButton,
  createFakeMergeApi,
  regionLines,
  renderWithApi,
  selectRow,
  settle,
  tableRows,
  type FakeMergeApi,
} from "./fakeMergeApi";

/** Category rows: unmatched QIF Food (0) and Rent (2), Excel Groceries (1), Housing (2). */
const categoryList = {
  qif: [
    { index: 0, name: "Food", paired_index: null },
    { index: 1, name: "Fuel", paired_index: 0 },
    { index: 2, name: "Rent", paired_index: null },
  ],
  excel: [
    { index: 0, name: "Gas", paired_index: 1 },
    { index: 1, name: "Groceries", paired_index: null },
    { index: 2, name: "Housing", paired_index: null },
  ],
  pairs: [{ excel_index: 0, qif_index: 1 }],
};

/** Render the category view for the workbook `data/budget.xlsx`. */
function renderCategories(): FakeMergeApi {
  const api = createFakeMergeApi();
  renderWithApi(api, <CategoryMatchView excelPath="data/budget.xlsx" />);
  return api;
}

/** Run category matching with a list refresh that returns `list`. */
async function runCategories(
  api: FakeMergeApi,
  list: unknown = categoryList,
): Promise<void> {
  api.task("match.categories.run", {
    finish: {
      outcome: "succeeded",
      result: {
        pair_count: 1,
        unmatched_qif_count: 2,
        unmatched_excel_count: 2,
      },
    },
  });
  api.respond("match.categories.list", list);
  await clickButton("Run category matching");
}

const statusLines = (): string[] => regionLines("Category status");
const alertText = (): string => screen.getByRole("alert").textContent;
const selectedRows = (): number =>
  document.querySelectorAll('tr[aria-selected="true"]').length;

describe("CategoryMatchView", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("run sends categories run then list and shows the summary line", async () => {
    // Arrange
    const api = renderCategories();

    // Act
    await runCategories(api);

    // Assert
    expect(api.calls.map((call) => call.method)).toEqual([
      "match.categories.run",
      "match.categories.list",
    ]);
    expect(api.paramsOf("match.categories.run")).toEqual([{}]);
    expect(statusLines()).toEqual([
      "Found categories: QIF 3, Excel 3; pairs 1.",
    ]);
  });

  it("renders qif, excel, and pair lists by index", async () => {
    // Arrange
    const api = renderCategories();
    const dangling = [
      { excel_index: 9, qif_index: 0 },
      { excel_index: 1, qif_index: 9 },
    ];

    // Act
    await runCategories(api, {
      ...categoryList,
      pairs: [...categoryList.pairs, ...dangling],
    });

    // Assert
    expect(tableRows("Unmatched QIF categories")).toEqual([["Rent"]]);
    expect(tableRows("Unmatched Excel categories")).toEqual([["Housing"]]);
    expect(tableRows("Category pairs")).toEqual([["Gas", "Fuel"]]);
  });

  it("pair sends excel_index and qif_index", async () => {
    // Arrange
    const api = renderCategories();
    await runCategories(api);
    selectRow("Unmatched QIF categories", 1);
    selectRow("Unmatched Excel categories", 0);
    api.respond("match.categories.pair", { pairs: [] });
    api.respond("match.categories.list", categoryList);

    // Act
    await clickButton("Pair categories");

    // Assert
    expect(api.paramsOf("match.categories.pair")).toEqual([
      { excel_index: 1, qif_index: 2 },
    ]);
    expect(api.paramsOf("match.categories.list")).toHaveLength(2);
    expect(statusLines()).toEqual(["Matched."]);
  });

  it("unpair sends the selected pair excel_index", async () => {
    // Arrange
    const api = renderCategories();
    await runCategories(api);
    selectRow("Category pairs", 0);
    api.respond("match.categories.unpair", { pairs: [] });
    api.respond("match.categories.list", { ...categoryList, pairs: [] });

    // Act
    await clickButton("Unpair categories");

    // Assert
    expect(api.paramsOf("match.categories.unpair")).toEqual([
      { excel_index: 0 },
    ]);
    expect(tableRows("Category pairs")).toEqual([["No rows."]]);
    expect(statusLines()).toEqual(["Unmatched selected pair."]);
  });

  it("save normalized workbook sends the dialog path with the default name", async () => {
    // Arrange
    const api = renderCategories();
    await runCategories(api);
    api.queueSave("out/normalized.xlsx");
    api.task("session.save", {
      finish: {
        outcome: "succeeded",
        result: {
          output_path: "out/normalized.xlsx",
          transactions_written: null,
        },
      },
    });

    // Act
    await clickButton("Save normalized workbook");

    // Assert
    expect(api.saveCalls).toEqual([
      {
        title: "Save the normalized workbook",
        defaultPath: "data/budget_normalized.xlsx",
        filters: [{ name: "Excel workbooks", extensions: ["xlsx"] }],
      },
    ]);
    expect(api.paramsOf("session.save")).toEqual([
      {
        target: "normalized_excel",
        output_path: "out/normalized.xlsx",
        overwrite: true,
      },
    ]);
    expect(statusLines()).toEqual(["Wrote out/normalized.xlsx."]);
  });

  it("cancelled save dialog sends no request", async () => {
    // Arrange
    const api = renderCategories();
    await runCategories(api);
    api.queueSave(null);

    // Act
    await clickButton("Save normalized workbook");

    // Assert
    expect(api.saveCalls).toHaveLength(1);
    expect(api.paramsOf("session.save")).toEqual([]);
  });

  it("invalid state shows Run transaction matching first.", async () => {
    // Arrange
    const api = renderCategories();
    api.task("match.categories.run", {
      finish: {
        outcome: "failed",
        error: { code: -32002, message: "invalid_state" },
      },
    });

    // Act
    await clickButton("Run category matching");

    // Assert
    expect(alertText()).toBe("Error: Run transaction matching first.");
    expect(api.paramsOf("match.categories.list")).toEqual([]);
  });

  it("invalid params clears selection and re-requests the list", async () => {
    // Arrange
    const api = renderCategories();
    await runCategories(api);
    selectRow("Unmatched QIF categories", 0);
    selectRow("Unmatched Excel categories", 0);
    api.fail("match.categories.pair", {
      code: -32602,
      message: "invalid params",
    });
    api.respond("match.categories.list", categoryList);

    // Act
    await clickButton("Pair categories");

    // Assert
    expect(alertText()).toBe("Error: invalid params");
    expect(api.paramsOf("match.categories.list")).toHaveLength(2);
    expect(selectedRows()).toBe(0);
  });

  it("busy warning keeps state", async () => {
    // Arrange
    const api = renderCategories();
    await runCategories(api);
    selectRow("Unmatched QIF categories", 0);
    selectRow("Unmatched Excel categories", 0);
    const before = tableRows("Category pairs");
    api.fail("match.categories.pair", { code: -32007, message: "busy" });

    // Act
    await clickButton("Pair categories");

    // Assert
    expect(screen.getByRole("alert")).toHaveAttribute(
      "data-severity",
      "warning",
    );
    expect(alertText()).toBe("Warning: Another operation is running.");
    expect(api.paramsOf("match.categories.pair")).toHaveLength(1);
    expect(tableRows("Category pairs")).toEqual(before);
    expect(selectedRows()).toBe(2);
  });

  it.each<[string, StatusSnapshot | null]>([
    ["starting", { state: "starting", attempt: 1 }],
    ["restarting", { state: "restarting", attempt: 1, reason: "process_exit" }],
    [
      "fatal",
      { state: "fatal", reason: "restart_limit_reached", detail: "gone" },
    ],
    ["running", null],
  ])(
    "actions disabled while a task runs or status is not ready (%s)",
    async (_name, status) => {
      // Arrange
      const api = renderCategories();
      await runCategories(api);
      selectRow("Unmatched QIF categories", 0);
      selectRow("Unmatched Excel categories", 0);
      selectRow("Category pairs", 0);

      // Act
      if (status === null) {
        api.task("match.categories.run");
        await clickButton("Run category matching");
      } else {
        act(() => {
          api.setStatus(status);
        });
      }

      // Assert
      for (const name of [
        "Run category matching",
        "Pair categories",
        "Unpair categories",
        "Save normalized workbook",
      ]) {
        expect(screen.getByRole("button", { name })).toBeDisabled();
      }
    },
  );

  it("cancel sends task.cancel and shows Cancelled.", async () => {
    // Arrange
    const api = renderCategories();
    const taskId = api.task("match.categories.run");
    await clickButton("Run category matching");
    api.fail("task.cancel", { code: -32603, message: "internal error" });
    api.respond("task.cancel", { task_id: taskId, cancel_requested: true });

    // Act
    await clickButton("Cancel");
    const firstAlert = alertText();
    await clickButton("Cancel");
    act(() => {
      api.finish(taskId, {
        outcome: "cancelled",
        error: { code: -32006, message: "task_cancelled" },
      });
    });
    await settle();

    // Assert
    expect(firstAlert).toBe(
      "Error: Internal error (code -32603): internal error",
    );
    expect(api.paramsOf("task.cancel")).toHaveLength(2);
    expect(statusLines()).toEqual(["Cancelled."]);
  });

  it("reports failed unpair, save, and list refresh requests", async () => {
    // Arrange
    const api = renderCategories();
    await runCategories(api);
    selectRow("Category pairs", 0);
    api.fail("match.categories.unpair", { code: -1, message: "odd" });
    api.queueSave("out/normalized.xlsx");
    api.task("session.save", {
      finish: {
        outcome: "failed",
        error: { code: -32003, message: "io_error" },
      },
    });
    api.task("match.categories.run", {
      finish: { outcome: "succeeded", result: { pair_count: 0 } },
    });
    api.fail("match.categories.list", { code: -32003, message: "io_error" });

    // Act
    await clickButton("Unpair categories");
    const unpairAlert = alertText();
    await clickButton("Save normalized workbook");
    const saveAlert = alertText();
    await clickButton("Run category matching");

    // Assert
    expect(unpairAlert).toBe("Error: Error (code -1): odd");
    expect(saveAlert).toBe("Error: io_error");
    expect(alertText()).toBe("Error: io_error");
    expect(tableRows("Category pairs")).toEqual([["Gas", "Fuel"]]);
  });
});
