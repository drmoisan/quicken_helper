import { useEffect, useReducer, type JSX } from "react";

import type { FileFilter } from "../../shared/ipc/bridge-api";
import { IndexedRowTable } from "./IndexedRowTable";
import { callMethod, useMergeApi, useMergeStatus } from "./mergeApi";
import {
  autoMatchStatusLine,
  bankCells,
  deriveTransactionRows,
  excelCells,
  loadStatusLines,
  pairCells,
  saveStatusLine,
  type TransactionRows,
} from "./rowFormat";
import { TaskStatusBar } from "./TaskStatusBar";
import {
  initialTransactionMatchState,
  selectionDetails,
  transactionEnablement,
  transactionMatchReducer,
} from "./transactionMatchReducer";
import { createActionRunner, useSidecarTask } from "./useSidecarTask";

const qifFilters: readonly FileFilter[] = [
  { name: "QIF files", extensions: ["qif"] },
];
const workbookFilters: readonly FileFilter[] = [
  { name: "Excel workbooks", extensions: ["xlsx"] },
];
const emptyRows: TransactionRows = {
  unmatchedBank: [],
  unmatchedExcel: [],
  pairs: [],
};

/** Properties of TransactionMatchView. */
export interface TransactionMatchViewProps {
  /** Called with the number of matched pairs whenever it changes. */
  readonly onPairCountChange: (count: number) => void;
  /** Called with the Excel workbook path whenever it changes. */
  readonly onExcelPathChange: (path: string) => void;
}

/**
 * The transaction matching view: files, options, actions, the three tables addressed by
 * protocol index, the details panel, and the task status (spec `### Transaction matching
 * view`).
 *
 * @param props The view properties.
 * @returns The view.
 */
export function TransactionMatchView({
  onPairCountChange,
  onExcelPathChange,
}: TransactionMatchViewProps): JSX.Element {
  const api = useMergeApi();
  const sidecar = useMergeStatus();
  const task = useSidecarTask();
  const [state, dispatch] = useReducer(
    transactionMatchReducer,
    initialTransactionMatchState,
  );
  const enabled = transactionEnablement(state, sidecar);
  const rows =
    state.list === null ? emptyRows : deriveTransactionRows(state.list);
  const pairCount = rows.pairs.length;

  useEffect(() => {
    onPairCountChange(pairCount);
  }, [pairCount, onPairCountChange]);

  useEffect(() => {
    onExcelPathChange(state.excelPath);
  }, [state.excelPath, onExcelPathChange]);

  const refreshList = async (): Promise<void> => {
    const outcome = await callMethod(api, "match.transactions.list", {});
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

  // Open-file dialog for one input path; a cancelled dialog changes nothing.
  const browseInput = (
    title: string,
    filters: readonly FileFilter[],
    chosen: (path: string) => void,
  ): void => {
    runAction(async () => {
      const path = (await api.openFile({ title, filters }))?.at(0);
      if (path !== undefined) {
        chosen(path);
      }
    });
  };

  const browseQif = (): void => {
    browseInput("Choose the input QIF", qifFilters, (path) => {
      dispatch({ type: "qifPathChosen", path });
    });
  };

  const browseExcel = (): void => {
    browseInput("Choose the Excel workbook", workbookFilters, (path) => {
      dispatch({ type: "excelPathChosen", path });
    });
  };

  const browseOutput = (): void => {
    runAction(async () => {
      const path = await api.saveFile({
        title: "Choose the output QIF",
        defaultPath: state.outputPath,
        filters: qifFilters,
      });
      if (path !== null) {
        dispatch({ type: "outputPathChosen", path });
      }
    });
  };

  // MD7: the Excel load runs only after the QIF load succeeds.
  const load = (): void => {
    runAction(async () => {
      const qif = await runTask("session.load_qif", { path: state.qifPath });
      if (qif === null) {
        return;
      }
      const excel = await runTask("session.load_excel", {
        path: state.excelPath,
      });
      if (excel === null) {
        return;
      }
      dispatch({ type: "loaded", lines: loadStatusLines(qif, excel) });
    });
  };

  // MD15: no min_score is sent, so the sidecar default applies.
  const autoMatch = (): void => {
    runAction(async () => {
      const result = await runTask("match.transactions.run", {});
      if (result === null) {
        return;
      }
      dispatch({ type: "status", lines: [autoMatchStatusLine(result)] });
      await refreshList();
    });
  };

  const pair = (bankIndex: number, excelIndex: number): void => {
    runAction(async () => {
      const result = await callOrFail("match.transactions.pair", {
        bank_index: bankIndex,
        excel_index: excelIndex,
      });
      if (result === null) {
        return;
      }
      dispatch({ type: "status", lines: ["Matched."] });
      await refreshList();
    });
  };

  // MD16: unpair acts on the selected pair only, by its stored bank index.
  const unpair = (bankIndex: number): void => {
    runAction(async () => {
      const result = await callOrFail("match.transactions.unpair", {
        bank_index: bankIndex,
      });
      if (result === null) {
        return;
      }
      dispatch({ type: "status", lines: ["Unmatched selected pair."] });
      await refreshList();
    });
  };

  // The reason is read from the bank row whose protocol index is the stored index.
  const explain = (bankIndex: number): void => {
    runAction(async () => {
      const list = await callOrFail("match.transactions.list", {
        include_reasons: true,
      });
      if (list === null) {
        return;
      }
      dispatch({ type: "listLoaded", list });
      const reason = list.bank.find(
        (row) => row.index === bankIndex,
      )?.nonmatch_reason;
      dispatch({
        type: "status",
        lines: [reason ?? "No reason was reported for this transaction."],
      });
    });
  };

  // MD9: the native save dialog confirms overwrite, so overwrite is sent as true.
  const save = (): void => {
    runAction(async () => {
      const path = await api.saveFile({
        title: "Save the updated QIF",
        defaultPath: state.outputPath,
        filters: qifFilters,
      });
      if (path === null) {
        return;
      }
      dispatch({ type: "outputPathChosen", path });
      const result = await runTask("session.save", {
        target: "merged_qif",
        output_path: path,
        only_matched: state.onlyMatched,
        overwrite: true,
      });
      if (result === null) {
        return;
      }
      dispatch({ type: "status", lines: [saveStatusLine(result)] });
    });
  };

  const bankIndex = state.selectedBankIndex;
  const excelIndex = state.selectedExcelIndex;
  const selectedPair = state.selectedPair;
  const details = selectionDetails(state, rows);

  return (
    <section aria-label="Transaction matching">
      <fieldset>
        <legend>Files</legend>
        <label>
          Input QIF
          <input type="text" readOnly value={state.qifPath} />
        </label>
        <button
          type="button"
          aria-label="Browse for the input QIF"
          disabled={!enabled.browse}
          onClick={browseQif}
        >
          Browse…
        </button>
        <label>
          Excel workbook
          <input type="text" readOnly value={state.excelPath} />
        </label>
        <button
          type="button"
          aria-label="Browse for the Excel workbook"
          disabled={!enabled.browse}
          onClick={browseExcel}
        >
          Browse…
        </button>
        <label>
          Output QIF
          <input type="text" readOnly value={state.outputPath} />
        </label>
        <button
          type="button"
          aria-label="Browse for the output QIF"
          disabled={!enabled.browse}
          onClick={browseOutput}
        >
          Browse…
        </button>
      </fieldset>
      <label>
        <input
          type="checkbox"
          checked={state.onlyMatched}
          onChange={(event) => {
            dispatch({
              type: "onlyMatchedChanged",
              value: event.target.checked,
            });
          }}
        />
        Output only matched items
      </label>
      <label>
        <input
          type="checkbox"
          checked={state.preview}
          onChange={(event) => {
            dispatch({ type: "previewChanged", value: event.target.checked });
          }}
        />
        Preview
      </label>
      <div>
        <button type="button" disabled={!enabled.load} onClick={load}>
          Load
        </button>
        <button type="button" disabled={!enabled.autoMatch} onClick={autoMatch}>
          Auto-match
        </button>
        <button
          type="button"
          disabled={!enabled.pair}
          onClick={
            bankIndex === null || excelIndex === null
              ? undefined
              : () => {
                  pair(bankIndex, excelIndex);
                }
          }
        >
          Pair
        </button>
        <button
          type="button"
          disabled={!enabled.unpair}
          onClick={
            selectedPair === null
              ? undefined
              : () => {
                  unpair(selectedPair.bankIndex);
                }
          }
        >
          Unpair
        </button>
        <button
          type="button"
          disabled={!enabled.explain}
          onClick={
            bankIndex === null
              ? undefined
              : () => {
                  explain(bankIndex);
                }
          }
        >
          Why not matched?
        </button>
        <button type="button" disabled={!enabled.save} onClick={save}>
          Save
        </button>
      </div>
      <IndexedRowTable
        caption="Unmatched QIF"
        columns={["Date", "Amount", "Payee"]}
        rows={rows.unmatchedBank.map((row) => ({
          index: row.index,
          cells: bankCells(row),
        }))}
        selectedIndex={bankIndex}
        onSelect={(index) => {
          dispatch({ type: "bankSelected", index });
        }}
      />
      <IndexedRowTable
        caption="Matched pairs"
        columns={[
          "QIF Date",
          "Amount",
          "Payee",
          "Excel ID",
          "Excel Date",
          "Amount",
          "Splits",
        ]}
        rows={rows.pairs.map((entry) => ({
          index: entry.bank.index,
          cells: pairCells(entry),
        }))}
        selectedIndex={selectedPair?.bankIndex ?? null}
        onSelect={(index) => {
          // Pair rows are keyed by bank index; the pair with that index is selected.
          rows.pairs
            .filter((entry) => entry.bank.index === index)
            .forEach((entry) => {
              dispatch({
                type: "pairSelected",
                pair: {
                  bankIndex: entry.bank.index,
                  excelIndex: entry.excel.index,
                },
              });
            });
        }}
      />
      <IndexedRowTable
        caption="Unmatched Excel"
        columns={["ID", "Date", "Amount", "Splits"]}
        rows={rows.unmatchedExcel.map((row) => ({
          index: row.index,
          cells: excelCells(row),
        }))}
        selectedIndex={excelIndex}
        onSelect={(index) => {
          dispatch({ type: "excelSelected", index });
        }}
      />
      {state.preview ? (
        <section aria-label="Details">
          {details.map((line, position) => (
            <p key={String(position)}>{line}</p>
          ))}
        </section>
      ) : null}
      <TaskStatusBar
        label="Transaction status"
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
