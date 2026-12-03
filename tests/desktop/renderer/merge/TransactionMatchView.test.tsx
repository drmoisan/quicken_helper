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

import type { StatusSnapshot } from "../../../../desktop/renderer/api/sidecar-status-store";
import {
  autoMatch,
  chooseFiles,
  clickButton,
  createFakeMergeApi,
  excelLoaded,
  loadSession,
  matchedView,
  regionLines,
  renderView,
  sampleList,
  selectRow,
  settle,
  tableRows,
} from "./fakeMergeApi";

const statusLines = (): string[] => regionLines("Transaction status");
const qifFilter = [{ name: "QIF files", extensions: ["qif"] }];

describe("TransactionMatchView", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("browse input sets the path and default output", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    api.queueOpen(["data/bank.qif"]);

    // Act
    await clickButton("Browse for the input QIF");

    // Assert
    expect(api.openCalls[0]).toEqual({
      title: "Choose the input QIF",
      filters: qifFilter,
    });
    expect(screen.getByLabelText("Input QIF")).toHaveValue("data/bank.qif");
    expect(screen.getByLabelText("Output QIF")).toHaveValue(
      "data/bank_updated.qif",
    );
  });

  it("path fields are read-only", () => {
    // Arrange
    const api = createFakeMergeApi();

    // Act
    renderView(api);

    // Assert
    for (const label of ["Input QIF", "Excel workbook", "Output QIF"]) {
      expect(screen.getByLabelText(label)).toHaveAttribute("readonly");
    }
  });

  it("browse excel and output use their dialogs and filters", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const { onExcelPathChange } = renderView(api);
    api.queueOpen(["data/budget.xlsx"]);
    api.queueSave("out/chosen.qif");

    // Act
    await clickButton("Browse for the Excel workbook");
    await clickButton("Browse for the output QIF");

    // Assert
    expect(api.openCalls[0]).toEqual({
      title: "Choose the Excel workbook",
      filters: [{ name: "Excel workbooks", extensions: ["xlsx"] }],
    });
    expect(api.saveCalls[0]).toEqual({
      title: "Choose the output QIF",
      defaultPath: "",
      filters: qifFilter,
    });
    expect(screen.getByLabelText("Excel workbook")).toHaveValue(
      "data/budget.xlsx",
    );
    expect(screen.getByLabelText("Output QIF")).toHaveValue("out/chosen.qif");
    expect(onExcelPathChange).toHaveBeenLastCalledWith("data/budget.xlsx");
  });

  it("cancelled open dialog leaves the path unchanged", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await chooseFiles(api);
    api.queueOpen(null);
    api.queueOpen([]);
    api.queueSave(null);

    // Act
    await clickButton("Browse for the input QIF");
    await clickButton("Browse for the Excel workbook");
    await clickButton("Browse for the output QIF");

    // Assert
    expect(screen.getByLabelText("Input QIF")).toHaveValue("data/bank.qif");
    expect(screen.getByLabelText("Excel workbook")).toHaveValue(
      "data/budget.xlsx",
    );
    expect(screen.getByLabelText("Output QIF")).toHaveValue(
      "data/bank_updated.qif",
    );
  });

  it("load runs load_qif then load_excel and shows parse statistics and warnings", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);

    // Act
    await loadSession(api);

    // Assert
    expect(api.calls.map((call) => call.method)).toEqual([
      "session.load_qif",
      "session.load_excel",
    ]);
    expect(api.calls.map((call) => call.params)).toEqual([
      { path: "data/bank.qif" },
      { path: "data/budget.xlsx" },
    ]);
    const lines = statusLines();
    expect(lines[0]).toBe(
      "Loaded 12 QIF transactions and 15 Excel groups (27 split rows).",
    );
    expect(lines[1]).toBe("Parsed 13 transactions from 240 lines; skipped 14.");
    expect(lines[2]).toBe("bad date on line 9");
  });

  it("load skips the Excel load after a QIF load failure", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await chooseFiles(api);
    api.task("session.load_qif", {
      finish: {
        outcome: "failed",
        error: { code: -32003, message: "io_error" },
      },
    });
    api.task("session.load_excel", { finish: excelLoaded });

    // Act
    await clickButton("Load");

    // Assert
    expect(api.paramsOf("session.load_excel")).toEqual([]);
    expect(screen.getByRole("alert")).toHaveTextContent("Error: io_error");
  });

  it("auto-match sends run then list and shows counts", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await loadSession(api);

    // Act
    await autoMatch(api);

    // Assert
    expect(api.paramsOf("match.transactions.run")).toEqual([{}]);
    expect(api.paramsOf("match.transactions.list")).toEqual([{}]);
    expect(statusLines()).toEqual([
      "Matched pairs: 1 | Unmatched QIF: 2 | Unmatched Excel: 2",
    ]);
  });

  it("tables show the Tk column headers", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await loadSession(api);

    // Act
    await autoMatch(api);

    // Assert
    // Header and first-row cell texts, joined with "|" in column order.
    const headers = (caption: string): string =>
      within(screen.getByRole("table", { name: caption }))
        .getAllByRole("columnheader")
        .map((header) => header.textContent)
        .join("|");
    const firstRow = (caption: string): string | undefined =>
      tableRows(caption)[0]?.join("|");
    expect(headers("Unmatched QIF")).toBe("Date|Amount|Payee");
    expect(headers("Matched pairs")).toBe(
      "QIF Date|Amount|Payee|Excel ID|Excel Date|Amount|Splits",
    );
    expect(headers("Unmatched Excel")).toBe("ID|Date|Amount|Splits");
    expect(firstRow("Unmatched QIF")).toBe("2024-01-10|-30.00|Grocer Mart");
    expect(firstRow("Unmatched Excel")).toBe("G-0001|2024-01-11|-30.00|2");
    expect(firstRow("Matched pairs")).toBe(
      "2024-01-10|-30.00|Grocer Mart|G-0001|2024-01-11|-30.00|2",
    );
  });

  it("lists derive unmatched rows and sort in Tk order", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await loadSession(api);

    // Act
    await autoMatch(api);

    // Assert
    expect(tableRows("Unmatched QIF")).toEqual([
      ["2024-01-10", "-30.00", "Grocer Mart"],
      ["2024-01-20", "-8.00", "Cafe"],
    ]);
    expect(tableRows("Unmatched Excel").map((row) => row[1])).toEqual([
      "2024-01-11",
      "2024-01-25",
    ]);
    expect(tableRows("Matched pairs")).toHaveLength(1);
  });

  it("pair sends stored indices and refreshes", async () => {
    // Arrange
    const api = await matchedView();
    selectRow("Unmatched QIF", 1);
    selectRow("Unmatched Excel", 1);
    api.respond("match.transactions.pair", { pairs: [] });
    api.respond("match.transactions.list", sampleList);

    // Act
    await clickButton("Pair");

    // Assert
    expect(api.paramsOf("match.transactions.pair")).toEqual([
      { bank_index: 4, excel_index: 5 },
    ]);
    expect(api.paramsOf("match.transactions.list")).toHaveLength(2);
    expect(statusLines()).toEqual(["Matched."]);
  });

  it("unpair sends the selected pair and refreshes", async () => {
    // Arrange
    const api = await matchedView();
    selectRow("Matched pairs", 0);
    api.respond("match.transactions.unpair", { pairs: [] });
    api.respond("match.transactions.list", { ...sampleList, pairs: [] });

    // Act
    await clickButton("Unpair");

    // Assert
    expect(api.paramsOf("match.transactions.unpair")).toEqual([
      { bank_index: 3 },
    ]);
    expect(tableRows("Matched pairs")).toEqual([["No rows."]]);
    expect(statusLines()).toEqual(["Unmatched selected pair."]);
  });

  it("why not matched shows the reason", async () => {
    // Arrange
    const api = await matchedView();
    api.respond("match.transactions.list", sampleList);
    api.respond("match.transactions.list", sampleList);

    // Act
    selectRow("Unmatched QIF", 0);
    await clickButton("Why not matched?");
    const reason = statusLines();
    selectRow("Unmatched QIF", 1);
    await clickButton("Why not matched?");

    // Assert
    expect(api.paramsOf("match.transactions.list").slice(1)).toEqual([
      { include_reasons: true },
      { include_reasons: true },
    ]);
    expect(reason).toEqual(["No Excel row with amount -30.00"]);
    expect(statusLines()).toEqual([
      "No reason was reported for this transaction.",
    ]);
  });

  it("preview shows the selected row details", async () => {
    // Arrange
    await matchedView();
    const hiddenBefore = screen.queryByRole("region", { name: "Details" });

    // Act
    fireEvent.click(screen.getByLabelText("Preview"));
    const empty = regionLines("Details");
    selectRow("Unmatched QIF", 0);
    const bank = regionLines("Details");
    selectRow("Unmatched Excel", 1);
    const excel = regionLines("Details");
    selectRow("Matched pairs", 0);
    const pair = regionLines("Details");

    // Assert
    expect(hiddenBefore).toBeNull();
    expect(empty).toEqual([]);
    expect(bank[0]).toBe("Date: 2024-01-10");
    expect(bank).toHaveLength(5);
    expect(excel[0]).toBe("TxnID: G-0009");
    expect(pair[0]).toBe("[Excel]");
    expect(pair[1]).toBe("TxnID: G-0001");
    expect(pair[8]).toBe("[QIF]");
    expect(pair[9]).toBe("Date: 2024-01-10");
  });

  it.each([false, true])(
    "save sends the dialog path (only matched %s)",
    async (onlyMatched) => {
      // Arrange
      const api = createFakeMergeApi();
      renderView(api);
      await loadSession(api);
      if (onlyMatched) {
        fireEvent.click(screen.getByLabelText("Output only matched items"));
      }
      api.queueSave("out/merged.qif");
      api.task("session.save", {
        finish: {
          outcome: "succeeded",
          result: {
            target: "merged_qif",
            output_path: "out/merged.qif",
            transactions_written: 3,
          },
        },
      });

      // Act
      await clickButton("Save");

      // Assert
      expect(api.saveCalls[0]).toEqual({
        title: "Save the updated QIF",
        defaultPath: "data/bank_updated.qif",
        filters: qifFilter,
      });
      expect(api.paramsOf("session.save")).toEqual([
        {
          target: "merged_qif",
          output_path: "out/merged.qif",
          only_matched: onlyMatched,
          overwrite: true,
        },
      ]);
      expect(statusLines()).toEqual(["Wrote out/merged.qif (3 transactions)."]);
    },
  );

  it("cancelled save dialog sends no request", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await loadSession(api);
    api.queueSave(null);

    // Act
    await clickButton("Save");

    // Assert
    expect(api.paramsOf("session.save")).toEqual([]);
    expect(api.saveCalls).toHaveLength(1);
  });

  it("shows determinate and indeterminate progress", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await chooseFiles(api);
    const taskId = api.task("session.load_qif");
    await clickButton("Load");

    // Act
    act(() => {
      api.progress(taskId, 0.5, "Parsing");
    });
    const determinate = screen
      .getByRole("progressbar")
      .getAttribute("aria-valuenow");
    act(() => {
      api.progress(taskId, null, "Matching");
    });

    // Assert
    expect(determinate).toBe("50");
    expect(screen.getByRole("progressbar")).not.toHaveAttribute(
      "aria-valuenow",
    );
    expect(screen.getByText("Matching")).toBeInTheDocument();
  });

  it("cancel sends task.cancel and shows Cancelled.", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await chooseFiles(api);
    const taskId = api.task("session.load_qif");
    await clickButton("Load");
    api.fail("task.cancel", { code: -32603, message: "internal error" });
    api.respond("task.cancel", { task_id: taskId, cancel_requested: true });

    // Act
    await clickButton("Cancel");
    const firstAlert = screen.getByRole("alert").textContent;
    await clickButton("Cancel");
    act(() => {
      api.finish(taskId, {
        outcome: "cancelled",
        error: { code: -32006, message: "task_cancelled" },
      });
    });
    await settle();

    // Assert
    expect(api.paramsOf("task.cancel")).toEqual([
      { task_id: taskId },
      { task_id: taskId },
    ]);
    expect(firstAlert).toBe(
      "Error: Internal error (code -32603): internal error",
    );
    expect(statusLines()).toEqual(["Cancelled."]);
    expect(api.paramsOf("session.load_excel")).toEqual([]);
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
      const api = await matchedView();
      selectRow("Unmatched QIF", 0);
      selectRow("Unmatched Excel", 0);
      selectRow("Matched pairs", 0);

      // Act
      if (status === null) {
        api.task("session.load_qif");
        await clickButton("Load");
      } else {
        act(() => {
          api.setStatus(status);
        });
      }

      // Assert
      const names = "Load,Auto-match,Pair,Unpair,Why not matched?,Save";
      for (const name of [...names.split(","), "Browse for the input QIF"]) {
        expect(screen.getByRole("button", { name })).toBeDisabled();
      }
    },
  );

  it("reports the pair count", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const { onPairCountChange } = renderView(api);
    await loadSession(api);

    // Act
    await autoMatch(api);

    // Assert
    expect(onPairCountChange).toHaveBeenNthCalledWith(1, 0);
    expect(onPairCountChange).toHaveBeenLastCalledWith(1);
  });
});
