import { useCallback, useEffect, useReducer, type JSX } from "react";

import type { RendererMethod } from "../../shared/ipc/channels";
import type {
  MethodMap,
  OrdersCandidateTransaction,
  OrdersMatchRow,
  OrdersOrderDetail,
  OrdersOrderSummary,
  OrdersReviewRow,
  OrdersTarget,
} from "../../shared/protocol/v1-methods";
import { callMethod, useMergeApi, useMergeStatus } from "../merge/mergeApi";
import { TaskStatusBar } from "../merge/TaskStatusBar";
import { createActionRunner, useSidecarTask } from "../merge/useSidecarTask";
import { amountText, dateText, orderRowCells } from "./ordersFormat";
import { initialOrdersState, ordersReducer } from "./ordersReducer";
import { ORDER_SOURCES, type OrderSourceEntry } from "./sources";

/** Properties of OrdersView. */
export interface OrdersViewProps {
  /** The order sources; tests inject entries, the application uses the default. */
  readonly sources?: readonly OrderSourceEntry[];
}

const orderColumns = [
  "Order date",
  "Retailer",
  "Order",
  "Total",
  "Match status",
] as const;

/**
 * Return the four target params of a match or review row.
 *
 * @param row The row.
 * @returns The target params.
 */
function targetOf(row: OrdersTarget): OrdersTarget {
  return {
    retailer: row.retailer,
    order_id: row.order_id,
    target_kind: row.target_kind,
    target_position: row.target_position,
  };
}

/**
 * Return the short text that names a target, for example "SYN-ORDER-0001 charge 0".
 *
 * @param row The row that carries the target.
 * @returns The target text.
 */
function targetText(row: OrdersTarget): string {
  return `${row.order_id} ${row.target_kind} ${String(row.target_position)}`;
}

/**
 * Return the candidates whose amount equals the signed amount the review expects: a
 * refund expects a credit (+amount), a charge or implied target a debit (-amount).
 *
 * @param review The review row.
 * @param candidates The candidate transactions.
 * @returns The candidates with an equal amount, in list order.
 */
export function candidatesFor(
  review: OrdersReviewRow,
  candidates: readonly OrdersCandidateTransaction[],
): readonly OrdersCandidateTransaction[] {
  const sign = review.target_kind === "refund" ? 1 : -1;
  const expected = sign * Number(review.expected_amount);
  return candidates.filter(
    (candidate) => Number(candidate.amount) === expected,
  );
}

/** Properties of OrderDetail. */
interface OrderDetailProps {
  readonly detail: OrdersOrderDetail;
}

/**
 * The detail pane of one order: items, charges, refunds, and pairs.
 *
 * @param props The order detail.
 * @returns The detail lists.
 */
function OrderDetail({ detail }: OrderDetailProps): JSX.Element {
  return (
    <div>
      <ul aria-label="Items">
        {detail.items.map((item) => (
          <li key={item.position}>
            {`${item.description}: ${item.quantity} for ${amountText(item.line_total)}`}
            <span>{` unit price ${amountText(item.unit_price)}, item tax ${amountText(item.item_tax)}`}</span>
          </li>
        ))}
      </ul>
      <ul aria-label="Charges">
        {detail.charges.map((charge) => (
          <li key={charge.position}>
            {`${charge.amount} on ${dateText(charge.charge_date)}`}
          </li>
        ))}
      </ul>
      <ul aria-label="Refunds">
        {detail.refunds.map((refund) => (
          <li key={refund.position}>
            {`${refund.amount} for item ${String(refund.item_position)} on ${dateText(refund.refund_date)}`}
          </li>
        ))}
      </ul>
      <ul aria-label="Pairs">
        {detail.matches.map((match) => (
          <li key={targetText(match)}>{matchText(match)}</li>
        ))}
      </ul>
    </div>
  );
}

/**
 * Return the text of one match: its target, amount, date, account, and status.
 *
 * @param match The match row.
 * @returns The match text.
 */
function matchText(match: OrdersMatchRow): string {
  return `${targetText(match)}: ${match.transaction_amount} on ${dateText(match.transaction_date)} (${match.account}, ${match.status})`;
}

/**
 * The Orders view: the order list with match status, the detail of the selected order,
 * Run matching with task progress and Cancel, review rows with Pair, matches with Unpair,
 * and one panel per registered order source (spec `### Orders view and source
 * registry`).
 *
 * @param props The view properties.
 * @returns The view.
 */
export function OrdersView({
  sources = ORDER_SOURCES,
}: OrdersViewProps): JSX.Element {
  const api = useMergeApi();
  const sidecar = useMergeStatus();
  const task = useSidecarTask();
  const [state, dispatch] = useReducer(ordersReducer, initialOrdersState);

  // Call one direct method; a result is handed to `loaded`, an error is shown.
  const load = useCallback(
    async <M extends RendererMethod>(
      method: M,
      params: MethodMap[M]["params"],
      loaded: (result: MethodMap[M]["result"]) => void,
    ): Promise<void> => {
      const outcome = await callMethod(api, method, params);
      if (outcome.ok) {
        loaded(outcome.result);
      } else {
        dispatch({ type: "failed", error: outcome.error });
      }
    },
    [api],
  );

  // Re-request the order list and the match list, in that order.
  const refreshLists = useCallback(async (): Promise<void> => {
    await load("orders.list", {}, (result) => {
      dispatch({ type: "listLoaded", orders: result.orders });
    });
    await load("orders.match.list", {}, (list) => {
      dispatch({ type: "matchListLoaded", list });
    });
  }, [load]);

  // Load both lists once the sidecar is ready (on mount when it already is).
  useEffect(() => {
    if (sidecar === "ready") {
      void refreshLists();
    }
  }, [sidecar, refreshLists]);

  const { runAction, callOrFail, runTask, cancel } = createActionRunner(
    api,
    task,
    dispatch,
    refreshLists,
  );

  const selectOrder = (order: OrdersOrderSummary, position: number): void => {
    dispatch({ type: "rowSelected", position });
    runAction(() =>
      load(
        "orders.get",
        { retailer: order.retailer, order_id: order.order_id },
        (result) => {
          dispatch({ type: "detailLoaded", detail: result.order });
        },
      ),
    );
  };

  // The lists are refreshed only after a succeeded run.
  const runMatching = (): void => {
    runAction(async () => {
      const result = await runTask("orders.match.run", {});
      if (result !== null) {
        await refreshLists();
      }
    });
  };

  const pair = (
    review: OrdersReviewRow,
    candidate: OrdersCandidateTransaction,
  ): void => {
    runAction(async () => {
      const result = await callOrFail("orders.match.pair", {
        ...targetOf(review),
        transaction_key: candidate.transaction_key,
      });
      if (result !== null) {
        await refreshLists();
      }
    });
  };

  const unpair = (match: OrdersMatchRow): void => {
    runAction(async () => {
      const result = await callOrFail("orders.match.unpair", targetOf(match));
      if (result !== null) {
        await refreshLists();
      }
    });
  };

  const idle = !state.running && sidecar === "ready";
  const reviews = state.matchList?.reviews ?? [];
  const matches = state.matchList?.matches ?? [];
  const candidates = state.matchList?.candidates ?? [];

  return (
    <section aria-label="Orders">
      <button type="button" disabled={!idle} onClick={runMatching}>
        Run matching
      </button>
      <table>
        <caption>Order list</caption>
        <thead>
          <tr>
            {orderColumns.map((column) => (
              <th key={column} scope="col">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {state.orders.map((order, position) => (
            <tr
              key={`${order.retailer}/${order.order_id}`}
              aria-selected={position === state.selectedPosition}
              onClick={() => {
                selectOrder(order, position);
              }}
            >
              {/* The cells follow orderColumns; the column position is a stable key. */}
              {orderRowCells(order).map((cell, column) => (
                <td key={column}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <section aria-label="Order detail">
        {state.detail === null ? (
          <p>Select an order to see its detail.</p>
        ) : (
          <OrderDetail detail={state.detail} />
        )}
      </section>
      <section aria-label="Review">
        {reviews.map((review) => (
          <div key={targetText(review)}>
            <p>{`${targetText(review)}: ${review.reason}, expected ${review.expected_amount}`}</p>
            {candidatesFor(review, candidates).map((candidate) => (
              <button
                key={candidate.transaction_key}
                type="button"
                disabled={!idle}
                onClick={() => {
                  pair(review, candidate);
                }}
              >
                {`Pair ${targetText(review)} with ${candidate.payee} ${candidate.amount} on ${dateText(candidate.date)}`}
              </button>
            ))}
          </div>
        ))}
      </section>
      <section aria-label="Matches">
        {matches.map((match) => (
          <div key={targetText(match)}>
            <p>{matchText(match)}</p>
            <button
              type="button"
              disabled={!idle}
              onClick={() => {
                unpair(match);
              }}
            >
              {`Unpair ${targetText(match)}`}
            </button>
          </div>
        ))}
      </section>
      <section aria-label="Sources">
        {sources.length === 0 ? (
          <p>No order sources are registered.</p>
        ) : (
          sources.map(({ id, Panel }) => (
            <Panel
              key={id}
              onImported={() => {
                void refreshLists();
              }}
            />
          ))
        )}
      </section>
      <TaskStatusBar
        label="Orders status"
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
