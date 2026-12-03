# Final QC TypeScript Static

Timestamp: 2026-12-03T09-34
Command: npm run format:check; npm run lint; npm run typecheck; npm run lint:arch
EXIT_CODE: 0
Output Summary: All four static steps passed in one pass on the final tree. Outputs were captured to SCRATCH/fq-format.txt, SCRATCH/fq-lint.txt, SCRATCH/fq-tsc.txt, and SCRATCH/fq-arch.txt.

| Step | Command | Exit code | Finding count |
|---|---|---|---|
| Format | `npm run format:check` (`prettier --check desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts package.json tsconfig.json .prettierrc.json`) | 0 | 0 ("All matched files use Prettier code style!") |
| Lint | `npm run lint` (`eslint desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts`) | 0 | 0 errors, 0 warnings |
| Type check | `npm run typecheck` (`tsc --noEmit`) | 0 | 0 |
| Boundaries | `npm run lint:arch` (`depcruise --config .dependency-cruiser.cjs desktop`) | 0 | 0 violations (34 modules, 72 dependencies) |
