import { ErrorCode, type TaskError } from "../../shared/protocol/v1-methods";
import { describeTaskError, type DescribedError } from "./errorMessages";
import type { MergeSidecarState } from "./mergeApi";
import {
  bankDetails,
  defaultOutputPath,
  excelDetails,
  pairDetails,
  type TransactionList,
  type TransactionRows,
} from "./rowFormat";

/** A selected pair, held as protocol indices (MD4). */
export interface PairSelection {
  readonly bankIndex: number;
  readonly excelIndex: number;
}

/** The table whose selection the details panel shows. */
export type DetailsFocus = "bank" | "excel" | "pair" | null;

/** State of the transaction matching view (MD1). Selections hold indices only. */
export interface TransactionMatchState {
  readonly qifPath: string;
  readonly excelPath: string;
  readonly outputPath: string;
  readonly onlyMatched: boolean;
  readonly preview: boolean;
  readonly loaded: boolean;
  readonly list: TransactionList | null;
  readonly selectedBankIndex: number | null;
  readonly selectedExcelIndex: number | null;
  readonly selectedPair: PairSelection | null;
  readonly focus: DetailsFocus;
  readonly running: boolean;
  readonly statusLines: readonly string[];
  readonly alert: DescribedError | null;
  readonly fatal: boolean;
  readonly needsRefresh: boolean;
}

/** Actions of the transaction matching view. */
export type TransactionMatchAction =
  | { readonly type: "qifPathChosen"; readonly path: string }
  | { readonly type: "excelPathChosen"; readonly path: string }
  | { readonly type: "outputPathChosen"; readonly path: string }
  | { readonly type: "onlyMatchedChanged"; readonly value: boolean }
  | { readonly type: "previewChanged"; readonly value: boolean }
  | { readonly type: "taskStarted" }
  | { readonly type: "taskEnded" }
  | { readonly type: "loaded"; readonly lines: readonly string[] }
  | { readonly type: "status"; readonly lines: readonly string[] }
  | { readonly type: "listLoaded"; readonly list: TransactionList }
  | { readonly type: "bankSelected"; readonly index: number }
  | { readonly type: "excelSelected"; readonly index: number }
  | { readonly type: "pairSelected"; readonly pair: PairSelection }
  | {
      readonly type: "failed";
      readonly error: TaskError;
      readonly cancelling?: boolean;
    };

/** The state before any file is chosen. */
export const initialTransactionMatchState: TransactionMatchState = {
  qifPath: "",
  excelPath: "",
  outputPath: "",
  onlyMatched: false,
  preview: false,
  loaded: false,
  list: null,
  selectedBankIndex: null,
  selectedExcelIndex: null,
  selectedPair: null,
  focus: null,
  running: false,
  statusLines: [],
  alert: null,
  fatal: false,
  needsRefresh: false,
};

const clearedSelection: Pick<
  TransactionMatchState,
  "selectedBankIndex" | "selectedExcelIndex" | "selectedPair"
> = {
  selectedBankIndex: null,
  selectedExcelIndex: null,
  selectedPair: null,
};

/**
 * Return `index` when it is in `allowed`, otherwise null.
 *
 * @param index A selected index or null.
 * @param allowed The indices that still qualify.
 * @returns The kept index or null.
 */
export function keepIndex(
  index: number | null,
  allowed: ReadonlySet<number>,
): number | null {
  return index !== null && allowed.has(index) ? index : null;
}

/** Keep the selections that still qualify after a list refresh. */
function applyList(
  state: TransactionMatchState,
  list: TransactionList,
): TransactionMatchState {
  const pairedBank = new Set(list.pairs.map((pair) => pair.bank_index));
  const pairedExcel = new Set(list.pairs.map((pair) => pair.excel_index));
  const pairKeys = new Set(
    list.pairs.map(
      (pair) => `${String(pair.bank_index)}:${String(pair.excel_index)}`,
    ),
  );
  const unmatchedBank = new Set(
    list.bank.map((row) => row.index).filter((index) => !pairedBank.has(index)),
  );
  const unmatchedExcel = new Set(
    list.excel
      .map((row) => row.index)
      .filter((index) => !pairedExcel.has(index)),
  );
  const pair = state.selectedPair;
  return {
    ...state,
    list,
    needsRefresh: false,
    selectedBankIndex: keepIndex(state.selectedBankIndex, unmatchedBank),
    selectedExcelIndex: keepIndex(state.selectedExcelIndex, unmatchedExcel),
    selectedPair:
      pair !== null &&
      pairKeys.has(`${String(pair.bankIndex)}:${String(pair.excelIndex)}`)
        ? pair
        : null,
  };
}

/** Apply a D4 error: show it and apply its state effect (spec `### Error handling (D4)`). */
function applyError(
  state: TransactionMatchState,
  error: TaskError,
  cancelling: boolean,
): TransactionMatchState {
  const described = describeTaskError(error, {
    scope: "transactions",
    cancelling,
  });
  if (described === null) {
    return state;
  }
  if (described.severity === "info") {
    return { ...state, statusLines: [described.text], alert: null };
  }
  const next = { ...state, alert: described };
  switch (error.code) {
    case ErrorCode.invalidParams:
      return { ...next, ...clearedSelection, needsRefresh: true };
    case ErrorCode.protocolVersionMismatch:
      return { ...next, fatal: true };
    case ErrorCode.inputParseError:
      return { ...next, ...clearedSelection, loaded: false, list: null };
    default:
      return next;
  }
}

/**
 * The transaction view reducer.
 *
 * @param state The current state.
 * @param action The action.
 * @returns The next state.
 */
export function transactionMatchReducer(
  state: TransactionMatchState,
  action: TransactionMatchAction,
): TransactionMatchState {
  switch (action.type) {
    case "qifPathChosen":
      return {
        ...state,
        qifPath: action.path,
        outputPath:
          state.outputPath === ""
            ? defaultOutputPath(action.path)
            : state.outputPath,
      };
    case "excelPathChosen":
      return { ...state, excelPath: action.path };
    case "outputPathChosen":
      return { ...state, outputPath: action.path };
    case "onlyMatchedChanged":
      return { ...state, onlyMatched: action.value };
    case "previewChanged":
      return { ...state, preview: action.value };
    case "taskStarted":
      return { ...state, running: true, alert: null };
    case "taskEnded":
      return { ...state, running: false };
    case "loaded":
      return {
        ...state,
        ...clearedSelection,
        loaded: true,
        list: null,
        statusLines: action.lines,
        alert: null,
      };
    case "status":
      return { ...state, statusLines: action.lines, alert: null };
    case "listLoaded":
      return applyList(state, action.list);
    case "bankSelected":
      return { ...state, selectedBankIndex: action.index, focus: "bank" };
    case "excelSelected":
      return { ...state, selectedExcelIndex: action.index, focus: "excel" };
    case "pairSelected":
      return { ...state, selectedPair: action.pair, focus: "pair" };
    case "failed":
      return applyError(state, action.error, action.cancelling === true);
  }
}

/** Which controls of the transaction view are enabled. */
export interface TransactionEnablement {
  readonly browse: boolean;
  readonly load: boolean;
  readonly autoMatch: boolean;
  readonly pair: boolean;
  readonly unpair: boolean;
  readonly explain: boolean;
  readonly save: boolean;
}

/**
 * Return the enabled controls: every action is disabled while a task runs, after a
 * protocol mismatch, and while the sidecar is not `ready`.
 *
 * @param state The view state.
 * @param sidecar The sidecar state.
 * @returns The enablement of each control.
 */
export function transactionEnablement(
  state: TransactionMatchState,
  sidecar: MergeSidecarState,
): TransactionEnablement {
  const idle = !state.running && !state.fatal && sidecar === "ready";
  const bankSelected = state.selectedBankIndex !== null;
  return {
    browse: idle,
    load: idle && state.qifPath !== "" && state.excelPath !== "",
    autoMatch: idle && state.loaded,
    pair: idle && bankSelected && state.selectedExcelIndex !== null,
    unpair: idle && state.selectedPair !== null,
    explain: idle && bankSelected,
    save: idle && state.loaded,
  };
}

/**
 * Return the details lines of the focused selection, or none when nothing is focused
 * or the focused row is no longer in `rows`.
 *
 * @param state The view state.
 * @param rows The rows derived from the current list.
 * @returns The details lines.
 */
export function selectionDetails(
  state: TransactionMatchState,
  rows: TransactionRows,
): readonly string[] {
  const pair = rows.pairs.find(
    (entry) => entry.bank.index === state.selectedPair?.bankIndex,
  );
  const bank = rows.unmatchedBank.find(
    (row) => row.index === state.selectedBankIndex,
  );
  const excel = rows.unmatchedExcel.find(
    (row) => row.index === state.selectedExcelIndex,
  );
  if (state.focus === "pair" && pair !== undefined) {
    return pairDetails(pair);
  }
  if (state.focus === "bank" && bank !== undefined) {
    return bankDetails(bank);
  }
  if (state.focus === "excel" && excel !== undefined) {
    return excelDetails(excel);
  }
  return [];
}
