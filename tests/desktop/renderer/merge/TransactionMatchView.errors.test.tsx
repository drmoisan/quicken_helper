/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, screen } from "@testing-library/react";

import type { TaskError } from "../../../../desktop/shared/protocol/v1-methods";
import {
  autoMatch,
  chooseFiles,
  clickButton,
  createFakeMergeApi,
  loadSession,
  regionLines,
  renderView,
  sampleList,
  selectRow,
  tableRows,
  type FakeMergeApi,
} from "./fakeMergeApi";

/** Load, auto-match, and select unmatched QIF row 1 and Excel row 1. */
async function matchedAndSelected(api: FakeMergeApi): Promise<void> {
  await loadSession(api);
  await autoMatch(api);
  selectRow("Unmatched QIF", 1);
  selectRow("Unmatched Excel", 1);
}

/** Queue a failed `match.transactions.run` task with `error`. */
function failRun(api: FakeMergeApi, error: TaskError): void {
  api.task("match.transactions.run", { finish: { outcome: "failed", error } });
}

const alertText = (): string => screen.getByRole("alert").textContent;
const selectedRows = (): number =>
  document.querySelectorAll('tr[aria-selected="true"]').length;

describe("TransactionMatchView D4 errors", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("internal error", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await loadSession(api);
    failRun(api, { code: -32603, message: "internal error" });

    // Act
    await clickButton("Auto-match");

    // Assert
    expect(alertText()).toBe(
      "Error: Internal error (code -32603): internal error",
    );
    expect(screen.getByRole("button", { name: "Auto-match" })).toBeEnabled();
    expect(regionLines("Transaction status")[0]).toMatch(/^Loaded 12 QIF/);
  });

  it("internal error on the list refresh leaves state unchanged", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await loadSession(api);
    api.task("match.transactions.run", {
      finish: { outcome: "succeeded", result: { pair_count: 0 } },
    });
    api.fail("match.transactions.list", {
      code: -32603,
      message: "internal error",
    });

    // Act
    await clickButton("Auto-match");

    // Assert
    expect(alertText()).toBe(
      "Error: Internal error (code -32603): internal error",
    );
    expect(tableRows("Unmatched QIF")).toEqual([["No rows."]]);
  });

  it("invalid params clears selection and re-requests the list", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await matchedAndSelected(api);
    api.fail("match.transactions.pair", {
      code: -32602,
      message: "invalid params",
    });
    api.respond("match.transactions.list", sampleList);

    // Act
    await clickButton("Pair");

    // Assert
    expect(alertText()).toBe("Error: invalid params");
    expect(api.paramsOf("match.transactions.list")).toHaveLength(2);
    expect(selectedRows()).toBe(0);
  });

  it("protocol mismatch disables actions", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await chooseFiles(api);
    api.task("session.load_qif", {
      finish: {
        outcome: "failed",
        error: { code: -32001, message: "protocol_version_mismatch" },
      },
    });

    // Act
    await clickButton("Load");

    // Assert
    expect(screen.getByRole("alert")).toHaveAttribute("data-severity", "fatal");
    for (const name of ["Load", "Browse for the input QIF", "Save"]) {
      expect(screen.getByRole("button", { name })).toBeDisabled();
    }
  });

  it("invalid state shows the load text", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await loadSession(api);
    failRun(api, { code: -32002, message: "invalid_state" });

    // Act
    await clickButton("Auto-match");

    // Assert
    expect(alertText()).toBe("Error: No session loaded. Click 'Load' first.");
  });

  it("io error", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await chooseFiles(api);
    api.task("session.load_qif", {
      finish: {
        outcome: "failed",
        error: {
          code: -32003,
          message: "io_error",
          data: { detail: "No such file or directory" },
        },
      },
    });

    // Act
    await clickButton("Load");

    // Assert
    expect(alertText()).toBe("Error: io_error: No such file or directory");
  });

  it("input parse error resets load state", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await loadSession(api);
    await autoMatch(api);
    api.task("session.load_qif", {
      finish: {
        outcome: "failed",
        error: { code: -32004, message: "input_parse_error" },
      },
    });

    // Act
    await clickButton("Load");

    // Assert
    expect(alertText()).toBe("Error: input_parse_error");
    expect(screen.getByRole("button", { name: "Auto-match" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
    expect(tableRows("Matched pairs")).toEqual([["No rows."]]);
  });

  it("task not found outside cancel", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await matchedAndSelected(api);
    api.fail("match.transactions.pair", {
      code: -32005,
      message: "task_not_found",
    });

    // Act
    await clickButton("Pair");

    // Assert
    expect(alertText()).toBe("Error: task_not_found");
  });

  it("task cancelled", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await loadSession(api);
    failRun(api, { code: -32006, message: "task_cancelled" });

    // Act
    await clickButton("Auto-match");

    // Assert
    expect(regionLines("Transaction status")).toEqual(["Cancelled."]);
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("busy warning keeps state", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await matchedAndSelected(api);
    const before = tableRows("Matched pairs");
    api.fail("match.transactions.pair", { code: -32007, message: "busy" });

    // Act
    await clickButton("Pair");

    // Assert
    expect(screen.getByRole("alert")).toHaveAttribute(
      "data-severity",
      "warning",
    );
    expect(alertText()).toBe("Warning: Another operation is running.");
    expect(api.paramsOf("match.transactions.pair")).toHaveLength(1);
    expect(tableRows("Matched pairs")).toEqual(before);
    expect(selectedRows()).toBe(2);
  });

  it("unknown code", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await matchedAndSelected(api);
    api.fail("match.transactions.unpair", { code: -1, message: "odd" });
    selectRow("Matched pairs", 0);

    // Act
    await clickButton("Unpair");

    // Assert
    expect(alertText()).toBe("Error: Error (code -1): odd");
  });

  it("why not matched reports a failed reason request", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await matchedAndSelected(api);
    api.fail("match.transactions.list", { code: -32003, message: "io_error" });

    // Act
    await clickButton("Why not matched?");

    // Assert
    expect(alertText()).toBe("Error: io_error");
  });

  it("save reports a failed save task", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await loadSession(api);
    api.queueSave("out/merged.qif");
    api.task("session.save", {
      finish: {
        outcome: "failed",
        error: { code: -32003, message: "io_error" },
      },
    });

    // Act
    await clickButton("Save");

    // Assert
    expect(alertText()).toBe("Error: io_error");
  });

  it("load reports a failed Excel load", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderView(api);
    await chooseFiles(api);
    api.task("session.load_qif", {
      finish: {
        outcome: "succeeded",
        result: { transaction_count: 1, stats: null },
      },
    });
    api.task("session.load_excel", {
      finish: {
        outcome: "failed",
        error: { code: -32003, message: "io_error" },
      },
    });

    // Act
    await clickButton("Load");

    // Assert
    expect(alertText()).toBe("Error: io_error");
    expect(screen.getByRole("button", { name: "Auto-match" })).toBeDisabled();
  });
});
