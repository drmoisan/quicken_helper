# Privacy Guard — Research (Issue #60)

- Issue: #60
- Branch: `feature/privacy-guard-60` (base `main` at d1f313a)
- Sources read: `issue.md`, `spec.md`, `.dev/potential/promoted/2026-12-03-privacy-guard.md`, `CLAUDE.md`, the rules under `.claude/rules/` (general code change, unit test, Python, Python suppressions, CI workflows), the `execution-environment` skill, `.github/workflows/ci.yml`, `pyproject.toml`, `.gitignore`, `.pre-commit-config.yaml`, `.push-down-manifest.json`, `docs/developer-tooling.md`, and the issue 58 code review.
- Method: read-only Grep and Glob over the working tree. The Grep tool honors `.gitignore`, so the results cover tracked files plus untracked files that are not ignored (the issue 60 folder itself). `git ls-files`, `git log`, and `git show` were not available to this agent; facts that need them are marked "orchestrator to confirm".
- Privacy handling: this file names no personal value. Sensitive values are referred to by file, line, and kind. The filename stamp was supplied by the orchestrator; this agent cannot read the clock.

## Exposure Inventory (Verified)

### Repository-owned, editable

| Kind | File | Line | Fix |
|---|---|---|---|
| `- Author:` with a personal name | `.dev/active/0022-harness-baseline-integration/issue.md` | 4 | value becomes `repository owner` |
| same | `.dev/active/0024-ci-upgrade-and-dependabot/issue.md` | 4 | same |
| same | `.dev/active/0028-convert-tab-empty-input-path-guard/issue.md` | 4 | same |
| same | `.dev/potential/promoted/2026-12-02-harness-baseline-integration.md` | 4 | same |
| same | `.dev/potential/promoted/2026-12-02-ci-upgrade-and-dependabot.md` | 4 | same |
| same | `.dev/potential/promoted/2026-12-02-convert-tab-empty-input-path-guard.md` | 4 | same |
| Session link | `.dev/active/0040-phase-12-background-tasks-progress-hooks/evidence/other/pr-body.2026-12-03T03-55.md` | 125 | delete the line (the generator line at 123 stays) |
| Session link | `.dev/active/0042-phase-12-configurable-pipelines/evidence/other/pr-body.2026-12-03T05-46.md` | 111 | delete the line |
| Surname inside a grep pattern | `.dev/active/0046-desktop-electron-shell/policy-audit.2026-12-03T09-52.md` | 486 | replace the surname alternative with a generic placeholder such as `<owner-pattern>`; the other alternatives of the pattern stay. The later audit `policy-audit.2026-12-03T10-20.md` line 486 is a different command and carries no name. |
| Absolute host path (key `destination_root`) | `artifacts/claude-customizations/push-down-20261202T122632Z.json` | 3 | replace the value with a placeholder such as `<destination-root>` |
| Absolute host path (key `repo_root`, includes the extension id) | same file | 5649 | replace with `<extension-resources-root>` |
| Absolute host path (`destination_root`) | `artifacts/claude-customizations/push-down-20261202T125222Z.json` | 3 | as above |
| Absolute host path (`repo_root`) | same file | 5585 | as above |

The two push-down records are not keys of `.push-down-manifest.json` (a search of the manifest for `artifacts/claude-customizations` returns no match), so they are repository-owned. No code reads them: the only references to `claude-customizations/push-down-` or `destination_root` outside the records are in the issue 22 feature documents. They are written by the extension on each push-down run, so every future run writes a new record with absolute paths; the scanner blocks the commit of such a record until its two root values are replaced, and `docs/developer-tooling.md` must say so.

### Push-down managed (listed in `.push-down-manifest.json`; not edited here)

| File | Manifest line | Hit line | Kind |
|---|---|---|---|
| `.claude/settings.json` | 2853 | 80 | `additionalDirectories` entry with an absolute host path |
| `.claude/skills/cleanup-merged-worktrees/SKILL.md` | 2878 | 524, 534 | example paths with the host user name |
| `.mcp.json` | 3513 | 5 | npm scope of the MCP package; contains the owner name form. Not a generic-rule hit; relevant only to owner patterns and the allow-list. |

These three generic-rule hits (settings 80, SKILL 524 and 534) are the baseline population. `.mcp.json` line 5 is handled by the allow-list, not the baseline.

### Not exposures (placeholder or regex text)

- `.claude/agent-memory/atomic-executor/project_msys_path_to_python.md` lines 3, 8, 12: `/c/Users/...` and `C:/Users/...` (placeholder `...`). Tracked, repository-owned memory.
- `.claude/skills/test-execution-policy/scripts/TestCadenceDiagnostic.psm1` line 31: `/home/runner` (CI runner path; push-down managed, manifest line 3483).
- `.dev/active/0050-desktop-packaging-tk-retirement/policy-audit.2026-12-03T12-44.md` line 332 and `tests/desktop/main/sidecar-command.test.ts` line 9: `C:\Users\user` (placeholder `user`).
- Regex text, not paths: `.claude/skills/cleanup-merged-worktrees/scripts/cleanup_worktrees_preserve_lib.sh` lines 480-481; the policy audits of issues 45 (line 492), 47 (line 347), and 58 (line 332), which hold `/Users/` or `/home/` followed by `|`, a backtick, or `[`.

### Other categories

No hits in the working tree for: social-security-number form, 9-digit standalone numbers, secret prefixes or private-key headers, tracked financial data files (`.qif`, `.qfx`, `.ofx`, `.qdx`, `.qbo`, `.csv`, `.xls`, `.xlsx`, `.xlsm`), or forbidden generated files (`.coverage`, `pyright.log`, and `logs/app.log` exist but are ignored by `.gitignore` lines 2, 17, 23). Email addresses: three, all the same third-party maintainer address in `package-lock.json` lines 768, 11164, 12091. Owner-specific pattern counts were not measured (the patterns are not available to this agent by design); see Pre-Mortem `Evidence`.

## Current Tooling Layout

- No `scripts/` directory and no Python tooling scripts exist (Glob `scripts/**/*.py` returns nothing). No `.githooks/` directory exists.
- `pyproject.toml`: `[tool.pytest.ini_options] testpaths = ["tests"]` (line 37); `[tool.coverage.run] source = ["quicken_helper"]`, `branch = true`, `relative_files = true` (lines 44-47); no `omit`. `scripts/` is therefore outside coverage measurement today.
- Black (`extend-exclude` line 53) and Ruff (`extend-exclude` line 60) exclude only `.claude`, `.agents`, `.codex`, `artifacts`, `node_modules`; Pyright (`exclude` lines 109-122) has no `include`, so it checks the whole project minus its excludes. All three already cover a new `scripts/` tree.
- There is no `tests/__init__.py` and no `conftest.py`, so pytest uses rootdir-prepend import mode and test basenames must be unique across `tests/`. No existing test is named `test_privacy_*`.
- Ruff selects `S` (bandit). A `subprocess.run` call raises S603 and, with a bare `"git"`, S607. `.claude/rules/python-suppressions.md` pre-authorizes `# noqa: S603 - static analysis can't verify runtime validation` only when the executable is resolved through `shutil.which()`; S607 is not authorized and is avoided by passing the `which()` result.
- `quality-tiers.yml` is absent, so no tier-dependent gate applies; the 85% line and 75% branch per-file floors apply.

Required changes so the scanner is measured:

1. Make `scripts/` and `scripts/privacy/` regular packages (`__init__.py` in each). Coverage skips subdirectories without `__init__.py` when discovering unexecuted files (`include_namespace_packages` defaults to false), so without them an unimported file would be invisible.
2. `source = ["quicken_helper", "scripts"]` in `[tool.coverage.run]`. The CI step runs `--cov` with no argument, so the configured source decides the population and the totals checked by `Enforce Python coverage thresholds`.
3. `pythonpath = ["."]` in `[tool.pytest.ini_options]` so `import scripts.privacy...` resolves in tests without relying on the editable install's path file (orchestrator to confirm with a task-check run).
4. Per-file measurement uses the dotted form `--cov=scripts.privacy`.

## Candidate Approaches

### Selected: small stdlib package `scripts/privacy/` with an injected repository reader

| File | Responsibility | Estimate |
|---|---|---|
| `scripts/__init__.py`, `scripts/privacy/__init__.py` | empty package markers | 0 statements |
| `scripts/privacy/rules.py` | pure rules: `Finding` dataclass (path, line, column, rule id, rule name, match length), each rule as a function from `(path, line_number, text)` to findings, Luhn and ABA checksums, allow-lists, masking, owner-pattern matching | ~260 lines |
| `scripts/privacy/sources.py` | `RepositoryReader` Protocol and `GitRepositoryReader`: tracked paths (`git ls-files -z`), blob text, staged names and added lines (`git diff --cached -U0`), range added lines (`git diff -U0 base...head`), commit metadata (`git log --format=%H%x00%ae%x00%ce%x00%B%x1e base..head`). The git call goes through one injected `runner: Callable[[Sequence[str]], str]`; the default runner resolves `git` with `shutil.which` | ~180 lines |
| `scripts/privacy/baseline.py` | load and validate the committed baseline, restrict entries to manifest keys, match findings, report stale entries | ~120 lines |
| `scripts/privacy/check_private_data.py` | CLI: `argparse`, mode dispatch, owner-pattern loading (environment mapping and local-file text injected), report rendering, exit code | ~180 lines |

The issue names `scripts/privacy/check_private_data.py`; it stays the entry point (`python -m scripts.privacy.check_private_data`). One file would exceed the 500-line guidance tier, so the split follows the issue's own allowance. Tests need no git and no files: they pass a fake `RepositoryReader` (or a fake `runner` for `GitRepositoryReader`), an environment dictionary, and in-memory text.

Rejected alternatives: one 700-line file (passes the hard limit but mixes pure rules with I/O and crosses the advisory tier); a third-party scanner such as gitleaks or detect-secrets (new dependency, no owner-pattern secrecy model, no `.dev` author rule; the issue requires the standard library only).

### CLI and exit codes

- `--mode staged` | `--mode range --base <sha> --head <sha>` | `--mode tree`; `--baseline config/privacy-baseline.json` (default); `--owner-patterns-file .privacy-deny-patterns` (default).
- Output, one line per finding: `<path>:<line>:<column>: <RULE_ID> <rule-name> [masked, <n> chars]`. Commit findings: `commit <sha12>: <RULE_ID> <rule-name> (author|committer|message) [masked, <n> chars]`. No part of a matched value is printed; the matched text never reaches a log, which also protects owner patterns that Actions would not mask piecewise.
- A summary line with counts per rule, the number of baselined hits, and either `owner patterns: <n> loaded from <environment|local file>` or `owner patterns: not supplied; generic rules only` (stderr warning; not a failure, per the issue's constraint).
- Exit 0: no unbaselined finding and no stale baseline entry. Exit 1: at least one finding or stale entry. Exit 2: usage or environment error (unknown mode, missing `--base`/`--head` in range mode, `git` not found, a git command failing, an unreadable or invalid baseline, a baseline entry whose path is not a manifest key).

### Rule set (IDs for the plan)

| ID | Rule | Scope and exclusions |
|---|---|---|
| PRV001 | user-profile path | `(?i)\b[a-z]:[\\/]{1,2}users[\\/]{1,2}(?P<n>[A-Za-z0-9._-]+)`, `(?i)/(?:c\|mnt/c)/users/(?P<n>…)`, `/Users/(?P<n>…)`, `/home/(?P<n>…)`; the name class excludes `|`, backtick, `[`, `<`, `$`, `%`, so regex text and `<user>`, `$USER`, `%USERNAME%` forms never match. Allowed names (case-insensitive exact): `user`, `username`, `runner`, `example`, `public`, `default`, `...`. One finding per line. |
| PRV002 | email outside allow-list | Allowed: `*@users.noreply.github.com`, `noreply@github.com`, `noreply@anthropic.com`, any address at `example.com`, `example.org`, `example.net`, or a `.invalid`/`.test`/`.example` domain, and the exact lock-file maintainer address of `package-lock.json` (allowed only in `package-lock.json`). |
| PRV003 | card number | 13-19 digits with optional single space or hyphen separators, not preceded by `.` or a digit or letter and not followed by a digit or letter, first digit 2-6, Luhn-valid. |
| PRV004 | bank routing number | exactly 9 digits with letter/digit boundaries, not preceded by `.`, first two digits in 00-12, 21-32, 61-72, or 80, and the ABA weighted checksum (3, 7, 1) divisible by 10. |
| PRV005 | social-security-number form | `\d{3}-\d{2}-\d{4}` with boundaries, excluding area 000, 666, 900-999, group 00, serial 0000. |
| PRV006 | session link | `claude\.ai/code/session_[A-Za-z0-9]+` (an identifier must follow, so prose and regex text naming the prefix do not match). |
| PRV007 | secret | `gh[pousr]_[A-Za-z0-9]{36}`, `github_pat_[A-Za-z0-9_]{22,}`, `AKIA[0-9A-Z]{16}`, `xox[abprs]-[A-Za-z0-9-]{10,}`, `sk-ant-[A-Za-z0-9_-]{20,}`, `-{5}BEGIN [A-Z ]*PRIVATE KEY-{5}` (the source writes the dashes as `-{5}` so the rule text never matches itself). |
| PRV008 | forbidden generated file | path rule: `.coverage`, `.coverage.*`, `*.log`, `.env`, `.env.*`, `settings.local.json`, `*.sqlite`, `*.db`. |
| PRV009 | financial data file | path rule: `.qif`, `.qfx`, `.ofx`, `.qdx`, `.qbo`, `.csv`, `.xls`, `.xlsx`, `.xlsm` (case-insensitive) outside `tests/fixtures/synthetic/`. |
| PRV010 | author line | path under `.dev/`, line matching `^- Author: ` whose value is not exactly `repository owner`. |
| PRV011 | owner pattern | each owner pattern as a case-insensitive literal (`re.escape`, no user regex, so no ReDoS); a match whose span lies wholly inside an allow-listed public token occurrence is suppressed. |
| PRV012 | commit identity | range mode only: author or committer email not matching `*@users.noreply.github.com` or `noreply@github.com`. |

Binary handling: a blob with a NUL byte in its first 8192 bytes is skipped for content rules (path rules still apply). Content rules apply to added lines in staged and range modes and to every line in tree mode; PRV002, PRV006, PRV007, and PRV011 also apply to commit messages in range mode.

Public-token allow-list for PRV011 (committed; these are public identifiers already in the tree): the repository owner's GitHub handle in `github.com/<handle>/` and `<handle>/quicken_helper` forms (as in every `issue.md` line 8), the npm scope of `.mcp.json` line 5, and the extension identifier that appears in the `repo_root` path of the push-down records. The surname is a substring of the handle and of the scope, so the suppression must be span-based (the owner match lies inside an allowed token occurrence on the same line), not line-based; a line that holds both an allowed token and a separate owner match still fails.

### Owner-specific deny patterns

- Sources, in order: the environment variable `PRIVACY_DENY_PATTERNS` (newline-separated; blank lines and `#` lines ignored), then the untracked local file `.privacy-deny-patterns` at the repository root (same format). The CLI receives `os.environ` and a file-reading callable, so tests inject both.
- `.gitignore` gains `/.privacy-deny-patterns` (and, recommended, `/.claude/settings.local.json`).
- Test that the local file is ignored: a unit test reads the committed `.gitignore` text and asserts the anchored line exists; it runs no git. The CI job additionally runs `git check-ignore -q .privacy-deny-patterns` as a step, which is the real proof.
- Proof that no committed file contains the patterns: a unit test cannot know the patterns. The proof is the tree-mode scan with the patterns supplied: in CI on every pull request and push to `main`, and once locally by the owner before the pull request (see `Automation Feasibility`).
- CI supply: recommended deviation from the issue text. An Actions configuration variable is not masked: GitHub prints step-level `env:` values in the log header of each step, and the repository's logs are public. Use a repository secret named `PRIVACY_DENY_PATTERNS`, which Actions masks. Secrets are absent on fork and Dependabot pull requests; the job then runs the generic rules and prints the not-supplied line, as the issue requires for an absent value. The spec must record this decision; the owner confirms it.

### Baseline (`config/privacy-baseline.json`)

```json
{
  "schema_version": 1,
  "entries": [
    { "path": ".claude/settings.json", "rule": "PRV001", "line": 80,
      "line_sha256": "<hex SHA-256 of the line text without its terminator>",
      "action": "fix in the source repository of the push-down" }
  ]
}
```

- No value is stored. `line_sha256` hashes the whole line, so any edit to the line invalidates the entry; matching is on `(path, rule, line_sha256)`, and `line` is informative (it may move on a push-down refresh).
- The values are already public in those push-down files, so the hash discloses nothing new.
- Anti-escape rules: an entry whose `path` is not a key of `.push-down-manifest.json` is an error (exit 2); an entry matching no finding is stale (exit 1), like `config/poshqc-leak-allowlist.json` in the source repository; PRV011 and PRV012 hits are never baselined.
- Initial population: three entries (settings 80, SKILL 524, SKILL 534), each PRV001. Owner-pattern hits in push-down files cannot be baselined; if the tree scan with owner patterns finds one (for example in `.mcp.json` outside the allowed scope token), that is a push-down source fix and a blocker to report, not a baseline entry.

## False-Positive Survey (Working Tree)

| Rule | Raw hits | After rule exclusions | Classes removed |
|---|---|---|---|
| PRV001 | 13 lines in 8 files (drive, MSYS, and `/home` forms); 9 `/Users/` matches overlap the same lines | 7 → 3 after the record fix | `...` placeholder (3), `user` placeholder (2), `/home/runner` (1); regex text never matches the strict name class |
| PRV002 | 3 | 0 | lock-file maintainer address (allowed in `package-lock.json`) |
| PRV003 | 9 digit runs of 13-19 | 0 | `9007199254740991` (4, Luhn-invalid; it is the JavaScript max safe integer), decimal fractions in `.dev/active/0034-.../evidence/qa-gates/coverage-per-file.2026-12-03T00-19.json` lines 10, 23, 71, 83, 107 (5, preceded by `.`) |
| PRV004 | 0 | 0 | hex hashes in `poetry.lock` and `package-lock.json` are excluded by the letter/digit boundary |
| PRV005 | 0 | 0 | — |
| PRV006 | 2 | 2 (fixed in tree) | — |
| PRV007 | 0 | 0 | — |
| PRV008 | 0 tracked | 0 | ignored files only |
| PRV009 | 0 tracked | 0 | — |
| PRV010 | 6 | 6 (fixed in tree) | — |
| PRV011 | not measured | — | handle, scope, extension id suppressed by span |

The scanner's own tests must not trip the scanner: samples are assembled at run time (for example a path from `"C:" + "\\" + "Users" + "\\" + name`, an email from local part, `"@"`, and domain, a card number from a 15-digit prefix plus a computed Luhn check digit, a routing number from eight digits plus a computed check digit, a key header from `"-" * 5`). The rule sources use regex text that the strict classes do not match (see PRV001, PRV006, PRV007). The CI tree scan is the regression check for both.

## CI Wiring

Current `ci.yml`: seven jobs (`workflow-lint` line 31, `static-checks` 64, `quality-checks` 104, `typescript-checks` 195, `desktop-package-smoke` 262, `full-run-marker` 329, `ci-required-gate` 338); triggers `push` to `main`, `pull_request` to `main` and `epic/**`, `workflow_dispatch`; every action is pinned to a full SHA with a version comment, enforced by `Workflow lint` lines 50-59.

New job (after `desktop-package-smoke`):

```yaml
  privacy-scan:
    name: Privacy scan
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
          fetch-depth: 0
      - name: Set up Python
        uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.13"
      - name: Require the local pattern file to be ignored
        run: git check-ignore -q .privacy-deny-patterns
      - name: Scan the pull request's commits
        if: github.event_name == 'pull_request'
        env:
          PRIVACY_DENY_PATTERNS: ${{ secrets.PRIVACY_DENY_PATTERNS }}
          BASE_SHA: ${{ github.event.pull_request.base.sha }}
          HEAD_SHA: ${{ github.event.pull_request.head.sha }}
        run: python -m scripts.privacy.check_private_data --mode range --base "${BASE_SHA}" --head "${HEAD_SHA}"
      - name: Scan the full tree
        env:
          PRIVACY_DENY_PATTERNS: ${{ secrets.PRIVACY_DENY_PATTERNS }}
        run: python -m scripts.privacy.check_private_data --mode tree
```

- Runner: Linux, standard library only, no Poetry install (the job is fast and independent).
- Depth: `fetch-depth: 0`. On `pull_request` the checkout is the merge ref, whose parents are the base and head commits, so both SHAs and their history are present. `base.sha..head.sha` lists only the pull request's own commits (including any local merge of `main` into the branch, whose merged-in commits are reachable from the base and excluded). This limits the identity check to the pull request and leaves the existing history on `main`, which the brief reports contains non-noreply commits, outside the check.
- Tree mode runs on every event, including pull requests, so a stale baseline or a push-down refresh is caught before merge rather than after. Push to `main` and `workflow_dispatch` run tree mode only.
- Commit identity: commit-range mode fails a commit whose author or committer email is not a noreply address (AC). On `main`, merges are not checked by range mode, so whether a GitHub-created merge commit carries a noreply committer does not affect the gate. Documented GitHub behavior is that web-flow merge and squash commits carry the committer `GitHub <noreply@github.com>` and an author email that follows the merging account's email-privacy setting (orchestrator to confirm with `git log --format='%ae %ce' -5 origin/main`).
- Pinning and actionlint: both actions reuse SHAs already in `ci.yml`, so the pin check passes unchanged; every expression reaches the shell through `env:`, and variables are quoted for shellcheck.
- `full-run-marker.needs` (line 331) and `ci-required-gate.needs` (line 341) each gain `privacy-scan`.
- `CLAUDE.md` `## Trunk and CI`: line 85 "seven checks" becomes "eight checks" with `Privacy scan` in the list; a new sub-bullet describes the job; line 91 "the five jobs above" becomes "the six jobs above". `CLAUDE.md` is a policy file; the edit is requested by owner-authored issue #60 item 4, which the orchestrator records as the authority.
- `docs/developer-tooling.md`: line 88 "seven" to "eight"; a `Privacy scan` table row; line 97 "five" to "six"; a `## Privacy Scan` section (rules, modes, local file, secret setup, baseline policy, push-down record sanitizing); the `## Pre-commit Hooks` section (lines 74-82) gains the hook.
- No test in `tests/` pins `ci.yml` (Grep of `tests/` for `ci.yml|workflows` finds only an unrelated controller test), so the job list changes no existing test.

## Local Hook

Recommended deviation from issue item 5: register the scanner as a `repo: local` hook in the existing `.pre-commit-config.yaml` instead of a `.githooks/pre-commit` with `core.hooksPath`.

- The repository already documents `poetry run pre-commit install` (`docs/developer-tooling.md` line 78) and `pre-commit` is a dev dependency (`pyproject.toml` line 11). pre-commit refuses to install when `core.hooksPath` is set, so `git config core.hooksPath .githooks` would disable the documented Black, Ruff, Pyright, and marker hooks.
- Entry: `id: privacy-scan`, `language: python`, `entry: python -m scripts.privacy.check_private_data --mode staged`, `pass_filenames: false`, `always_run: true`. No additional dependencies.
- If the owner keeps `.githooks/pre-commit`, it must be POSIX `sh` that runs the scanner and then `pre-commit run` when available, and the documentation must state that it replaces the pre-commit installation.
- Coexistence with Claude Code hooks: `.claude/hooks/` are PreToolUse hooks on agent tool calls and do not touch git hooks. A git hook installed in the common `.git/hooks` directory runs for every worktree, including agent worktrees, when an agent runs `git commit`. `.claude/hooks/validate-bash.ps1` does not block `--no-verify` (no match); plans must not use it. Nothing installs the hook automatically.

## Commit Messages and the Session Trailer

The current attribution instruction for agent commits appends a session-link trailer, and the evidence pull-request bodies acquired their session links the same way. Range mode applies PRV006 to commit messages, so every agent commit carrying that trailer fails the `Privacy scan` job. The harness states that the user's own instructions about these lines take precedence. Recommended: the owner adds a `CLAUDE.md` line stating that commit messages and pull request bodies carry no session link (this also prevents recurrence in `pr-body` evidence). Alternative: exempt commit messages from PRV006 (weaker; leaves the link in public history). This branch has no commits yet (git status at session start), so the decision must precede the first commit of the feature.

## Carry-Over Notes From Issue 58

| Note | File and line | Smallest change | Test |
|---|---|---|---|
| `[ ]` category | `tests/controllers/test_transfer_guard.py` parameter list lines 45-58 | add `("[ ]", True)` with a comment that a whitespace-only name is treated as a transfer (protective direction, spec wording "at least one character") | the new parameter itself; no production change |
| Singular status line | `desktop/renderer/merge/rowFormat.ts` line 221 (doc comment line 209) | `transfer transaction${skipped === 1 ? "" : "s"}`; update the doc comment | `tests/desktop/renderer/merge/rowFormat.test.ts` line 320 expects `Skipped 1 transfer transaction (left unchanged).`; line 315 (count 2) unchanged; `tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx` line 65 expects the singular. Both ternary branches stay covered. The spec of this feature records the wording change (issue 58 spec B3 named the plural form). |
| Recorder return type | `tests/sidecar/test_sidecar_context.py` line 116 (`recorder(calls, ["txn"])`) | the shared assertion at line 188 requires `["txn"]` for every case, so remove `case_apply_splits` from the parameter list (line 168) and add one test that patches `apply_excel_splits` with `recorder(calls, 3)` and asserts the call tuple `(MATCH, {"clear_top_category": True})` and the value `3` | the new test |

`quicken_helper/sidecar/handlers_session.py` line 151 and `quicken_helper/controllers/match_excel.py` line 551 use "transfer transactions" in docstrings only and need no change.

## Recommended Scope

Production files (new or changed code measured by coverage):

1. `scripts/privacy/rules.py` (new)
2. `scripts/privacy/sources.py` (new)
3. `scripts/privacy/baseline.py` (new)
4. `scripts/privacy/check_private_data.py` (new)
5. `desktop/renderer/merge/rowFormat.ts` (changed)

Production-file count: 5 (4 Python, 1 TypeScript), plus 2 empty package markers (`scripts/__init__.py`, `scripts/privacy/__init__.py`) that carry no statements. Six non-test Python files exceed the direct-mode batch budget of three, so the run needs the `large` route checkpoint.

Test files: `tests/scripts/privacy/test_privacy_rules.py`, `test_privacy_sources.py`, `test_privacy_baseline.py`, `test_privacy_cli.py` (includes the `.gitignore` assertion), plus edits to `tests/controllers/test_transfer_guard.py`, `tests/sidecar/test_sidecar_context.py`, `tests/desktop/renderer/merge/rowFormat.test.ts`, `tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx`. Hypothesis is available for property tests of the Luhn and ABA functions (optional; no tier file).

Configuration and documents: `pyproject.toml`, `.gitignore`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `config/privacy-baseline.json`, `CLAUDE.md`, `docs/developer-tooling.md`, the six author-line files, the two `pr-body` evidence files, the issue 46 policy audit, the two push-down records.

Deferred, with reason:

- Fixes to `.claude/settings.json`, `.claude/skills/cleanup-merged-worktrees/SKILL.md`, and any owner-pattern hit in `.mcp.json`: push-down managed; fix in the source repository, baseline here.
- History rewrite and GitHub pull-request body edits: out of scope per the issue.
- Dependency-review job: out of scope per the issue.
- Owner-pattern regex syntax: literals only; regex support adds ReDoS risk without a stated need.

## Numeric Derivation Evidence

### Claim: six repository-owned files carry a personal-name `- Author:` line

- Complete Family: files under `.dev/` with a line starting `- Author:`.
- Exhaustive Search Scope: the working tree (tracked plus non-ignored untracked), whole repository for the primary, `.dev/` for the cross-check; template files checked separately (Glob `**/*template*` for `Author:` returns none).
- Inclusion Rules: the line value is not exactly `repository owner`.
- Exclusion Rules: none.
- Primary Search Strategy or Query Expression: set difference of Grep `^- Author:` (44 files) and Grep `^- Author: repository owner\s*$` (38 files).
- Primary Member Set: 0022 issue, 0024 issue, 0028 issue, promoted 2026-12-02 harness-baseline-integration, ci-upgrade-and-dependabot, convert-tab-empty-input-path-guard.
- Primary Count: 6.
- Cross-check Search Strategy or Query Expression: direct Grep `^- Author: ([^r]|r[^e])` over `.dev/`.
- Cross-check Member Set: the same six paths.
- Cross-check Count: 6.
- Member-set Comparison: identical sets.

### Claim: `ci.yml` has seven jobs today and eight after the change

- Complete Family: keys under `jobs:` in `.github/workflows/ci.yml`.
- Exhaustive Search Scope: the whole file (357 lines).
- Inclusion Rules: a two-space-indented key under `jobs:`.
- Exclusion Rules: none.
- Primary Search Strategy or Query Expression: full read of the file; job keys at lines 31, 64, 104, 195, 262, 329, 338.
- Primary Member Set: workflow-lint, static-checks, quality-checks, typescript-checks, desktop-package-smoke, full-run-marker, ci-required-gate.
- Primary Count: 7.
- Cross-check Search Strategy or Query Expression: the `needs:` list of `ci-required-gate` (line 341) plus the gate itself.
- Cross-check Member Set: the six needed ids plus ci-required-gate.
- Cross-check Count: 7.
- Member-set Comparison: identical; adding `privacy-scan` gives 8.

### Claim: three baseline entries

- Complete Family: PRV001 hits in push-down managed files after allow-list.
- Exhaustive Search Scope: the working tree.
- Inclusion Rules: path is a key of `.push-down-manifest.json`; the name segment is not an allowed placeholder.
- Exclusion Rules: `...`, `user`, `runner` names; regex text.
- Primary Search Strategy or Query Expression: Grep of the drive, MSYS, and `/home` forms with the strict name class (13 lines in 8 files), filtered by manifest membership and allow-list.
- Primary Member Set: settings 80, SKILL 524, SKILL 534.
- Primary Count: 3.
- Cross-check Search Strategy or Query Expression: Grep `/Users/[A-Za-z0-9._-]+` (9 lines in 4 files) plus the backslash drive form, filtered the same way.
- Cross-check Member Set: SKILL 524, SKILL 534 from the `/Users/` query; settings 80 from the backslash drive form (the `/Users/` query cannot match a backslash path).
- Cross-check Count: 3.
- Member-set Comparison: identical after union; the `.mcp.json` scope is not a PRV001 hit.

## Testing Implications

- Every rule: positive, negative, and boundary samples built at run time; parametrized matrices; checksum functions with computed check digits and one-digit-off negatives.
- Masking: assert that no rendered line contains the sample value or any 4-character substring of it.
- Modes: fake `RepositoryReader` for tree, staged, and range; fake `runner` for `GitRepositoryReader` asserting argv and parsing NUL-separated output; the default runner tested by monkeypatching `subprocess.run` and `shutil.which` (including `which` returning `None`, exit 2).
- Baseline: valid, stale, non-manifest path, malformed JSON, PRV011 entry refused.
- Owner patterns: environment only, file only, both, neither (warning), comment and blank lines, span suppression inside an allowed token and a separate match on the same line.
- Exit codes 0, 1, 2 through `main(argv, environ, read_text, reader)`.
- No temporary files; all text in memory. The `.gitignore` assertion reads the committed file.

## Automation Feasibility

Classification: automatable, with one owner-side step.

- Automatable: every tree fix, the scanner and tests, the workflow job, the hook entry, and the documentation.
- Owner-side step: creating the repository secret `PRIVACY_DENY_PATTERNS` (recommended in place of a variable; see Owner-specific deny patterns). It is a repository settings change, which no agent message can authorize, and its value is personal data. Two routes keep the value out of every command line, log, and file in the repository:
  1. The owner runs `gh secret set PRIVACY_DENY_PATTERNS` with no `--body`; `gh` prompts for the value, so it appears neither in the command text nor in shell history.
  2. The owner creates the untracked `.privacy-deny-patterns` and runs `gh secret set PRIVACY_DENY_PATTERNS < .privacy-deny-patterns`; the command text holds only the file name. With explicit owner approval in the session, the orchestrator could run this same command, because it needs no pattern text in the command.
- `gh variable set` with `--body` is not recommended: the value would be written into a command and, as a variable, printed in public logs.
- Until the secret exists, the job runs the generic rules and prints the not-supplied line; the owner-pattern guarantee then rests on the owner's local tree-mode run with the local file, recorded as evidence that names counts only.

## Pre-Mortem

- Review checklists: a reviewer can block on an unauthorized `# noqa` (S603/S607) or on a `CLAUDE.md` edit without recorded authority. Mitigation: resolve `git` with `shutil.which` and use only the pre-authorized S603 comment; record issue #60 item 4 as the authority for the `## Trunk and CI` edit and keep the edit to the check count, the job bullet, and the `CI full run` count.
- Coverage: adding `scripts` to coverage `source` changes the CI totals, and the per-file gate applies to four new files; the default git runner is the likely uncovered part. Mitigation: test the default runner through monkeypatched `subprocess.run` and `shutil.which`, keep `main` injectable, measure with `--cov=scripts.privacy`, and read branch figures from the JSON report. `rowFormat.ts` keeps both ternary branches covered by the count-1 and count-2 cases.
- Mirror parity: tests mirror `scripts/privacy/` under `tests/scripts/privacy/` with `test_privacy_` prefixes (no `tests/__init__.py`, so basenames must be unique). The `execution-environment` brief describes the source repository's CI, not this one, so no brief copy changes; `CLAUDE.md` and `docs/developer-tooling.md` must agree on eight checks and six `CI full run` needs.
- File size: a single scanner file would pass 500 lines. Mitigation: the four-module split, each estimated under 300 lines; test files split per module.
- Test isolation: tests must not read the real environment, call git, or create files. Mitigation: inject the environment mapping, the file reader, and the git runner; build samples at run time so the test files do not trip the CI tree scan; no global state.
- CI-only behavior: the range step depends on `fetch-depth: 0` and the merge-ref parents; a commit on the branch with a non-noreply email or a session-link trailer fails only in CI. Mitigation: settle the trailer decision and the committer email before the first commit, and have the orchestrator check `git log --format='%ae %ce %B' origin/main..HEAD` before pushing. The Windows test job runs the scanner tests, so repository paths are handled as POSIX strings from git output, never through `os.path`.
- Evidence: evidence files written during this feature can themselves contain absolute paths, session links, or owner patterns and would fail the tree scan. Mitigation: record scratch locations as `SCRATCH`, write no absolute path, and run the tree scan (with the local owner file) over the feature folder before the review; the owner-pattern count is reported as a number only. Owner-pattern hit counts were not measured in this research.
