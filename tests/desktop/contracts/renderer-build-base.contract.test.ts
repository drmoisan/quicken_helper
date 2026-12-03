import { readFileSync } from "node:fs";
import path from "node:path";

/**
 * Read the root renderer Vite configuration as text.
 *
 * The test reads the text instead of importing the module, because the Jest
 * transform emits CommonJS and `vite` and `@vitejs/plugin-react` are ESM
 * packages that an import would load.
 */
function readRendererViteConfig(): string {
  const configPath = path.resolve(__dirname, "../../../vite.config.ts");
  // eslint-disable-next-line security/detect-non-literal-fs-filename -- the path is the committed root vite.config.ts resolved from this test file.
  return readFileSync(configPath, "utf8");
}

describe("renderer build base", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("renderer Vite configuration sets a relative base", () => {
    // Arrange
    const relativeBaseLine = /^\s*base: "\.\/",?$/m;

    // Act
    const configText = readRendererViteConfig();

    // Assert: loadFile serves index.html under file://, so asset URLs must be relative.
    expect(configText).toMatch(relativeBaseLine);
  });

  it("renderer Vite configuration writes to dist/renderer", () => {
    // Arrange
    const rendererOutDirLine = /^\s*outDir: "\.\.\/\.\.\/dist\/renderer",?$/m;

    // Act
    const configText = readRendererViteConfig();

    // Assert: desktop/main/index.ts builds indexPath from dist/renderer.
    expect(configText).toMatch(rendererOutDirLine);
  });
});
