// Deliberate architecture-boundary violation: a renderer module importing a Node built-in.
// `npm run arch:violation-fixture` cruises this folder and must report renderer-no-node-builtins.
// The folder is excluded from tsconfig.json, ESLint, Prettier, and Jest.
import { existsSync } from "node:fs";

export const fileCheck = existsSync;
