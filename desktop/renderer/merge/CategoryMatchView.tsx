import { useReducer, type JSX } from "react";

import type { FileFilter } from "../../shared/ipc/bridge-api";
import type { CategoryRow } from "../../shared/protocol/v1-methods";
import {
  categoryEnablement,
  categoryMatchReducer,
  initialCategoryMatchState,
  type CategoryList,
  type CategoryPairSelection,
} from "./categoryMatchReducer";
import { IndexedRowTable, type IndexedRow } from "./IndexedRowTable";
import { callMethod, useMergeApi, useMergeStatus } from "./mergeApi";
import { defaultNormalizedPath, saveStatusLine } from "./rowFormat";
import { TaskStatusBar } from "./TaskStatusBar";
import { createActionRunner, useSidecarTask } from "./useSidecarTask";

const workbookFilters: readonly FileFilter[] = [
  { name: "Excel workbooks", extensions: ["xlsx"] },
];

/** Properties of CategoryMatchView. */
export interface CategoryMatchViewProps {
  /** The Excel workbook path chosen in the transaction view. */
  readonly excelPath: string;
}

/** The three category tables, each row keyed by its protocol index. */
interface CategoryRows {
  readonly unmatchedQif: readonly IndexedRow[];
  readonly unmatchedExcel: readonly IndexedRow[];
  /** Pair rows are keyed by `excel_index`, which identifies a pair (MD4). */
  readonly pairs: readonly IndexedRow[];
  /** The shown pairs as selections, in the order of `pairs`. */
  readonly pairSelections: readonly CategoryPairSelection[];
}

/** One-cell rows for the categories whose index is not in `paired`. */
function unmatchedRows(
  rows: readonly CategoryRow[],
  paired: ReadonlySet<number>,
): IndexedRow[] {
  return rows
    .filter((row) => !paired.has(row.index))
    .map((row) => ({ index: row.index, cells: [row.name] }));
}

/**
 * Derive the category tables from one list result. A pair that names a missing row is
 * skipped rather than shown with an empty name.
 */
function deriveCategoryRows(list: CategoryList | null): CategoryRows {
  if (list === null) {
    return {
      unmatchedQif: [],
      unmatchedExcel: [],
      pairs: [],
      pairSelections: [],
    };
  }
  const qifNames = new Map(list.qif.map((row) => [row.index, row.name]));
  const excelNames = new Map(list.excel.map((row) => [row.index, row.name]));
  const shown = list.pairs.flatMap((pair) => {
    const excel = excelNames.get(pair.excel_index);
    const qif = qifNames.get(pair.qif_index);
    return excel === undefined || qif === undefined
      ? []
      : [{ pair, cells: [excel, qif] }];
  });
  return {
    unmatchedQif: unmatchedRows(
      list.qif,
      new Set(list.pairs.map((pair) => pair.qif_index)),
    ),
    unmatchedExcel: unmatchedRows(
      list.excel,
      new Set(list.pairs.map((pair) => pair.excel_index)),
    ),
    pairs: shown.map((entry) => ({
      index: entry.pair.excel_index,
      cells: entry.cells,
    })),
    pairSelections: shown.map((entry) => ({
      excelIndex: entry.pair.excel_index,
      qifIndex: entry.pair.qif_index,
    })),
  };
}

/**
 * The category matching view: Run, the three category tables addressed by protocol
 * index, Pair, Unpair, and the normalized workbook save (spec `### Category matching
 * view`).
 *
 * @param props The view properties.
 * @returns The view.
 */
export function CategoryMatchView({
  excelPath,
}: CategoryMatchViewProps): JSX.Element {
  const api = useMergeApi();
  const sidecar = useMergeStatus();
  const task = useSidecarTask();
  const [state, dispatch] = useReducer(
    categoryMatchReducer,
    initialCategoryMatchState,
  );
  const enabled = categoryEnablement(state, sidecar);
  const rows = deriveCategoryRows(state.list);

  const refreshList = async (): Promise<void> => {
    const outcome = await callMethod(api, "match.categories.list", {});
    if (outcome.ok) {
      dispatch({ type: "listLoaded", list: outcome.result });
    } else {
      dispatch({ type: "failed", error: outcome.error });
    }
  };

  const { runAction, callOrFail, runTask, cancel } = createActionRunner(
    api,
    task,
    dispatch,
    refreshList,
  );

  // MD15: no threshold is sent, so the sidecar default applies.
  const run = (): void => {
    runAction(async () => {
      const result = await runTask("match.categories.run", {});
      if (result === null) {
        return;
      }
      dispatch({ type: "ran", result });
      await refreshList();
    });
  };

  const pair = (excelIndex: number, qifIndex: number): void => {
    runAction(async () => {
      const result = await callOrFail("match.categories.pair", {
        excel_index: excelIndex,
        qif_index: qifIndex,
      });
      if (result === null) {
        return;
      }
      dispatch({ type: "status", lines: ["Matched."] });
      await refreshList();
    });
  };

  const unpair = (excelIndex: number): void => {
    runAction(async () => {
      const result = await callOrFail("match.categories.unpair", {
        excel_index: excelIndex,
      });
      if (result === null) {
        return;
      }
      dispatch({ type: "status", lines: ["Unmatched selected pair."] });
      await refreshList();
    });
  };

  // MD9: the native save dialog confirms overwrite, so overwrite is sent as true.
  const save = (): void => {
    runAction(async () => {
      const path = await api.saveFile({
        title: "Save the normalized workbook",
        defaultPath: defaultNormalizedPath(excelPath),
        filters: workbookFilters,
      });
      if (path === null) {
        return;
      }
      const result = await runTask("session.save", {
        target: "normalized_excel",
        output_path: path,
        overwrite: true,
      });
      if (result === null) {
        return;
      }
      dispatch({ type: "status", lines: [saveStatusLine(result)] });
    });
  };

  const qifIndex = state.selectedQifIndex;
  const excelIndex = state.selectedExcelIndex;
  const selectedPair = state.selectedPair;

  return (
    <section aria-label="Category matching">
      <div>
        <button type="button" disabled={!enabled.run} onClick={run}>
          Run category matching
        </button>
        <button
          type="button"
          disabled={!enabled.pair}
          onClick={
            qifIndex === null || excelIndex === null
              ? undefined
              : () => {
                  pair(excelIndex, qifIndex);
                }
          }
        >
          Pair categories
        </button>
        <button
          type="button"
          disabled={!enabled.unpair}
          onClick={
            selectedPair === null
              ? undefined
              : () => {
                  unpair(selectedPair.excelIndex);
                }
          }
        >
          Unpair categories
        </button>
        <button type="button" disabled={!enabled.save} onClick={save}>
          Save normalized workbook
        </button>
      </div>
      <IndexedRowTable
        caption="Unmatched QIF categories"
        columns={["QIF category"]}
        rows={rows.unmatchedQif}
        selectedIndex={qifIndex}
        onSelect={(index) => {
          dispatch({ type: "qifSelected", index });
        }}
      />
      <IndexedRowTable
        caption="Category pairs"
        columns={["Excel category", "QIF category"]}
        rows={rows.pairs}
        selectedIndex={selectedPair?.excelIndex ?? null}
        onSelect={(index) => {
          // Pair rows are keyed by excel index; the pair with that index is selected.
          rows.pairSelections
            .filter((entry) => entry.excelIndex === index)
            .forEach((entry) => {
              dispatch({ type: "pairSelected", pair: entry });
            });
        }}
      />
      <IndexedRowTable
        caption="Unmatched Excel categories"
        columns={["Excel category"]}
        rows={rows.unmatchedExcel}
        selectedIndex={excelIndex}
        onSelect={(index) => {
          dispatch({ type: "excelSelected", index });
        }}
      />
      <TaskStatusBar
        label="Category status"
        statusLines={state.statusLines}
        alert={state.alert}
        running={task.state.running}
        fraction={task.state.fraction}
        message={task.state.message}
        onCancel={cancel}
      />
    </section>
  );
}
