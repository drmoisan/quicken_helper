# ESLint Configuration Check

Timestamp: 2026-12-03T07-39
Command: npx eslint eslint.config.mjs ; npx eslint --print-config desktop/shared/clock.ts ; npx eslint --print-config tests/desktop/renderer/app.test.tsx ; node SCRATCH/issue-45-cfgcheck.cjs <each printed config>
EXIT_CODE: 0
Output Summary: `npx eslint eslint.config.mjs` exit 0. In both printed configurations `no-restricted-syntax`, `@typescript-eslint/no-floating-promises`, `@typescript-eslint/no-misused-promises`, and all 12 `@typescript-eslint/no-unsafe-*` rules have severity 2; `parserOptions.project` is `true`; plugin keys `office-addins`, `promise`, `security`, `import`, `react`, `react-hooks` are present. Checker result: RESULT PASS for both files.

- Task: [P1-T4]

## Printed configuration facts (both files identical for these keys)

| Rule or key | `desktop/shared/clock.ts` | `tests/desktop/renderer/app.test.tsx` |
|---|---|---|
| `no-restricted-syntax` | 2 (four selectors) | 2 (four selectors) |
| `@typescript-eslint/no-floating-promises` | 2 | 2 |
| `@typescript-eslint/no-misused-promises` | 2 | 2 |
| `@typescript-eslint/no-unsafe-argument` | 2 | 2 |
| `@typescript-eslint/no-unsafe-assignment` | 2 | 2 |
| `@typescript-eslint/no-unsafe-call` | 2 | 2 |
| `@typescript-eslint/no-unsafe-class-instance-assignment` | 2 | 2 |
| `@typescript-eslint/no-unsafe-declaration-merging` | 2 | 2 |
| `@typescript-eslint/no-unsafe-enum-assignment` | 2 | 2 |
| `@typescript-eslint/no-unsafe-enum-comparison` | 2 | 2 |
| `@typescript-eslint/no-unsafe-function-type` | 2 | 2 |
| `@typescript-eslint/no-unsafe-member-access` | 2 | 2 |
| `@typescript-eslint/no-unsafe-return` | 2 | 2 |
| `@typescript-eslint/no-unsafe-type-assertion` | 2 | 2 |
| `@typescript-eslint/no-unsafe-unary-minus` | 2 | 2 |
| `languageOptions.parserOptions.project` | `true` | `true` |

Printed plugin list (clock.ts): `["@","@typescript-eslint:@typescript-eslint/eslint-plugin@8.74.0","import:eslint-plugin-import@2.32.0","promise","security:eslint-plugin-security@4.2.1","react","react-hooks:eslint-plugin-react-hooks@7.0.0","office-addins:eslint-plugin-office-addins@5.0.0"]` (version strings are the plugins' own `meta` values).

`no-restricted-syntax` selectors: `MemberExpression[object.name='Date'][property.name='now']`, `MemberExpression[object.name='Math'][property.name='random']`, `CallExpression[callee.name=/^(setTimeout|setInterval)$/]`, `MemberExpression[property.name=/^(setTimeout|setInterval)$/]`; the block's `ignores` is the named empty array `determinismInfrastructureAllowlist`.

## Configuration decision recorded for self-review

- `import/no-unresolved` is set to `off` (printed value `[0]`). The `import` plugin's Node resolver does not read package `exports` maps, so it reported `eslint/config` and `typescript-eslint` as unresolved in `eslint.config.mjs`. Module resolution is checked by `tsc` (TypeScript files) and by the dependency-cruiser `not-to-unresolvable` rule (`desktop/`). This is a configuration choice, not a suppression comment; it is listed as a self-review row in [P3-T4].
- `*.cjs` exception: `@typescript-eslint/no-require-imports` is `off` only for `**/*.cjs` (CommonJS configuration files), and `disableTypeChecked` applies to `**/*.{cjs,mjs}`.
- `office-addins` is registered with no rule set enabled (DD8).
