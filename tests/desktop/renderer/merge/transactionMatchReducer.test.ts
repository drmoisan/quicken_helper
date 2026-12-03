import type { MergeSidecarState } from "../../../../desktop/renderer/merge/mergeApi";
import { deriveTransactionRows } from "../../../../desktop/renderer/merge/rowFormat";
import {
  initialTransactionMatchState,
  selectionDetails,
  transactionEnablement,
  transactionMatchReducer,
  type TransactionMatchAction,
  type TransactionMatchState,
} from "../../../../desktop/renderer/merge/transactionMatchReducer";
import { bankRow, excelRow } from "./fakeMergeApi";

/** Apply actions in order to the initial state, or to `start` when given. */
function reduce(
  actions: readonly TransactionMatchAction[],
  start: TransactionMatchState = initialTransactionMatchState,
): TransactionMatchState {
  return actions.reduce(transactionMatchReducer, start);
}

const list = {
  bank: [bankRow(0), bankRow(1), bankRow(2)],
  excel: [excelRow(0), excelRow(1)],
  pairs: [{ bank_index: 2, excel_index: 1 }],
};

const loadedState = reduce([
  { type: "qifPathChosen", path: "data/bank.qif" },
  { type: "excelPathChosen", path: "data/budget.xlsx" },
  { type: "loaded", lines: ["Loaded."] },
  { type: "listLoaded", list },
]);

describe("transactionMatchReducer", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("choosing an input QIF sets an empty output path", () => {
    // Arrange
    const action: TransactionMatchAction = {
      type: "qifPathChosen",
      path: "data/bank.qif",
    };

    // Act
    const state = reduce([action]);

    // Assert
    expect(state.qifPath).toBe("data/bank.qif");
    expect(state.outputPath).toBe("data/bank_updated.qif");
  });

  it("choosing an input QIF keeps a chosen output path", () => {
    // Arrange
    const start = reduce([{ type: "outputPathChosen", path: "out/x.qif" }]);

    // Act
    const state = reduce(
      [{ type: "qifPathChosen", path: "data/bank.qif" }],
      start,
    );

    // Assert
    expect(state.outputPath).toBe("out/x.qif");
  });

  it("updates paths, options, task flags, and status lines", () => {
    // Arrange
    const actions: TransactionMatchAction[] = [
      { type: "excelPathChosen", path: "data/budget.xlsx" },
      { type: "onlyMatchedChanged", value: true },
      { type: "previewChanged", value: true },
      { type: "taskStarted" },
    ];

    // Act
    const running = reduce(actions);
    const ended = reduce(
      [{ type: "taskEnded" }, { type: "status", lines: ["Matched."] }],
      running,
    );

    // Assert
    expect(running).toMatchObject({
      excelPath: "data/budget.xlsx",
      onlyMatched: true,
      preview: true,
      running: true,
    });
    expect(ended.running).toBe(false);
    expect(ended.statusLines).toEqual(["Matched."]);
  });

  it("selection stores indices only", () => {
    // Arrange
    const actions: TransactionMatchAction[] = [
      { type: "bankSelected", index: 1 },
      { type: "excelSelected", index: 0 },
      { type: "pairSelected", pair: { bankIndex: 2, excelIndex: 1 } },
    ];

    // Act
    const state = reduce(actions, loadedState);

    // Assert
    expect(state.selectedBankIndex).toBe(1);
    expect(state.selectedExcelIndex).toBe(0);
    expect(state.selectedPair).toEqual({ bankIndex: 2, excelIndex: 1 });
    expect(state.focus).toBe("pair");
  });

  it("list refresh clears selections that no longer qualify", () => {
    // Arrange
    const selected = reduce(
      [
        { type: "bankSelected", index: 1 },
        { type: "excelSelected", index: 0 },
        { type: "pairSelected", pair: { bankIndex: 2, excelIndex: 1 } },
      ],
      loadedState,
    );
    const repaired = {
      ...list,
      pairs: [{ bank_index: 1, excel_index: 0 }],
    };

    // Act
    const kept = reduce([{ type: "listLoaded", list }], selected);
    const cleared = reduce([{ type: "listLoaded", list: repaired }], selected);

    // Assert
    expect(kept.selectedBankIndex).toBe(1);
    expect(kept.selectedExcelIndex).toBe(0);
    expect(kept.selectedPair).toEqual({ bankIndex: 2, excelIndex: 1 });
    expect(cleared.selectedBankIndex).toBeNull();
    expect(cleared.selectedExcelIndex).toBeNull();
    expect(cleared.selectedPair).toBeNull();
  });

  it("pair, unpair, explain, load, and save enablement", () => {
    // Arrange
    const empty = initialTransactionMatchState;
    const qifOnly = reduce([{ type: "qifPathChosen", path: "a.qif" }]);
    const bankOnly = reduce([{ type: "bankSelected", index: 0 }], loadedState);
    const both = reduce([{ type: "excelSelected", index: 0 }], bankOnly);
    const paired = reduce(
      [{ type: "pairSelected", pair: { bankIndex: 2, excelIndex: 1 } }],
      loadedState,
    );

    // Act
    const states = [empty, qifOnly, loadedState, bankOnly, both, paired].map(
      (state) => transactionEnablement(state, "ready"),
    );

    // Assert
    expect(states[0]).toEqual({
      browse: true,
      load: false,
      autoMatch: false,
      pair: false,
      unpair: false,
      explain: false,
      save: false,
    });
    expect(states[1]?.load).toBe(false);
    expect(states[2]).toMatchObject({
      load: true,
      autoMatch: true,
      save: true,
    });
    expect(states[3]).toMatchObject({ pair: false, explain: true });
    expect(states[4]).toMatchObject({ pair: true, unpair: false });
    expect(states[5]).toMatchObject({ unpair: true, explain: false });
  });

  it.each<MergeSidecarState>(["starting", "restarting", "fatal"])(
    "actions disabled while a task runs or status is not ready (%s)",
    (sidecar) => {
      // Arrange
      const ready = reduce(
        [
          { type: "bankSelected", index: 0 },
          { type: "excelSelected", index: 1 },
          { type: "pairSelected", pair: { bankIndex: 2, excelIndex: 1 } },
        ],
        loadedState,
      );
      const running = reduce([{ type: "taskStarted" }], ready);
      const allOff = {
        browse: false,
        load: false,
        autoMatch: false,
        pair: false,
        unpair: false,
        explain: false,
        save: false,
      };

      // Act
      const notReady = transactionEnablement(ready, sidecar);
      const whileRunning = transactionEnablement(running, "ready");

      // Assert
      expect(notReady).toEqual(allOff);
      expect(whileRunning).toEqual(allOff);
    },
  );

  it("invalid params clears selection and requests a list refresh", () => {
    // Arrange
    const selected = reduce([{ type: "bankSelected", index: 0 }], loadedState);

    // Act
    const state = reduce(
      [
        {
          type: "failed",
          error: { code: -32602, message: "invalid params" },
        },
      ],
      selected,
    );

    // Assert
    expect(state.selectedBankIndex).toBeNull();
    expect(state.needsRefresh).toBe(true);
    expect(state.alert).toEqual({ severity: "error", text: "invalid params" });
  });

  it("input parse error resets load state", () => {
    // Arrange
    const selected = reduce([{ type: "bankSelected", index: 0 }], loadedState);

    // Act
    const state = reduce(
      [
        {
          type: "failed",
          error: {
            code: -32004,
            message: "input_parse_error",
            data: { detail: "bad header" },
          },
        },
      ],
      selected,
    );

    // Assert
    expect(state.loaded).toBe(false);
    expect(state.list).toBeNull();
    expect(state.selectedBankIndex).toBeNull();
    expect(state.alert?.text).toBe("input_parse_error: bad header");
  });

  it("protocol mismatch disables every action", () => {
    // Arrange
    const error = { code: -32001, message: "protocol_version_mismatch" };

    // Act
    const state = reduce([{ type: "failed", error }], loadedState);
    const enablement = transactionEnablement(state, "ready");

    // Assert
    expect(state.fatal).toBe(true);
    expect(state.alert?.severity).toBe("fatal");
    expect(Object.values(enablement)).toEqual(Array(7).fill(false));
  });

  it("busy leaves state unchanged with a warning", () => {
    // Arrange
    const error = { code: -32007, message: "busy" };

    // Act
    const state = reduce([{ type: "failed", error }], loadedState);

    // Assert
    expect(state).toEqual({
      ...loadedState,
      alert: { severity: "warning", text: "Another operation is running." },
    });
  });

  it("internal error leaves state unchanged", () => {
    // Arrange
    const error = { code: -32603, message: "internal error" };

    // Act
    const state = reduce([{ type: "failed", error }], loadedState);

    // Assert
    expect(state).toEqual({
      ...loadedState,
      alert: {
        severity: "error",
        text: "Internal error (code -32603): internal error",
      },
    });
  });

  it("cancelled shows Cancelled. and task_not_found on cancel is ignored", () => {
    // Arrange
    const cancelled = { code: -32006, message: "task_cancelled" };
    const notFound = { code: -32005, message: "task_not_found" };

    // Act
    const afterCancel = reduce(
      [{ type: "failed", error: cancelled }],
      loadedState,
    );
    const afterNotFound = reduce(
      [{ type: "failed", error: notFound, cancelling: true }],
      loadedState,
    );

    // Assert
    expect(afterCancel.statusLines).toEqual(["Cancelled."]);
    expect(afterCancel.alert).toBeNull();
    expect(afterNotFound).toBe(loadedState);
  });

  it("selection details follow the focused table and ignore stale indices", () => {
    // Arrange
    const rows = deriveTransactionRows(list);
    const bank = reduce([{ type: "bankSelected", index: 0 }], loadedState);
    const excel = reduce([{ type: "excelSelected", index: 0 }], loadedState);
    const pair = reduce(
      [{ type: "pairSelected", pair: { bankIndex: 2, excelIndex: 1 } }],
      loadedState,
    );
    const stale = reduce([{ type: "bankSelected", index: 9 }], loadedState);

    // Act
    const details = [loadedState, bank, excel, pair, stale].map((state) =>
      selectionDetails(state, rows),
    );

    // Assert
    expect(details[0]).toEqual([]);
    expect(details[1]?.[0]).toBe("Date: 2024-01-10");
    expect(details[2]?.[0]).toBe("TxnID: G-0");
    expect(details[3]?.[0]).toBe("[Excel]");
    expect(details[4]).toEqual([]);
  });
});
