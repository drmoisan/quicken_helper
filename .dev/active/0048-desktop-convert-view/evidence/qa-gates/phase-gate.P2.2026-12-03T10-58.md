# phase-gate.P2

Timestamp: 2026-12-03T10-58
Command: npm run format:check && npm run lint && npm run typecheck && npm run lint:arch && env -u VIRTUAL_ENV poetry run black --check . && env -u VIRTUAL_ENV poetry run ruff check --no-fix && env -u VIRTUAL_ENV poetry run pyright && sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/convert/convertParams.test.ts tests/desktop/renderer/convert/convertErrors.test.ts tests/desktop/renderer/convert/convertState.test.ts tests/desktop/renderer/convert/convertApiAdapter.test.ts tests/desktop/renderer/convert/convertContract.test.ts tests/desktop/renderer/convert/ConvertView.test.tsx tests/desktop/renderer/convert/ConvertView.errors.test.tsx tests/desktop/renderer/app.test.tsx tests/desktop/renderer/app.status-banner.test.tsx tests/desktop/renderer/app.convert.test.tsx tests/desktop/renderer/mount.test.tsx tests/desktop/renderer/main.test.tsx
EXIT_CODE: 0
Duration seconds: 18
Output Summary:
```text

> quicken-helper-desktop@0.0.0 format:check
> prettier --check desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts package.json tsconfig.json .prettierrc.json

Checking formatting...
All matched files use Prettier code style!

> quicken-helper-desktop@0.0.0 lint
> eslint desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts


> quicken-helper-desktop@0.0.0 typecheck
> tsc --noEmit


> quicken-helper-desktop@0.0.0 lint:arch
> depcruise --config .dependency-cruiser.cjs desktop


✔ no dependency violations found (45 modules, 105 dependencies cruised)

All done! \u2728 \U0001f370 \u2728
194 files would be left unchanged.
All checks passed!
0 errors, 0 warnings, 0 informations
WARNING: there is a new pyright version available (v1.1.407 -> v1.1.414).
Please install the new version or set PYRIGHT_PYTHON_FORCE_VERSION to `latest`


Test Suites: 12 passed, 12 total
Tests:       217 passed, 217 total
Snapshots:   0 total
Time:        1.46 s
Ran all test suites matching tests/desktop/renderer/convert/convertParams.test.ts|tests/desktop/renderer/convert/convertErrors.test.ts|tests/desktop/renderer/convert/convertState.test.ts|tests/desktop/renderer/convert/convertApiAdapter.test.ts|tests/desktop/renderer/convert/convertContract.test.ts|tests/desktop/renderer/convert/ConvertView.test.tsx|tests/desktop/renderer/convert/ConvertView.errors.test.tsx|tests/desktop/renderer/app.test.tsx|tests/desktop/renderer/app.status-banner.test.tsx|tests/desktop/renderer/app.convert.test.tsx|tests/desktop/renderer/mount.test.tsx|tests/desktop/renderer/main.test.tsx.
```

Union of selections: the six convert test files, convertView errors file, and the four entry tests (app, app.status-banner, app.convert, mount, main). pytest: no selected tests (no Python file changed).
