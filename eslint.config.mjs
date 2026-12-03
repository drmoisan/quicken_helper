import { defineConfig } from "eslint/config";
import importPlugin from "eslint-plugin-import";
import officeAddins from "eslint-plugin-office-addins";
import promisePlugin from "eslint-plugin-promise";
import reactPlugin from "eslint-plugin-react";
import reactHooks from "eslint-plugin-react-hooks";
import security from "eslint-plugin-security";
import tseslint from "typescript-eslint";

// Files that may call the banned time and randomness APIs directly: the two one-line
// adapters behind the injected Timers and Clock ports. No other file is exempt.
const determinismInfrastructureAllowlist = [
  "desktop/main/system-timers.ts",
  "desktop/main/system-clock.ts",
];

// Each selector reports one banned API: Date.now, Math.random, and bare or member calls of
// setTimeout and setInterval. Time and randomness flow through injected interfaces instead.
const determinismSelectors = [
  {
    selector: "MemberExpression[object.name='Date'][property.name='now']",
    message: "Use the injected Clock instead of Date.now.",
  },
  {
    selector: "MemberExpression[object.name='Math'][property.name='random']",
    message: "Use an injected Random source instead of Math.random.",
  },
  {
    selector: "CallExpression[callee.name=/^(setTimeout|setInterval)$/]",
    message: "Use an injected scheduler instead of setTimeout or setInterval.",
  },
  {
    selector: "MemberExpression[property.name=/^(setTimeout|setInterval)$/]",
    message: "Use an injected scheduler instead of setTimeout or setInterval.",
  },
];

// Node globals for the CommonJS configuration files at the repository root.
const commonJsGlobals = {
  __dirname: "readonly",
  console: "readonly",
  module: "writable",
  process: "readonly",
  require: "readonly",
};

export default defineConfig(
  {
    ignores: [
      "node_modules/",
      "dist/",
      "artifacts/",
      "tests/desktop/architecture/fixtures/",
    ],
  },
  tseslint.configs.strictTypeChecked,
  tseslint.configs.stylisticTypeChecked,
  {
    languageOptions: {
      parserOptions: {
        project: true,
        tsconfigRootDir: import.meta.dirname,
      },
    },
  },
  importPlugin.flatConfigs.recommended,
  importPlugin.flatConfigs.typescript,
  promisePlugin.configs["flat/recommended"],
  security.configs.recommended,
  reactPlugin.configs.flat.recommended,
  reactPlugin.configs.flat["jsx-runtime"],
  reactHooks.configs.flat.recommended,
  {
    // Registered as typescript.md requires; its rule sets target Office.js add-in hosts,
    // which this desktop application does not use, so none is enabled.
    plugins: { "office-addins": officeAddins },
  },
  {
    settings: { react: { version: "detect" } },
    rules: {
      // The import plugin's Node resolver does not read package "exports" maps. Module
      // resolution is checked by tsc and by the dependency-cruiser not-to-unresolvable rule.
      "import/no-unresolved": "off",
      "@typescript-eslint/no-floating-promises": "error",
      "@typescript-eslint/no-misused-promises": "error",
      "@typescript-eslint/no-unsafe-argument": "error",
      "@typescript-eslint/no-unsafe-assignment": "error",
      "@typescript-eslint/no-unsafe-call": "error",
      "@typescript-eslint/no-unsafe-class-instance-assignment": "error",
      "@typescript-eslint/no-unsafe-declaration-merging": "error",
      "@typescript-eslint/no-unsafe-enum-assignment": "error",
      "@typescript-eslint/no-unsafe-enum-comparison": "error",
      "@typescript-eslint/no-unsafe-function-type": "error",
      "@typescript-eslint/no-unsafe-member-access": "error",
      "@typescript-eslint/no-unsafe-return": "error",
      "@typescript-eslint/no-unsafe-type-assertion": "error",
      "@typescript-eslint/no-unsafe-unary-minus": "error",
    },
  },
  {
    files: ["desktop/**", "tests/desktop/**"],
    ignores: determinismInfrastructureAllowlist,
    rules: {
      "no-restricted-syntax": ["error", ...determinismSelectors],
    },
  },
  {
    files: ["**/*.{cjs,mjs}"],
    extends: [tseslint.configs.disableTypeChecked],
  },
  {
    files: ["**/*.cjs"],
    languageOptions: {
      sourceType: "commonjs",
      globals: commonJsGlobals,
    },
    rules: {
      "@typescript-eslint/no-require-imports": "off",
    },
  },
);
