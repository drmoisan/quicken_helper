"use strict";

const { builtinModules } = require("node:module");

// Layer folders of epic decision D6. The "(^|/)" prefix lets a rule match the same layer
// inside the committed boundary-violation fixture under tests/desktop/architecture/.
const layer = (name) => `(^|/)desktop/${name}/`;

// Electron, as resolved from node_modules or as an unresolved bare specifier.
const electronPaths = ["(^|/)node_modules/electron/", "^electron$"];

// Every Node built-in module name, with or without the "node:" scheme.
const nodeBuiltinPath = `^(node:)?(${builtinModules
  .map((name) => name.replace(/[/]/g, "\\/"))
  .join("|")})$`;

/** @type {import("dependency-cruiser").IConfiguration} */
module.exports = {
  forbidden: [
    {
      name: "renderer-only-renderer-and-shared",
      comment:
        "The renderer imports only renderer and shared modules, and never Electron.",
      severity: "error",
      from: { path: layer("renderer") },
      to: {
        path: ["(^|/)desktop/", ...electronPaths],
        pathNot: [layer("renderer"), layer("shared")],
      },
    },
    {
      name: "renderer-no-node-builtins",
      comment:
        "The renderer runs without Node integration and imports no Node module.",
      severity: "error",
      from: { path: layer("renderer") },
      to: { dependencyTypes: ["core"] },
    },
    {
      name: "preload-allowed-imports",
      comment:
        "The preload bridge imports only preload, shared, and Electron modules.",
      severity: "error",
      from: { path: layer("preload") },
      to: { pathNot: [layer("preload"), layer("shared"), ...electronPaths] },
    },
    {
      name: "main-not-renderer",
      comment: "The Electron main process never imports renderer modules.",
      severity: "error",
      from: { path: layer("main") },
      to: { path: layer("renderer") },
    },
    {
      name: "shared-no-other-layers",
      comment:
        "Shared modules import nothing from the main, preload, or renderer layers.",
      severity: "error",
      from: { path: layer("shared") },
      to: { path: [layer("main"), layer("preload"), layer("renderer")] },
    },
    {
      name: "shared-no-node-or-electron",
      comment: "Shared modules import no Node built-in and no Electron module.",
      severity: "error",
      from: { path: layer("shared") },
      to: { path: [nodeBuiltinPath, ...electronPaths] },
    },
    {
      name: "electron-value-import-outside-entry",
      comment:
        "Only the main and preload entry points import Electron values; other modules use type-only imports or ports.",
      severity: "error",
      from: {
        path: "(^|/)desktop/",
        pathNot: [
          "(^|/)desktop/main/index\\.ts$",
          "(^|/)desktop/preload/index\\.ts$",
        ],
      },
      to: { path: electronPaths, dependencyTypesNot: ["type-only"] },
    },
    {
      name: "no-circular",
      comment: "Modules do not depend on each other in a cycle.",
      severity: "error",
      from: {},
      to: { circular: true },
    },
    {
      name: "not-to-unresolvable",
      comment: "Every import resolves to a file or an installed package.",
      severity: "error",
      from: {},
      to: { couldNotResolve: true },
    },
  ],
  options: {
    doNotFollow: { path: "node_modules" },
    tsPreCompilationDeps: true,
    tsConfig: { fileName: "tsconfig.json" },
    enhancedResolveOptions: {
      exportsFields: ["exports"],
      conditionNames: ["import", "require", "node", "default", "types"],
      mainFields: ["module", "main", "types", "typings"],
      extensions: [".ts", ".tsx", ".js", ".cjs", ".mjs", ".json"],
    },
  },
};
