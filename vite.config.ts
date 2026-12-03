import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The renderer entry lives in desktop/renderer; the build writes to dist/renderer at the repository root.
export default defineConfig({
  root: "desktop/renderer",
  plugins: [react()],
  build: {
    outDir: "../../dist/renderer",
    emptyOutDir: true,
  },
});
