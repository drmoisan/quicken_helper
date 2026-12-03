import { builtinModules } from "node:module";

import { defineConfig } from "vite";

// The Electron main and preload bundles (spec decision 4). Each is a separate CommonJS
// library build, selected by --mode, so that the sandboxed preload is one file with no
// shared chunk. Electron and the Node built-ins stay external require calls.
const external = [
  "electron",
  /^node:/,
  ...builtinModules,
  ...builtinModules.map((name) => `node:${name}`),
];

export default defineConfig(({ mode }) => {
  const name = mode === "preload" ? "preload" : "main";
  const entry =
    name === "preload" ? "desktop/preload/index.ts" : "desktop/main/index.ts";
  return {
    build: {
      outDir: "dist/desktop",
      // The main build runs first and clears the folder; the preload build keeps it.
      emptyOutDir: name === "main",
      target: "node22",
      minify: false,
      sourcemap: false,
      lib: {
        entry,
        formats: ["cjs"],
        fileName: () => `${name}.cjs`,
      },
      rolldownOptions: {
        external,
      },
    },
  };
});
