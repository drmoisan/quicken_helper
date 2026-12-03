import {
  ErrorCode,
  type MethodMap,
  type TaskError,
} from "../../shared/protocol/v1-methods";
import { describeTaskError, type DescribedError } from "./errorMessages";
import type { MergeSidecarState } from "./mergeApi";
import { categorySummaryLine, type TaskResult } from "./rowFormat";
import { keepIndex } from "./transactionMatchReducer";

/** The result of `match.categories.list`. */
export type CategoryList = MethodMap["match.categories.list"]["result"];

/** A selected category pair, held as protocol indices (MD4). */
export interface CategoryPairSelection {
  readonly excelIndex: number;
  readonly qifIndex: number;
}

/** State of the category matching view (MD1). Selections hold indices only. */
export interface CategoryMatchState {
  readonly list: CategoryList | null;
  readonly selectedQifIndex: number | null;
  readonly selectedExcelIndex: number | null;
  readonly selectedPair: CategoryPairSelection | null;
  readonly running: boolean;
  readonly statusLines: readonly string[];
  readonly alert: DescribedError | null;
  readonly fatal: boolean;
  readonly needsRefresh: boolean;
}

/** Actions of the category matching view. */
export type CategoryMatchAction =
  | { readonly type: "taskStarted" }
  | { readonly type: "taskEnded" }
  | { readonly type: "ran"; readonly result: TaskResult }
  | { readonly type: "status"; readonly lines: readonly string[] }
  | { readonly type: "listLoaded"; readonly list: CategoryList }
  | { readonly type: "qifSelected"; readonly index: number }
  | { readonly type: "excelSelected"; readonly index: number }
  | { readonly type: "pairSelected"; readonly pair: CategoryPairSelection }
  | {
      readonly type: "failed";
      readonly error: TaskError;
      readonly cancelling?: boolean;
    };

/** The state before the first run. */
export const initialCategoryMatchState: CategoryMatchState = {
  list: null,
  selectedQifIndex: null,
  selectedExcelIndex: null,
  selectedPair: null,
  running: false,
  statusLines: [],
  alert: null,
  fatal: false,
  needsRefresh: false,
};

/** Keep the selections that still qualify after a list refresh. */
function applyList(
  state: CategoryMatchState,
  list: CategoryList,
): CategoryMatchState {
  const pairedQif = new Set(list.pairs.map((pair) => pair.qif_index));
  const pairedExcel = new Set(list.pairs.map((pair) => pair.excel_index));
  const pairKeys = new Set(
    list.pairs.map(
      (pair) => `${String(pair.excel_index)}:${String(pair.qif_index)}`,
    ),
  );
  const unmatchedQif = new Set(
    list.qif.map((row) => row.index).filter((index) => !pairedQif.has(index)),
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
    selectedQifIndex: keepIndex(state.selectedQifIndex, unmatchedQif),
    selectedExcelIndex: keepIndex(state.selectedExcelIndex, unmatchedExcel),
    selectedPair:
      pair !== null &&
      pairKeys.has(`${String(pair.excelIndex)}:${String(pair.qifIndex)}`)
        ? pair
        : null,
  };
}

/** Apply a D4 error: show it and apply its state effect. */
function applyError(
  state: CategoryMatchState,
  error: TaskError,
  cancelling: boolean,
): CategoryMatchState {
  const described = describeTaskError(error, {
    scope: "categories",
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
      return {
        ...next,
        selectedQifIndex: null,
        selectedExcelIndex: null,
        selectedPair: null,
        needsRefresh: true,
      };
    case ErrorCode.protocolVersionMismatch:
      return { ...next, fatal: true };
    default:
      return next;
  }
}

/**
 * The category view reducer.
 *
 * @param state The current state.
 * @param action The action.
 * @returns The next state.
 */
export function categoryMatchReducer(
  state: CategoryMatchState,
  action: CategoryMatchAction,
): CategoryMatchState {
  switch (action.type) {
    case "taskStarted":
      return { ...state, running: true, alert: null };
    case "taskEnded":
      return { ...state, running: false };
    case "ran":
      return {
        ...state,
        statusLines: [categorySummaryLine(action.result)],
        alert: null,
      };
    case "status":
      return { ...state, statusLines: action.lines, alert: null };
    case "listLoaded":
      return applyList(state, action.list);
    case "qifSelected":
      return { ...state, selectedQifIndex: action.index };
    case "excelSelected":
      return { ...state, selectedExcelIndex: action.index };
    case "pairSelected":
      return { ...state, selectedPair: action.pair };
    case "failed":
      return applyError(state, action.error, action.cancelling === true);
  }
}

/** Which controls of the category view are enabled. */
export interface CategoryEnablement {
  readonly run: boolean;
  readonly pair: boolean;
  readonly unpair: boolean;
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
export function categoryEnablement(
  state: CategoryMatchState,
  sidecar: MergeSidecarState,
): CategoryEnablement {
  const idle = !state.running && !state.fatal && sidecar === "ready";
  return {
    run: idle,
    pair:
      idle &&
      state.selectedQifIndex !== null &&
      state.selectedExcelIndex !== null,
    unpair: idle && state.selectedPair !== null,
    save: idle && state.list !== null,
  };
}
