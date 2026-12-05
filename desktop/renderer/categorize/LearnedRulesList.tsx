import { useCallback, useEffect, useState, type JSX } from "react";

import type { CategorizeRule } from "../../shared/protocol/v1-methods";
import type { CategorizeApi } from "./categorizeApi";

/** Properties of the learned rules list. */
export interface LearnedRulesListProps {
  /** The Categorize port. */
  readonly api: CategorizeApi;
}

/**
 * Load the learned rules and report them, or an error message, to the component.
 *
 * @param api The Categorize port.
 * @param onRules Receives the rules of a successful call.
 * @param onError Receives the error message of a failed call, or null after a success.
 */
async function loadRules(
  api: CategorizeApi,
  onRules: (rules: readonly CategorizeRule[]) => void,
  onError: (message: string | null) => void,
): Promise<void> {
  const outcome = await api.listRules();
  if (outcome.ok) {
    onRules(outcome.result);
    onError(null);
  } else {
    onError(`The learned rules could not be loaded: ${outcome.error.message}`);
  }
}

/**
 * List the learned rules with a Delete action per rule and a Refresh action. The list is
 * loaded on mount and again after each delete. A failed call shows an error message and
 * keeps the rules already shown.
 *
 * @param props The component properties.
 * @returns The list section.
 */
export function LearnedRulesList({ api }: LearnedRulesListProps): JSX.Element {
  const [rules, setRules] = useState<readonly CategorizeRule[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => loadRules(api, setRules, setError), [api]);

  const remove = useCallback(
    async (ruleId: string): Promise<void> => {
      const outcome = await api.deleteRule(ruleId);
      if (outcome.ok) {
        await load();
      } else {
        setError(`The rule could not be deleted: ${outcome.error.message}`);
      }
    },
    [api, load],
  );

  useEffect(() => {
    void loadRules(api, setRules, setError);
  }, [api]);

  return (
    <section aria-labelledby="categorize-rules-heading">
      <h3 id="categorize-rules-heading">Learned rules</h3>
      <button
        type="button"
        onClick={() => {
          void load();
        }}
      >
        Refresh rules
      </button>
      {error === null ? null : <p role="alert">{error}</p>}
      {rules.length === 0 ? (
        <p>No learned rules.</p>
      ) : (
        <table aria-label="Learned rules">
          <thead>
            <tr>
              <th scope="col">Description</th>
              <th scope="col">Merchant</th>
              <th scope="col">Category</th>
              <th scope="col">Created</th>
              <th scope="col">Action</th>
            </tr>
          </thead>
          <tbody>
            {rules.map((rule) => (
              <tr key={rule.rule_id}>
                <td>{rule.description_key}</td>
                <td>{rule.merchant_key}</td>
                <td>{rule.category}</td>
                <td>{rule.created_at}</td>
                <td>
                  <button
                    type="button"
                    aria-label={`Delete rule ${rule.description_key}`}
                    onClick={() => {
                      void remove(rule.rule_id);
                    }}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
