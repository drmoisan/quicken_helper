import type { JSX } from "react";

import type { CategorizeApi } from "./categorizeApi";
import { CostSummary } from "./CostSummary";
import { LearnedRulesList } from "./LearnedRulesList";

/** Properties of the Categorize view. */
export interface CategorizeViewProps {
  /** The Categorize port. */
  readonly api: CategorizeApi;
}

/**
 * The Categorize view: the learned rules and the categorization cost, both over the
 * same port. It registers no sidecar status listener.
 *
 * @param props The component properties.
 * @returns The view.
 */
export function CategorizeView({ api }: CategorizeViewProps): JSX.Element {
  return (
    <section aria-labelledby="categorize-heading">
      <h2 id="categorize-heading">Categorize</h2>
      <LearnedRulesList api={api} />
      <CostSummary api={api} />
    </section>
  );
}
