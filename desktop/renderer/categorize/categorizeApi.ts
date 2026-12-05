import type {
  InvokeOutcome,
  QuickenHelperApi,
} from "../../shared/ipc/bridge-api";
import {
  ErrorCode,
  type CategorizeCostSummaryResult,
  type CategorizeRule,
} from "../../shared/protocol/v1-methods";
import { QuickenHelperClient } from "../api/quicken-helper-client";

/**
 * The port the Categorize view consumes: the learned rules and the cost summary. Cost
 * values stay decimal strings (or null for an unpriced run) from the sidecar to the view.
 */
export interface CategorizeApi {
  /** Return every learned rule in creation order. */
  readonly listRules: () => Promise<InvokeOutcome<readonly CategorizeRule[]>>;
  /** Delete one learned rule; the correction that created it is kept. */
  readonly deleteRule: (ruleId: string) => Promise<InvokeOutcome<true>>;
  /** Return the newest runs with their cost and the totals of every run. */
  readonly costSummary: () => Promise<
    InvokeOutcome<CategorizeCostSummaryResult>
  >;
}

/**
 * Return the outcome of `request`, with a rejected invocation mapped to internal error
 * -32603 so that a view never handles a rejected promise.
 *
 * @param request Starts the call.
 * @returns The outcome of the call.
 */
async function settle<T>(
  request: () => Promise<InvokeOutcome<T>>,
): Promise<InvokeOutcome<T>> {
  try {
    return await request();
  } catch {
    return {
      ok: false,
      error: {
        code: ErrorCode.internalError,
        message: "The categorization request could not be sent.",
      },
    };
  }
}

/**
 * Build the Categorize port over the preload bridge. The port calls `invoke` only: it
 * registers no status listener and no notification listener.
 *
 * @param bridge The bridge object the shell exposes to the renderer.
 * @returns The port.
 */
export function createCategorizeApi(bridge: QuickenHelperApi): CategorizeApi {
  const client = new QuickenHelperClient(bridge);
  return {
    listRules: async () => {
      const outcome = await settle(() =>
        client.call("categorize.rules.list", {}),
      );
      return outcome.ok ? { ok: true, result: outcome.result.rules } : outcome;
    },
    deleteRule: async (ruleId) => {
      const outcome = await settle(() =>
        client.call("categorize.rules.delete", { rule_id: ruleId }),
      );
      return outcome.ok ? { ok: true, result: true } : outcome;
    },
    costSummary: () => settle(() => client.call("categorize.cost.summary", {})),
  };
}
