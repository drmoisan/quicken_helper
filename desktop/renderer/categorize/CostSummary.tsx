import { useCallback, useEffect, useState, type JSX } from "react";

import type { CategorizeCostSummaryResult } from "../../shared/protocol/v1-methods";
import type { CategorizeApi } from "./categorizeApi";

/** Properties of the cost summary. */
export interface CostSummaryProps {
  /** The Categorize port. */
  readonly api: CategorizeApi;
}

/**
 * Return the text of a cost: the decimal string as received, or `Unpriced` for null. The
 * string is never converted to a number, so no digit is lost.
 *
 * @param cost The decimal string of the sidecar, or null.
 * @returns The text to render.
 */
function costText(cost: string | null): string {
  return cost ?? "Unpriced";
}

/**
 * Load the cost summary and report it, or an error message, to the component.
 *
 * @param api The Categorize port.
 * @param onSummary Receives the summary of a successful call.
 * @param onError Receives the error message of a failed call, or null after a success.
 */
async function loadSummary(
  api: CategorizeApi,
  onSummary: (summary: CategorizeCostSummaryResult) => void,
  onError: (message: string | null) => void,
): Promise<void> {
  const outcome = await api.costSummary();
  if (outcome.ok) {
    onSummary(outcome.result);
    onError(null);
  } else {
    onError(`The cost summary could not be loaded: ${outcome.error.message}`);
  }
}

/**
 * Show the cost of the newest categorization runs and the total of every run. The
 * summary is loaded on mount and on Refresh. A failed call shows an error message.
 *
 * @param props The component properties.
 * @returns The summary section.
 */
export function CostSummary({ api }: CostSummaryProps): JSX.Element {
  const [summary, setSummary] = useState<CategorizeCostSummaryResult | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => loadSummary(api, setSummary, setError), [api]);

  useEffect(() => {
    void loadSummary(api, setSummary, setError);
  }, [api]);

  return (
    <section aria-labelledby="categorize-cost-heading">
      <h3 id="categorize-cost-heading">Categorization cost</h3>
      <button
        type="button"
        onClick={() => {
          void load();
        }}
      >
        Refresh cost
      </button>
      {error === null ? null : <p role="alert">{error}</p>}
      {summary === null ? null : (
        <>
          <dl>
            <dt>Total cost</dt>
            <dd>{costText(summary.total.cost)}</dd>
            <dt>Unpriced runs</dt>
            <dd>{summary.total.unpriced_run_count}</dd>
            <dt>Input tokens</dt>
            <dd>{summary.total.input_tokens}</dd>
            <dt>Output tokens</dt>
            <dd>{summary.total.output_tokens}</dd>
          </dl>
          <table aria-label="Categorization runs">
            <thead>
              <tr>
                <th scope="col">Started</th>
                <th scope="col">Status</th>
                <th scope="col">Model</th>
                <th scope="col">Input tokens</th>
                <th scope="col">Output tokens</th>
                <th scope="col">Cost</th>
              </tr>
            </thead>
            <tbody>
              {summary.runs.map((run) => (
                <tr key={run.run_id}>
                  <td>{run.started_at}</td>
                  <td>{run.status}</td>
                  <td>{run.model_id}</td>
                  <td>{run.usage.input_tokens}</td>
                  <td>{run.usage.output_tokens}</td>
                  <td>{costText(run.cost)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  );
}
