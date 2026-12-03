# Workflow Check

Timestamp: 2026-12-03T07-53
Command: gh api repos/actions/setup-node/git/ref/tags/v7.2.0 ; sh SCRATCH/issue-45-workflow-check.sh (pin grep, actionlint, check-jsonschema through uvx, test-tree search)
EXIT_CODE: 0
Output Summary: `actions/setup-node` v7.2.0 resolves to commit `8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce` (object type `commit`, lightweight tag, no dereference needed); the pin grep prints `Every action reference is pinned to a full commit SHA.`; actionlint (installed on the host) exit 0 with no findings; `check-jsonschema==0.40.0 --builtin-schema vendor.dependabot .github/dependabot.yml` through `uvx` prints `ok -- validation done`, exit 0. Both `needs:` lists contain `typescript-checks`. No file under `tests/` names `ci.yml`, `full-run-marker`, `ci-required-gate`, or `dependabot`.

- Task: [P2-T4]

## setup-node tag resolution

```text
gh api repos/actions/setup-node/git/ref/tags/v7.2.0
{"ref":"refs/tags/v7.2.0", ..., "object":{"sha":"8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce","type":"commit", ...}}
```

The SHA is 40 lowercase hexadecimal characters and appears in the `uses:` line:
`uses: actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0`.

## Check results

| Check | Command | Exit code | Output |
|---|---|---|---|
| Pin grep (`Require commit-SHA pinned actions`) | the step's two `grep` commands over `.github/workflows/*.yml` | 0 | Every action reference is pinned to a full commit SHA. |
| actionlint | `actionlint -color=false` | 0 | no findings |
| Dependabot schema (`Validate dependabot.yml`) | `uvx --from check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml` | 0 | ok -- validation done |

## needs lists

```yaml
  full-run-marker:
    needs: [workflow-lint, static-checks, quality-checks, typescript-checks]
  ci-required-gate:
    needs: [workflow-lint, static-checks, quality-checks, typescript-checks, full-run-marker]
```

## typescript-checks job block (as written)

```yaml
  typescript-checks:
    name: desktop / TypeScript toolchain
    # The desktop front end targets Windows, like the Python test job.
    runs-on: windows-latest
    timeout-minutes: 15
    steps:
      - name: Checkout repository            # actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1, persist-credentials: false
      - name: Set up Node.js                 # actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0, node-version: 22, cache: npm
      - name: Install dependencies           # npm ci
      - name: Check formatting (Prettier)    # npm run format:check
      - name: Lint (ESLint)                  # npm run lint
      - name: Type check (tsc)               # npm run typecheck
      - name: Architecture boundaries (dependency-cruiser)  # npm run lint:arch
      - name: Reject the boundary-violation fixture         # bash: set +e; capture output and status; set -e; fail on status 0 or missing rule name; exit 0
      - name: Test (Jest with coverage)      # npm run test:unit:coverage
      - name: Build renderer (Vite)          # npm run build:renderer
      - name: Upload coverage reports        # if: always(); actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2; name typescript-coverage; path artifacts/typescript/coverage
```

Read as a block, the `typescript-checks` mapping has `name: desktop / TypeScript toolchain`, `runs-on: windows-latest`, and `timeout-minutes: 15` (DD18, AC-12 local part). The violation step body is the same text as `SCRATCH/issue-45-violation-step.sh`, which exited 0 in [P2-T3].

## dependabot.yml npm entry (as written)

```yaml
  - package-ecosystem: npm
    directory: "/"
    patterns: ["*"]
    multi-ecosystem-group: all-dependencies
    ignore:
      - dependency-name: typescript
        update-types: ["version-update:semver-major"]
      - dependency-name: eslint
        update-types: ["version-update:semver-major"]
```

The entry has `package-ecosystem: npm`, `directory: "/"`, and `multi-ecosystem-group: all-dependencies`; its `ignore` list holds one entry for `typescript` and one for `eslint`, each with `update-types` containing `version-update:semver-major` (DD20, AC-5 local part).

## Existing-test disposition search

- `grep -rlE 'ci\.yml|full-run-marker|ci-required-gate|dependabot' tests`: no match.
- `grep -rlE 'full-run-marker|ci-required-gate'` over the repository, excluding `.dev`, `.claude`, `.agents`, `.codex`, `node_modules`, `.venv`, `.git`, and `artifacts`: only `.github/workflows/ci.yml`.
- Disposition: no test or script pins the job set or a `needs:` list; no existing test changes.
