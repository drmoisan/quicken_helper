import {
  categoryEnablement,
  categoryMatchReducer,
  initialCategoryMatchState,
  type CategoryMatchAction,
  type CategoryMatchState,
} from "../../../../desktop/renderer/merge/categoryMatchReducer";
import type { MergeSidecarState } from "../../../../desktop/renderer/merge/mergeApi";

/** Apply actions in order to the initial state, or to `start` when given. */
function reduce(
  actions: readonly CategoryMatchAction[],
  start: CategoryMatchState = initialCategoryMatchState,
): CategoryMatchState {
  return actions.reduce(categoryMatchReducer, start);
}

const category = (index: number, name: string, paired: number | null) => ({
  index,
  name,
  paired_index: paired,
});

const list = {
  qif: [category(0, "Auto", null), category(1, "Food", 0)],
  excel: [category(0, "Groceries", 1), category(1, "Fuel", null)],
  pairs: [{ excel_index: 0, qif_index: 1 }],
};

const listedState = reduce([{ type: "listLoaded", list }]);

describe("categoryMatchReducer", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("list result stores rows by index", () => {
    // Arrange
    const action: CategoryMatchAction = { type: "listLoaded", list };

    // Act
    const state = reduce([action]);

    // Assert
    expect(state.list).toBe(list);
    expect(state.list?.qif.map((row) => row.index)).toEqual([0, 1]);
    expect(state.needsRefresh).toBe(false);
  });

  it("summary counts from the run result", () => {
    // Arrange
    const result = {
      pair_count: 2,
      unmatched_qif_count: 1,
      unmatched_excel_count: 4,
    };

    // Act
    const state = reduce([
      { type: "taskStarted" },
      { type: "ran", result },
      { type: "taskEnded" },
    ]);

    // Assert
    expect(state.statusLines).toEqual([
      "Found categories: QIF 3, Excel 6; pairs 2.",
    ]);
    expect(state.running).toBe(false);
  });

  it("list refresh clears stale selections", () => {
    // Arrange
    const selected = reduce(
      [
        { type: "qifSelected", index: 0 },
        { type: "excelSelected", index: 1 },
        { type: "pairSelected", pair: { excelIndex: 0, qifIndex: 1 } },
      ],
      listedState,
    );
    const repaired = { ...list, pairs: [{ excel_index: 1, qif_index: 0 }] };

    // Act
    const kept = reduce([{ type: "listLoaded", list }], selected);
    const cleared = reduce([{ type: "listLoaded", list: repaired }], selected);

    // Assert
    expect(kept.selectedQifIndex).toBe(0);
    expect(kept.selectedExcelIndex).toBe(1);
    expect(kept.selectedPair).toEqual({ excelIndex: 0, qifIndex: 1 });
    expect(cleared.selectedQifIndex).toBeNull();
    expect(cleared.selectedExcelIndex).toBeNull();
    expect(cleared.selectedPair).toBeNull();
  });

  it("pair and unpair enablement", () => {
    // Arrange
    const qifOnly = reduce([{ type: "qifSelected", index: 0 }], listedState);
    const both = reduce([{ type: "excelSelected", index: 1 }], qifOnly);
    const paired = reduce(
      [{ type: "pairSelected", pair: { excelIndex: 0, qifIndex: 1 } }],
      listedState,
    );

    // Act
    const states = [initialCategoryMatchState, qifOnly, both, paired].map(
      (state) => categoryEnablement(state, "ready"),
    );

    // Assert
    expect(states[0]).toEqual({
      run: true,
      pair: false,
      unpair: false,
      save: false,
    });
    expect(states[1]).toMatchObject({ pair: false, save: true });
    expect(states[2]).toMatchObject({ pair: true, unpair: false });
    expect(states[3]).toMatchObject({ unpair: true });
  });

  it.each<MergeSidecarState>(["starting", "restarting", "fatal"])(
    "actions disabled while a task runs or status is not ready (%s)",
    (sidecar) => {
      // Arrange
      const ready = reduce(
        [
          { type: "qifSelected", index: 0 },
          { type: "excelSelected", index: 1 },
          { type: "pairSelected", pair: { excelIndex: 0, qifIndex: 1 } },
        ],
        listedState,
      );
      const running = reduce([{ type: "taskStarted" }], ready);
      const allOff = { run: false, pair: false, unpair: false, save: false };

      // Act
      const notReady = categoryEnablement(ready, sidecar);
      const whileRunning = categoryEnablement(running, "ready");

      // Assert
      expect(notReady).toEqual(allOff);
      expect(whileRunning).toEqual(allOff);
    },
  );

  it("invalid params clears selection and requests a list refresh", () => {
    // Arrange
    const selected = reduce([{ type: "qifSelected", index: 0 }], listedState);

    // Act
    const state = reduce(
      [{ type: "failed", error: { code: -32602, message: "invalid params" } }],
      selected,
    );

    // Assert
    expect(state.selectedQifIndex).toBeNull();
    expect(state.needsRefresh).toBe(true);
    expect(state.alert).toEqual({ severity: "error", text: "invalid params" });
  });

  it("protocol mismatch disables every action", () => {
    // Arrange
    const error = { code: -32001, message: "protocol_version_mismatch" };

    // Act
    const state = reduce([{ type: "failed", error }], listedState);

    // Assert
    expect(state.fatal).toBe(true);
    expect(Object.values(categoryEnablement(state, "ready"))).toEqual(
      Array(4).fill(false),
    );
  });

  it("busy leaves state unchanged with a warning", () => {
    // Arrange
    const error = { code: -32007, message: "busy" };

    // Act
    const state = reduce([{ type: "failed", error }], listedState);

    // Assert
    expect(state).toEqual({
      ...listedState,
      alert: { severity: "warning", text: "Another operation is running." },
    });
  });

  it("invalid state, cancelled, and ignored errors", () => {
    // Arrange
    const invalidState = { code: -32002, message: "invalid_state" };
    const cancelled = { code: -32006, message: "task_cancelled" };
    const notFound = { code: -32005, message: "task_not_found" };

    // Act
    const afterInvalid = reduce(
      [{ type: "failed", error: invalidState }],
      listedState,
    );
    const afterCancel = reduce(
      [
        { type: "status", lines: ["Paired."] },
        { type: "failed", error: cancelled },
      ],
      listedState,
    );
    const afterNotFound = reduce(
      [{ type: "failed", error: notFound, cancelling: true }],
      listedState,
    );

    // Assert
    expect(afterInvalid.alert?.text).toBe("Run transaction matching first.");
    expect(afterCancel.statusLines).toEqual(["Cancelled."]);
    expect(afterNotFound).toBe(listedState);
  });
});
