---
name: ts-test-fs-reads-no-suppression
description: Jest tests reading repo sources trip security/detect-non-literal-fs-filename; plans often forbid any eslint-disable, so use literal repo-relative paths
metadata:
  type: project
---

In the desktop TypeScript tests, `readFileSync(path.join(...))` / `readdirSync(computed)` trips `security/detect-non-literal-fs-filename`. Plans for desktop features (issue #49) carry a scope-check clause "no suppression token appears", so the `// eslint-disable-next-line` precedent in `tests/desktop/contracts/*.contract.test.ts` cannot be copied.

**Why:** In issue #49 the suppression was caught only at the [P3-T4] scan, which forced a full final-QA restart.

**How to apply:** Read committed sources through string-literal paths relative to the repo root (Jest cwd), e.g. `readFileSync("desktop/renderer/merge/x.ts", "utf8")`, and guard completeness with a literal `readdirSync("desktop/renderer/merge")` equality assertion. Also note: `Element.textContent` is typed non-null in this repo's DOM lib, so `?? ""` fails `no-unnecessary-condition`. Run the self-review reusability check (duplicated helpers across sibling views) before final QA, not after. See [[jest-full-coverage-compare]].
