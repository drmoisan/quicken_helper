import { useId, useState, type JSX } from "react";

import { CategoryMatchView } from "./CategoryMatchView";
import { TransactionMatchView } from "./TransactionMatchView";

/** The two Merge tabs (MD11). */
type MergeTab = "transactions" | "categories";

/**
 * The Merge container: a two-tab control held in local state (MD11). The Categories tab
 * is enabled while the transaction view reports at least one pair (MD12). Both panels
 * stay mounted so each view keeps its state when the other tab is shown.
 *
 * @returns The Merge view.
 */
export function MergeView(): JSX.Element {
  const id = useId();
  const [tab, setTab] = useState<MergeTab>("transactions");
  const [pairCount, setPairCount] = useState(0);
  const [excelPath, setExcelPath] = useState("");
  const categoriesEnabled = pairCount >= 1;
  // A disabled Categories tab cannot stay shown, so the Transactions tab is shown instead.
  const shown: MergeTab = categoriesEnabled ? tab : "transactions";
  const tabId = (name: MergeTab): string => `${id}-tab-${name}`;
  const panelId = (name: MergeTab): string => `${id}-panel-${name}`;

  return (
    <section aria-label="Merge">
      <div role="tablist" aria-label="Merge views">
        <button
          type="button"
          role="tab"
          id={tabId("transactions")}
          aria-controls={panelId("transactions")}
          aria-selected={shown === "transactions"}
          onClick={() => {
            setTab("transactions");
          }}
        >
          Transactions
        </button>
        <button
          type="button"
          role="tab"
          id={tabId("categories")}
          aria-controls={panelId("categories")}
          aria-selected={shown === "categories"}
          disabled={!categoriesEnabled}
          onClick={() => {
            setTab("categories");
          }}
        >
          Categories
        </button>
      </div>
      <div
        role="tabpanel"
        id={panelId("transactions")}
        aria-labelledby={tabId("transactions")}
        hidden={shown !== "transactions"}
      >
        <TransactionMatchView
          onPairCountChange={setPairCount}
          onExcelPathChange={setExcelPath}
        />
      </div>
      <div
        role="tabpanel"
        id={panelId("categories")}
        aria-labelledby={tabId("categories")}
        hidden={shown !== "categories"}
      >
        <CategoryMatchView excelPath={excelPath} />
      </div>
    </section>
  );
}
