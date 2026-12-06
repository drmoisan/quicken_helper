import type {
  OrdersMatchListResult,
  OrdersOrderDetail,
  OrdersOrderSummary,
} from "../../shared/protocol/v1-methods";
import { describeTaskError, type DescribedError } from "../merge/errorMessages";
import type { RunnerAction } from "../merge/useSidecarTask";

/** State of the Orders view. */
export interface OrdersState {
  /** The orders of the last `orders.list` call, in repository order. */
  readonly orders: readonly OrdersOrderSummary[];
  /** The position of the selected order row, or null. */
  readonly selectedPosition: number | null;
  /** The detail of the selected order, or null until `orders.get` answers. */
  readonly detail: OrdersOrderDetail | null;
  /** The matches, reviews, and candidates of the last `orders.match.list` call. */
  readonly matchList: OrdersMatchListResult | null;
  /** Whether a user action is in progress; every action is disabled meanwhile. */
  readonly running: boolean;
  /** The status lines of the Orders status region. */
  readonly statusLines: readonly string[];
  /** The current alert, or null. */
  readonly alert: DescribedError | null;
}

/** Actions of the Orders view: the shared runner actions and the view's own actions. */
export type OrdersAction =
  | RunnerAction
  | {
      readonly type: "listLoaded";
      readonly orders: readonly OrdersOrderSummary[];
    }
  | { readonly type: "rowSelected"; readonly position: number }
  | { readonly type: "detailLoaded"; readonly detail: OrdersOrderDetail }
  | { readonly type: "matchListLoaded"; readonly list: OrdersMatchListResult };

/** The state before the first list call. */
export const initialOrdersState: OrdersState = {
  orders: [],
  selectedPosition: null,
  detail: null,
  matchList: null,
  running: false,
  statusLines: [],
  alert: null,
};

/**
 * Apply a failed action: a -32006 cancellation replaces the status lines without an
 * alert, -32005 while cancelling changes nothing, and every other error sets the alert.
 *
 * @param state The current state.
 * @param action The failed action.
 * @returns The next state.
 */
function applyFailure(
  state: OrdersState,
  action: Extract<OrdersAction, { readonly type: "failed" }>,
): OrdersState {
  const described = describeTaskError(action.error, {
    cancelling: action.cancelling === true,
  });
  if (described === null) {
    return state;
  }
  if (described.severity === "info") {
    return { ...state, statusLines: [described.text], alert: null };
  }
  return { ...state, alert: described };
}

/**
 * The Orders view reducer.
 *
 * @param state The current state.
 * @param action The action.
 * @returns The next state.
 */
export function ordersReducer(
  state: OrdersState,
  action: OrdersAction,
): OrdersState {
  switch (action.type) {
    case "taskStarted":
      return { ...state, running: true, alert: null };
    case "taskEnded":
      return { ...state, running: false };
    case "failed":
      return applyFailure(state, action);
    case "listLoaded":
      return { ...state, orders: action.orders };
    case "rowSelected":
      return { ...state, selectedPosition: action.position, detail: null };
    case "detailLoaded":
      return { ...state, detail: action.detail };
    case "matchListLoaded":
      return { ...state, matchList: action.list };
  }
}
