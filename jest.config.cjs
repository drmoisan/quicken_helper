"use strict";

const fs = require("node:fs");
const path = require("node:path");

/**
 * Read one coverage threshold from the text of CLAUDE.md.
 *
 * It accepts the same lines as the pattern ^- {metric} coverage >= (\d+(?:\.\d+)?)% of the
 * CI step "Enforce Python coverage thresholds", so both gates read the same lines of
 * "## Coverage Thresholds". The figure is captured as digits and dots and then validated,
 * which keeps every regular expression free of nested quantifiers.
 *
 * @param {string} text The full text of CLAUDE.md.
 * @param {string} metric The metric name as written in CLAUDE.md ("Line" or "Branch").
 * @param {RegExp} pattern The multiline pattern of the metric's line.
 * @returns {number} The threshold percentage.
 * @throws {Error} When CLAUDE.md has no valid threshold line for the metric.
 */
function readThreshold(text, metric, pattern) {
  const match = pattern.exec(text);
  const figure = match === null ? "" : (match[1] ?? "");
  const value = Number(figure);
  // A valid figure is digits with at most one inner dot: Number rejects a second dot,
  // and the start and end checks reject a leading or trailing dot.
  const valid =
    figure !== "" &&
    Number.isFinite(value) &&
    !figure.startsWith(".") &&
    !figure.endsWith(".");
  if (!valid) {
    throw new Error(
      `CLAUDE.md "## Coverage Thresholds" has no "- ${metric} coverage >= NN%" line.`,
    );
  }
  return value;
}

// The thresholds live only in CLAUDE.md beside this file; no figure is repeated here.
const claudeText = fs.readFileSync(path.join(__dirname, "CLAUDE.md"), "utf8");
const lineThreshold = readThreshold(
  claudeText,
  "Line",
  /^- Line coverage >= ([\d.]+)%/m,
);
const branchThreshold = readThreshold(
  claudeText,
  "Branch",
  /^- Branch coverage >= ([\d.]+)%/m,
);

// Production files of the Electron shell (issue 46; sidecar-command.ts from issue 50), each held to both thresholds by an
// explicit entry. The type-only modules desktop/main/ports.ts and
// desktop/shared/ipc/bridge-api.ts have no executable code and no coverage entry.
const shellProductionFiles = [
  "desktop/main/console-logger.ts",
  "desktop/main/dialog-adapter.ts",
  "desktop/main/index.ts",
  "desktop/main/ipc-handlers.ts",
  "desktop/main/json-rpc-client.ts",
  "desktop/main/lifecycle-status.ts",
  "desktop/main/ndjson-framer.ts",
  "desktop/main/notification-forwarder.ts",
  "desktop/main/python-command.ts",
  "desktop/main/sidecar-command.ts",
  "desktop/main/sidecar-lifecycle.ts",
  "desktop/main/system-clock.ts",
  "desktop/main/system-timers.ts",
  "desktop/main/window-options.ts",
  "desktop/preload/create-bridge.ts",
  "desktop/preload/index.ts",
  "desktop/renderer/app.tsx",
  "desktop/renderer/api/quicken-helper-client.ts",
  "desktop/renderer/api/sidecar-status-store.ts",
  "desktop/renderer/components/sidecar-status-banner.tsx",
  "desktop/shared/ipc/channels.ts",
  "desktop/shared/protocol/json-rpc.ts",
  "desktop/shared/protocol/v1-methods.ts",
];

// Production files of the Convert view (issue 48), each held to both thresholds by an
// explicit entry. The type-only module desktop/renderer/convert/convertApi.ts has no
// executable code and no coverage entry.
const convertViewProductionFiles = [
  "desktop/renderer/convert/ConvertForm.tsx",
  "desktop/renderer/convert/ConvertView.tsx",
  "desktop/renderer/convert/ConvertViewHost.tsx",
  "desktop/renderer/convert/LogPane.tsx",
  "desktop/renderer/convert/ProgressPanel.tsx",
  "desktop/renderer/convert/convertApiAdapter.ts",
  "desktop/renderer/convert/convertErrors.ts",
  "desktop/renderer/convert/convertParams.ts",
  "desktop/renderer/convert/convertState.ts",
  "desktop/renderer/convert/convertTypes.ts",
];

// Production files of the Merge views (issue 49), each held to both thresholds by an
// explicit entry.
const mergeProductionFiles = [
  "desktop/renderer/merge/categoryMatchReducer.ts",
  "desktop/renderer/merge/CategoryMatchView.tsx",
  "desktop/renderer/merge/errorMessages.ts",
  "desktop/renderer/merge/IndexedRowTable.tsx",
  "desktop/renderer/merge/mergeApi.ts",
  "desktop/renderer/merge/MergeView.tsx",
  "desktop/renderer/merge/rowFormat.ts",
  "desktop/renderer/merge/TaskStatusBar.tsx",
  "desktop/renderer/merge/transactionMatchReducer.ts",
  "desktop/renderer/merge/TransactionMatchView.tsx",
  "desktop/renderer/merge/useSidecarTask.ts",
];

// Production files of the Orders view (issue 64), each held to both thresholds by an
// explicit entry.
const ordersProductionFiles = [
  "desktop/renderer/orders/OrdersView.tsx",
  "desktop/renderer/orders/ordersFormat.ts",
  "desktop/renderer/orders/ordersReducer.ts",
  "desktop/renderer/orders/sources.ts",
];

// Executable production files of the settings view (issue 67), each held to both
// thresholds by an explicit entry. The type-only module
// desktop/renderer/settings/settingsApi.ts has no executable code and no coverage entry.
const settingsProductionFiles = [
  "desktop/renderer/settings/DefinitionStatusPanel.tsx",
  "desktop/renderer/settings/FamilyProfileEditor.tsx",
  "desktop/renderer/settings/SettingsView.tsx",
  "desktop/renderer/settings/SettingsViewHost.tsx",
  "desktop/renderer/settings/familyProfileForm.ts",
  "desktop/renderer/settings/settingsApiAdapter.ts",
  "desktop/renderer/settings/settingsState.ts",
];

// Executable production files of the retailer sync and receipt import (issue 69), each
// held to both thresholds by an explicit entry.
const retailerSyncProductionFiles = [
  "desktop/main/retailers/capture-filter.ts",
  "desktop/main/retailers/debugger-capture.ts",
  "desktop/main/retailers/login-fill.ts",
  "desktop/main/retailers/page-classifier.ts",
  "desktop/main/retailers/retailer-profile.ts",
  "desktop/main/retailers/retailer-window-options.ts",
  "desktop/main/retailers/startup-sync.ts",
  "desktop/main/retailers/submit-queue.ts",
  "desktop/main/retailers/sync-controller.ts",
  "desktop/main/retailers/target-profile.ts",
  "desktop/main/retailers/walmart-profile.ts",
  "desktop/renderer/orders/receipts/ReceiptImportPanel.tsx",
  "desktop/renderer/orders/receipts/receiptImportParams.ts",
  "desktop/renderer/orders/receipts/receiptImportState.ts",
  "desktop/renderer/orders/retailer-sync/RetailerSyncPanel.tsx",
  "desktop/renderer/orders/retailer-sync/StoredLoginForm.tsx",
  "desktop/renderer/orders/retailer-sync/retailerSyncView.ts",
  "desktop/renderer/orders/retailer-sync/useRetailerSync.ts",
  "desktop/renderer/orders/target/TargetSyncPanel.tsx",
  "desktop/renderer/orders/walmart/WalmartSyncPanel.tsx",
  "desktop/shared/retailer-sync/sync-command.ts",
  "desktop/shared/retailer-sync/sync-state.ts",
];

// Production files of the Categorize view (issue 66), each held to both thresholds by an
// explicit entry.
const categorizeProductionFiles = [
  "desktop/renderer/categorize/CategorizeView.tsx",
  "desktop/renderer/categorize/CostSummary.tsx",
  "desktop/renderer/categorize/LearnedRulesList.tsx",
  "desktop/renderer/categorize/categorizeApi.ts",
];

// Production files of the split review (issue 68), each held to both thresholds by an
// explicit entry.
const reviewProductionFiles = [
  "desktop/shared/protocol/v1-review.ts",
  "desktop/renderer/review/reviewReducer.ts",
  "desktop/renderer/review/reviewFormat.ts",
  "desktop/renderer/review/ReviewView.tsx",
  "desktop/renderer/review/ReviewRow.tsx",
  "desktop/renderer/review/CategoryEditor.tsx",
  "desktop/renderer/review/TagEditor.tsx",
];

// Executable production files of the QDX Probe view (issue 70), each held to both
// thresholds by an explicit entry. The type-only module
// desktop/renderer/probe/probeApi.ts has no executable code and no coverage entry.
const probeViewProductionFiles = [
  "desktop/renderer/probe/ProbeView.tsx",
  "desktop/renderer/probe/ProbeViewHost.tsx",
  "desktop/renderer/probe/probeApiAdapter.ts",
  "desktop/renderer/probe/probeParams.ts",
  "desktop/renderer/probe/probeState.ts",
];

// Executable production files of the grocery report view (issue 70), each held to both
// thresholds by an explicit entry. The type-only module
// desktop/renderer/grocery/groceryApi.ts has no executable code and no coverage entry.
const groceryViewProductionFiles = [
  "desktop/renderer/grocery/GroceryReportHost.tsx",
  "desktop/renderer/grocery/GroceryReportView.tsx",
  "desktop/renderer/grocery/GroceryTransactionRows.tsx",
  "desktop/renderer/grocery/OverrideStatusPanel.tsx",
  "desktop/renderer/grocery/groceryApiAdapter.ts",
  "desktop/renderer/grocery/groceryResults.ts",
  "desktop/renderer/grocery/groceryState.ts",
];

const perFileThresholds = Object.fromEntries(
  [
    ...categorizeProductionFiles,
    ...reviewProductionFiles,
    ...probeViewProductionFiles,
    ...groceryViewProductionFiles,
    ...shellProductionFiles,
    ...convertViewProductionFiles,
    ...mergeProductionFiles,
    ...ordersProductionFiles,
    ...settingsProductionFiles,
    ...retailerSyncProductionFiles,
  ].map((file) => [
    `./${file}`,
    { lines: lineThreshold, branches: branchThreshold },
  ]),
);

/** @type {import("jest").Config} */
module.exports = {
  // desktop is a root so that coverage also reports production files no test imports;
  // testMatch still selects test files only.
  roots: ["<rootDir>/desktop", "<rootDir>/tests/desktop"],
  testMatch: ["**/*.test.ts", "**/*.test.tsx"],
  // Renderer tests opt into jsdom with a "@jest-environment jsdom" docblock.
  testEnvironment: "node",
  transform: {
    // tsconfig.json uses Bundler resolution for Vite; Jest needs CommonJS output.
    "^.+\\.tsx?$": [
      "ts-jest",
      {
        tsconfig: {
          module: "CommonJS",
          moduleResolution: "Node10",
          isolatedModules: true,
          jsx: "react-jsx",
          esModuleInterop: true,
          strict: true,
          target: "ES2022",
        },
      },
    ],
  },
  collectCoverageFrom: ["desktop/**/*.{ts,tsx}", "!desktop/**/*.d.ts"],
  coverageDirectory: "artifacts/typescript/coverage",
  coverageReporters: ["text", "json-summary", "lcov"],
  // A glob key applies to each matched file, so every production file is held to both
  // thresholds; the explicit per-file entries name each file of the Electron shell.
  coverageThreshold: {
    "./desktop/**/*.{ts,tsx}": {
      lines: lineThreshold,
      branches: branchThreshold,
    },
    ...perFileThresholds,
  },
};
