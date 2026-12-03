# Dependency Resolution

Timestamp: 2026-12-03T07-35
Command: npm install ; npm ls --depth=0 ; npm view @testing-library/jest-dom@8 peerDependencies peerDependenciesMeta
EXIT_CODE: 0
Output Summary: `npm install` exited 0 (added 651 packages, no `ERESOLVE` error) and wrote `package-lock.json`; `npm ls --depth=0` exited 0 and lists all 24 declared packages. DD6 resolved to `@testing-library/jest-dom` `^8` (8.x declares Jest support and its `vitest` peer is optional). No `electron` package is present. `ajv` is present only as a transitive dependency of `eslint` (see Deviation).

- Task: [P1-T2]
- This table is the pull-request body source for AC-17.

## Packages

| Package | Section | Range | Resolved (`package-lock.json`) | Reason (spec `## Dependencies`) |
|---|---|---|---|---|
| `react` | dependencies | `^19.3` | 19.3.1 | Renderer UI library, approved by epic decision D6. |
| `react-dom` | dependencies | `^19.3` | 19.3.1 | Renderer UI library (DOM renderer), approved by D6. |
| `typescript` | devDependencies | `~5.9` | 5.9.3 | Compiler and type checker (DD5). |
| `eslint` | devDependencies | `^9.39` | 9.39.5 | Linter (DD5). |
| `typescript-eslint` | devDependencies | `^8.74` | 8.74.0 | Type-aware TypeScript rules and parser (DD7). |
| `eslint-plugin-import` | devDependencies | `^2.32` | 2.32.0 | Required by `typescript.md` (DD7). |
| `eslint-plugin-promise` | devDependencies | `^7.3` | 7.3.0 | Required by `typescript.md` (DD7). |
| `eslint-plugin-security` | devDependencies | `^4.2` | 4.2.1 | Required by `typescript.md` (DD7). |
| `eslint-plugin-office-addins` | devDependencies | `^5.0` | 5.0.1 | Required by `typescript.md` (DD8). |
| `eslint-plugin-react` | devDependencies | `^7.37` | 7.37.5 | JSX rules for the renderer (DD7). |
| `eslint-plugin-react-hooks` | devDependencies | `^7.1` | 7.1.1 | Hook rules for the renderer (DD7). |
| `prettier` | devDependencies | `^3.10` | 3.10.1 | Formatter (DD17). |
| `vite` | devDependencies | `^8.4` | 8.4.1 | Renderer build (DD2). |
| `@vitejs/plugin-react` | devDependencies | `^6.3` | 6.3.1 | Renderer build, React transform (DD2). |
| `jest` | devDependencies | `^30.5` | 30.5.2 | Test runner (DD13). |
| `jest-environment-jsdom` | devDependencies | `^30.5` | 30.5.2 | DOM test environment (DD13). |
| `ts-jest` | devDependencies | `^29.4.15` | 29.4.15 | TypeScript transform for Jest (DD13). |
| `@types/jest` | devDependencies | `^30` | 30.0.0 | Jest global types. |
| `@types/react` | devDependencies | `^19` | 19.3.3 | React types (DD4). |
| `@types/react-dom` | devDependencies | `^19` | 19.3.0 | React DOM types (DD4). |
| `@testing-library/react` | devDependencies | `^16.3` | 16.3.3 | Component tests (DD6). |
| `@testing-library/dom` | devDependencies | `^10` | 10.4.2 | DOM queries for component tests (DD6). |
| `@testing-library/jest-dom` | devDependencies | `^8` | 8.0.0 | DOM matchers (DD6; see decision below). |
| `dependency-cruiser` | devDependencies | `^18.9` | 18.9.0 | Architecture-boundary check (DD15). |

## DD6 Decision

`npm view @testing-library/jest-dom@8 peerDependencies peerDependenciesMeta` output:

```text
peerDependencies = { vitest: '>=5 <6', '@testing-library/dom': '>=10 <11' }
peerDependenciesMeta = { vitest: { optional: true } }
```

`npm view @testing-library/jest-dom@8 exports description` reports the description `Custom jest matchers to test the state of the DOM` and a `./jest-globals` export; the installed `types/index.d.ts` extends the `jest.Matchers` interface. 8.x therefore declares Jest support and its `vitest` peer is optional, not required. Per the DD6 rule the range is `^8` (resolved 8.0.0) instead of `^6`.

## Deviation (recorded, non-blocking)

- Acceptance text: "a Grep of `package.json` and `package-lock.json` for `"electron"` and `"ajv"` has no match".
- Observed: `package.json` has no match for either token; `package-lock.json` has no `"electron"` match and two `"ajv": "^6.14.0"` matches, both dependency entries of `node_modules/@eslint/eslintrc` and `node_modules/eslint`.
- Cause: ESLint 9 (required by DD5 and `typescript.md`) depends on `ajv` 6 for its own configuration-schema validation. No direct `ajv` dependency was added, which is the spec non-goal ("no `ajv`", D2/D3 sidecar schemas) and the plan constraint ("no `ajv` ... added by hand").
- Disposition: accepted; the intent of the condition (no direct `electron` or `ajv` dependency) holds. Reported to the orchestrator in the completion summary.

## Other notes

- `npm install` reported 18 moderate-severity advisories in transitive development dependencies and an unapproved install script for `@parcel/watcher` (not run). Neither affects the toolchain stages; recorded for the orchestrator.
