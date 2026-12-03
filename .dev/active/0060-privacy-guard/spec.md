# privacy-guard — Spec

- **Issue:** #60
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-03
- **Status:** Draft
- **Version:** 0.3
- **Branch:** `feature/privacy-guard-60` (base `main`)
- **Research:** `.dev/active/0060-privacy-guard/research/2026-12-03T14-40-privacy-guard-research.md` (its recommended scope is authoritative for this spec)

## Overview

The repository is public. The owner's rule is that no personal data is ever committed and that every example is synthetic. A read-only audit on 2026-12-03 found no financial data, family details, credentials, or order data on any ref, but it found identity data in tracked files on `main`: author lines stamped with a personal name by a template tool, absolute host paths that contain a host user name, and session links in evidence files. Nothing mechanical prevents a recurrence, and the next epic handles household and purchase data.

This feature removes the exposures from files this repository owns, adds a standard-library privacy scanner with unit tests, runs it in a new required CI job and as a local pre-commit hook, records the push-down managed hits in a value-free baseline, and delivers the carry-over review notes from issue 58.

This document names no personal value. Sensitive values are referred to by kind, file path, and line number only. Every sample value in tests is synthetic and assembled at run time.

## Behavior

### B1 — Tree fixes in repository-owned files

- The stamped author value becomes `repository owner` at line 4 of each of these files:
  - `.dev/active/0022-harness-baseline-integration/issue.md`
  - `.dev/active/0024-ci-upgrade-and-dependabot/issue.md`
  - `.dev/active/0028-convert-tab-empty-input-path-guard/issue.md`
  - `.dev/potential/promoted/2026-12-02-harness-baseline-integration.md`
  - `.dev/potential/promoted/2026-12-02-ci-upgrade-and-dependabot.md`
  - `.dev/potential/promoted/2026-12-02-convert-tab-empty-input-path-guard.md`
- The session-link line is deleted from `.dev/active/0040-phase-12-background-tasks-progress-hooks/evidence/other/pr-body.2026-12-03T03-55.md` (line 125) and `.dev/active/0042-phase-12-configurable-pipelines/evidence/other/pr-body.2026-12-03T05-46.md` (line 111). The generator line above each stays.
- In `.dev/active/0046-desktop-electron-shell/policy-audit.2026-12-03T09-52.md` line 486, the surname alternative of the grep pattern is replaced with the placeholder `<owner-pattern>`; the other alternatives stay.
- In the push-down records `artifacts/claude-customizations/push-down-20261202T122632Z.json` (lines 3 and 5649) and `artifacts/claude-customizations/push-down-20261202T125222Z.json` (lines 3 and 5585), the `destination_root` value becomes `<destination-root>` and the `repo_root` value becomes `<extension-resources-root>`. These records are not keys of `.push-down-manifest.json` and no code reads them.

### B2 — Privacy scanner

- Entry point `python -m scripts.privacy.check_private_data`, standard library only, in package `scripts/privacy/` (`rules.py`, `scan.py`, `sources.py`, `baseline.py`, `check_private_data.py`, and empty `__init__.py` markers in `scripts/` and `scripts/privacy/`).
- Modes:
  - `--mode staged`: added lines of the staged diff and the staged path names.
  - `--mode range --base <sha> --head <sha>`: added lines of `base...head`, and the author email, committer email, and message of each commit in `base..head`.
  - `--mode tree`: every line and path of every tracked file.
- Content rules apply to added lines (staged, range) and to every line (tree). PRV002, PRV006, PRV007, and PRV011 also apply to commit messages in range mode. Path rules (PRV008, PRV009) apply to path names in every mode: the staged path names in staged mode, the paths of the range's changes in range mode, and every tracked path in tree mode.
- A blob with a NUL byte in its first 8192 bytes is skipped for content rules; path rules still apply.
- Rules (IDs fixed for the plan and tests):

| ID | Rule | Scope and exclusions |
|---|---|---|
| PRV001 | user-profile path | Windows drive form, MSYS form (`/c/` and `/mnt/c/`), macOS `/Users/`, and Linux `/home/` followed by a name segment. The name class excludes `\|`, backtick, `[`, `<`, `$`, and `%`, so regex text and `<user>`, `$USER`, and `%USERNAME%` forms never match. Allowed names (case-insensitive exact): `user`, `username`, `runner`, `example`, `public`, `default`, `...`. One finding per line. |
| PRV002 | email outside allow-list | Allowed: any address at `users.noreply.github.com`; `noreply@github.com`; `noreply@anthropic.com`; any address at `example.com`, `example.org`, `example.net`, or a `.invalid`, `.test`, or `.example` domain; the third-party maintainer address that `package-lock.json` already holds, allowed only in `package-lock.json`. |
| PRV003 | card number | 13 to 19 digits with optional single space or hyphen separators, not preceded by `.`, a digit, or a letter, not followed by a digit or a letter, first digit 2 to 6, Luhn-valid. |
| PRV004 | bank routing number | exactly 9 digits with letter and digit boundaries, not preceded by `.`, prefix in 00-12, 21-32, 61-72, or 80, ABA weighted checksum (3, 7, 1) divisible by 10. |
| PRV005 | social-security-number form | `\d{3}-\d{2}-\d{4}` with boundaries, excluding area 000, 666, and 900-999, group 00, and serial 0000. |
| PRV006 | session link | the Claude Code session URL form (`claude\.ai/code/session_` followed by `[A-Za-z0-9]+`); an identifier must follow, so prose and regex text that name the prefix do not match. |
| PRV007 | secret | GitHub token prefixes, fine-grained GitHub tokens, AWS access key IDs, Slack tokens, Anthropic API keys, and private-key headers; the source writes the header dashes as `-{5}` so the rule text never matches itself. |
| PRV008 | forbidden generated file | path rule: `.coverage`, `.coverage.*`, `*.log`, `.env`, `.env.*`, `settings.local.json`, `*.sqlite`, `*.db`. |
| PRV009 | financial data file | path rule: `.qif`, `.qfx`, `.ofx`, `.qdx`, `.qbo`, `.csv`, `.xls`, `.xlsx`, `.xlsm` (case-insensitive) outside `tests/fixtures/synthetic/`. |
| PRV010 | author line | path under `.dev/`, a line that starts with the author field marker whose value is not exactly `repository owner`. |
| PRV011 | owner pattern | each owner pattern as a case-insensitive literal (`re.escape`); a match whose span lies wholly inside one occurrence of a committed public token on the same line is suppressed. The public tokens are held in the committed allow-list of `scripts/privacy/rules.py` and are configuration, not owner patterns: the owner's public GitHub handle, matched as a whole token wherever it appears (not preceded or followed by a letter, digit, underscore, or hyphen; a following slash, dot, space, line end, or other punctuation is allowed), which covers its `github.com/<handle>/` and `<handle>/quicken_helper` forms, the handle followed by another repository name, the bare handle at line end, and the handle followed by a dot; the npm scope in `.mcp.json` line 5; and the extension identifier in the `repo_root` path form of the push-down records. A match that only partly overlaps a token occurrence, or that lies inside the handle embedded in a longer identifier, is not suppressed. |
| PRV012 | commit identity | range mode only: an author or committer email that is not an address at `users.noreply.github.com` and not `noreply@github.com`. |

### B3 — Output and exit codes

- One line per finding: `<path>:<line>:<column>: <RULE_ID> <rule-name> [masked, <n> chars]`. Commit findings: `commit <sha12>: <RULE_ID> <rule-name> (author|committer|message) [masked, <n> chars]`. Path findings report the path and line `0`. No part of a matched value is printed.
- A summary line with one count field per rule (`PRV001=<n>` to `PRV012=<n>`, counting unbaselined findings), the number of baselined hits (`baselined=<k>`), the number of stale baseline entries (`stale=<s>`), and either `owner patterns: <n> loaded from <environment|local file>` or `owner patterns: not supplied; generic rules only`. The not-supplied form is also written to stderr as a warning and is not a failure.
- Exit `0`: no unbaselined finding and no stale baseline entry. Exit `1`: at least one unbaselined finding or stale baseline entry. Exit `2`: usage or environment error (unknown mode, missing `--base` or `--head` in range mode, `git` not found, a failing git command, an unreadable or invalid baseline, a baseline entry whose path is not a key of `.push-down-manifest.json`, a baseline entry for PRV012).

### B4 — Owner-specific deny patterns

- Sources, in order: the environment variable `PRIVACY_DENY_PATTERNS`, then the git-ignored local file `.privacy-deny-patterns` at the repository root. Format of both: one literal per line; blank lines and lines starting with `#` are ignored.
- In CI the variable is filled from the repository secret `PRIVACY_DENY_PATTERNS`. When the secret is absent (including fork and Dependabot pull requests) the job runs the generic rules, prints the not-supplied line, and does not fail for that reason.
- `.gitignore` gains `/.privacy-deny-patterns` and `/.claude/settings.local.json`.
- No committed file holds an owner pattern.

### B5 — Baseline

- `config/privacy-baseline.json` holds `schema_version` and `entries`. Each entry holds `path`, `line`, `rule`, `line_sha256` (lowercase hex SHA-256 of the line text without its terminator), and `action` (`fix in the source repository of the push-down`). No entry holds a matched value.
- Matching is on `(path, rule, line_sha256)`; `line` is informative, so an entry whose `line` differs from the finding's line still suppresses the finding when path, rule, and line hash match.
- In tree mode, an entry that matches no finding is stale and is reported; this includes an entry whose line hash no longer matches the line. Staged and range modes scan changed lines only and do not report stale entries. A PRV011 entry is judged for staleness only when owner patterns are loaded, because without patterns no PRV011 finding can match it.
- An entry whose `path` is not a key of `.push-down-manifest.json` is an error. A PRV011 entry is accepted only under that same limit: its `path` must be a key of `.push-down-manifest.json`, with the same stored fields as other entries (never the value); a PRV011 entry for any other path is rejected when the baseline loads. PRV012 findings are never baselined. (Amended 2026-12-03 by orchestrator decision; see the deviation record under `evidence/other/`.)
- Initial entries: PRV001 and PRV011 for `.claude/settings.json` line 80 and for `.claude/skills/cleanup-merged-worktrees/SKILL.md` lines 524 and 534 (six entries). The entries are removed when the push-down source is fixed (follow-up F2).

### B6 — CI job `Privacy scan`

- Job `privacy-scan`, name `Privacy scan`, on `ubuntu-latest` with `timeout-minutes: 10`, placed after `desktop-package-smoke` in `.github/workflows/ci.yml`. No Poetry install.
- Steps: checkout (`persist-credentials: false`, `fetch-depth: 0`) and setup-python 3.13, both pinned to the SHAs already used in `ci.yml`; `git check-ignore -q .privacy-deny-patterns`; on `pull_request` only, range mode over `github.event.pull_request.base.sha` and `github.event.pull_request.head.sha`; tree mode on every event. Every expression reaches the shell through `env:` and is quoted.
- `full-run-marker` and `ci-required-gate` each list `privacy-scan` in `needs:`.
- `CLAUDE.md` `## Trunk and CI` and `docs/developer-tooling.md` change the stated check count from seven to eight, list `Privacy scan`, describe the job, and change the `CI full run` job count from five to six.

### B7 — Local hook

- `.pre-commit-config.yaml` gains a `repo: local` hook: `id: privacy-scan`, `language: python`, `entry: python -m scripts.privacy.check_private_data --mode staged`, `pass_filenames: false`, `always_run: true`. It is active after the existing `poetry run pre-commit install`; nothing installs it automatically, and no `.githooks/` directory is created.

### B8 — Carry-over notes from issue 58

- `tests/controllers/test_transfer_guard.py` gains the parameter `("[ ]", True)` with a comment that a whitespace-only account name is treated as a transfer.
- `desktop/renderer/merge/rowFormat.ts` writes `Skipped 1 transfer transaction (left unchanged).` for a count of 1 and keeps the plural form for other counts; its doc comment states both forms. This changes the wording that issue 58 spec B3 stated for a count of 1.
- In `tests/sidecar/test_sidecar_context.py`, `case_apply_splits` leaves the shared parameter list, and a dedicated test patches `apply_excel_splits` with a recorder that returns the integer `3`.

## Inputs / Outputs

- Inputs: command-line flags (B2, B3); the environment variable `PRIVACY_DENY_PATTERNS`; the local file `.privacy-deny-patterns`; `config/privacy-baseline.json`; `.push-down-manifest.json`; git output for tracked paths, blobs, diffs, and commit metadata.
- Outputs: finding lines and a summary line on stdout, the not-supplied warning on stderr, and the exit code. No file is written.
- Config keys and defaults: `--baseline config/privacy-baseline.json`; `--owner-patterns-file .privacy-deny-patterns`.
- Versioning or backward-compatibility constraints: baseline `schema_version` is `1`. The sidecar protocol is unchanged.

## API / CLI Surface

- `scripts/privacy/rules.py`: `Finding` frozen dataclass (path, line, column, rule id, rule name, match length); one function per rule from `(path, line_number, text)` to findings; Luhn and ABA checksum functions; allow-lists; masking (rules PRV001 to PRV010).
- `scripts/privacy/scan.py`: rules PRV011 (owner-pattern matching with span suppression) and PRV012, and the functions that apply all rules to a line, a path, a blob, or a commit message (split from `rules.py` by orchestrator decision to keep each module below 500 lines; no behavior change).
- `scripts/privacy/sources.py`: `RepositoryReader` Protocol; `GitRepositoryReader` built on an injected `runner: Callable[[Sequence[str]], str]`. Commands: `git ls-files -z`, blob reads, `git diff --cached -U0`, `git diff -U0 <base>...<head>`, and `git log --format=%H%x00%ae%x00%ce%x00%B%x1e <base>..<head>`. The default runner resolves `git` with `shutil.which` and calls `subprocess.run`, with the pre-authorized comment `# noqa: S603 - static analysis can't verify runtime validation`.
- `scripts/privacy/baseline.py`: load and validate the baseline, check entry paths against the manifest keys, match findings, report stale entries.
- `scripts/privacy/check_private_data.py`: `main(argv, environ, read_text, reader) -> int` with injectable collaborators; `argparse`; mode dispatch; owner-pattern loading; report rendering.
- Example (synthetic): `python -m scripts.privacy.check_private_data --mode tree` prints `docs/example.md:12:5: PRV001 user-profile-path [masked, 18 chars]` and a summary, and exits `1`.

## Data & State

- Data transformations and invariants: a matched value is never printed, logged, or stored; only its length is reported. The baseline stores hashes of whole lines, never values. The scanner holds no module-level mutable state.
- Caching or persistence details: none. The scanner writes no file.
- Migration or backfill requirements: none. History is not rewritten.

## Design Decisions

| ID | Decision | Reason |
|---|---|---|
| D1 | The scanner is a four-module standard-library package under `scripts/privacy/` with `check_private_data.py` as entry point. | The issue requires the standard library and names the entry point; a single file would cross the 500-line guidance tier and mix pure rules with I/O. A third-party scanner adds a dependency and has no owner-pattern secrecy model or author-line rule. |
| D2 | All git access goes through an injected `RepositoryReader` and an injected `runner`; `main` receives the environment mapping and a file-reading callable. | Unit tests then run without git, files, or the real environment. |
| D3 | CI supplies owner patterns through the repository secret `PRIVACY_DENY_PATTERNS`, not an Actions variable. | Variables are not masked and step `env:` values appear in public logs; secrets are masked. Settled by the orchestrator. |
| D4 | The local source is the git-ignored file `/.privacy-deny-patterns`. | Keeps the patterns out of every commit; the anchored ignore line is asserted by a unit test and proven by `git check-ignore` in CI. |
| D5 | An absent secret is reported and is not a failure. | The issue requires generic-rule operation without the patterns; secrets are absent on fork and Dependabot pull requests. Creating the secret is an owner-side settings step (follow-up F1). |
| D6 | Owner patterns are case-insensitive literals, not regular expressions. | Removes regex-denial-of-service risk; no need for regex syntax is stated. |
| D7 | Public-token suppression for PRV011 is span-based, not line-based, and the public handle is an allowed whole token wherever it appears. | The surname is a substring of the public handle and scope; a line holding an allowed token and a separate owner match must still fail. The handle is public by nature and occurs in many contexts, including push-down managed files that cannot be edited or baselined, so it is matched as a whole token rather than in fixed forms. Settled by the orchestrator after preflight. |
| D8 | Output reports rule, location, and match length only. | Actions does not mask partial values, and the logs are public. |
| D9 | The baseline accepts only push-down manifest paths, matches on a whole-line hash, reports stale entries in tree mode, accepts PRV011 only for push-down manifest paths, and refuses PRV012. | Push-down files cannot be edited here; these limits keep the baseline from becoming a general escape route. The hash discloses nothing new because the values are already public in those files. |
| D10 | Range mode covers `base..head` of the pull request only. | Limits the identity check to the pull request's own commits and leaves the existing history on `main` outside the check; history rewriting is out of scope. |
| D11 | A session link in a commit message is a PRV006 violation. | Commits in this repository no longer carry a session-link trailer; settled by the orchestrator. |
| D12 | Tree mode runs on every event, range mode on pull requests. | A stale baseline or a push-down refresh is caught before merge, not after. |
| D13 | The job runs on Linux with the standard library and no Poetry install, reusing the action SHAs already pinned in `ci.yml`. | The job stays fast and independent, and the pin check passes unchanged. |
| D14 | The local hook is a `repo: local` entry in `.pre-commit-config.yaml`, not `.githooks/` with `core.hooksPath`. | pre-commit refuses to install while `core.hooksPath` is set, which would disable the documented Black, Ruff, and Pyright hooks. Settled by the orchestrator. |
| D15 | Push-down managed files are not edited; their PRV001 hits go into the baseline. | Those files are maintained by the harness push-down; the fix belongs in the source repository (follow-up F2). |
| D16 | The push-down records under `artifacts/claude-customizations/` are sanitized here. | They are not manifest keys and no code reads them; future records will be blocked by the scanner until sanitized, which `docs/developer-tooling.md` states. |
| D17 | `scripts` joins `[tool.coverage.run] source`, `scripts/` and `scripts/privacy/` carry `__init__.py`, and `[tool.pytest.ini_options]` gains `pythonpath = ["."]`. | Coverage does not discover unimported files in namespace directories, and the CI coverage run uses the configured source; tests import `scripts.privacy` without relying on the editable install. |
| D18 | Test samples are assembled at run time and rule sources use text the strict classes do not match. | Test and source files must pass the CI tree scan. |
| D19 | The singular status line for a count of 1 supersedes the issue 58 B3 wording. | Carry-over review note from issue 58; both ternary branches stay covered. |
| D20 | The `CLAUDE.md` edit is limited to the check count, the job list, the job bullet, and the `CI full run` count. | Owner-authored issue #60 item 4 is the authority; no other policy text changes. |

## Out of Scope

- Rewriting git history.
- Editing pull request bodies on GitHub.
- The dependency-review job.
- Changes to push-down managed files, including `.claude/settings.json`, `.claude/skills/cleanup-merged-worktrees/SKILL.md`, and `.mcp.json`.
- Regular-expression owner patterns.

## Follow-ups

- F1: the owner creates the repository secret `PRIVACY_DENY_PATTERNS` (for example `gh secret set PRIVACY_DENY_PATTERNS` with the value entered at the prompt, or redirected from the local file), so that no value appears in a command line or log. This is an owner-side settings step and is not an acceptance criterion.
- F2: fix the PRV001 hits of `.claude/settings.json` and `.claude/skills/cleanup-merged-worktrees/SKILL.md` in the push-down source repository, then remove the baseline entries after the next push-down.
- Open question Q1: owner patterns are applied to content and commit messages; whether PRV011 should also apply to tracked path names, with the path masked in the output, is not decided by the research.

## Constraints & Risks

- False positives on the public GitHub handle and the tooling's package scope are handled by exact public-token forms and span suppression (D7).
- The scanner's own tests need sample values; they are synthetic and built at run time (D18).
- Push-down managed files cannot be edited here; the baseline limits in D9 apply.
- Evidence written during this feature can itself contain absolute paths, session links, or owner patterns; scratch locations are recorded as `SCRATCH`, and evidence reports owner-pattern results as counts only.
- An agent commit with a non-noreply email or a session-link trailer fails only in CI; the orchestrator checks the commit metadata of the branch before pushing.
- The Windows test job runs the scanner tests; repository paths are handled as POSIX strings from git output, never through `os.path`.
- Design target: each new `scripts/privacy/` module stays under 500 logical lines; the hard limit is 800.

## Implementation Strategy

- Implementation scope: production files `scripts/privacy/rules.py`, `scripts/privacy/scan.py`, `scripts/privacy/sources.py`, `scripts/privacy/baseline.py`, `scripts/privacy/check_private_data.py` (new) and `desktop/renderer/merge/rowFormat.ts` (changed); package markers `scripts/__init__.py` and `scripts/privacy/__init__.py`; configuration `pyproject.toml`, `.gitignore`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `config/privacy-baseline.json`; documents `CLAUDE.md`, `docs/developer-tooling.md`; tree fixes listed in B1.
- New tests: `tests/scripts/privacy/test_privacy_rules.py`, `tests/scripts/privacy/test_privacy_scan.py`, `tests/scripts/privacy/test_privacy_sources.py`, `tests/scripts/privacy/test_privacy_baseline.py`, `tests/scripts/privacy/test_privacy_cli.py`. Updated tests: `tests/controllers/test_transfer_guard.py`, `tests/sidecar/test_sidecar_context.py`, `tests/desktop/renderer/merge/rowFormat.test.ts`, `tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx`.
- Dependency changes: none. Hypothesis, already a dev dependency, may be used for property tests of the checksum functions.
- Logging/telemetry: none beyond the scanner's report lines.
- Rollout plan: no flag. The CI job is required from the merge of this feature. Suggested phases: P1 tree fixes and `.gitignore`; P2 rules; P3 sources and baseline; P4 CLI; P5 CI job, hook, documentation, and coverage configuration; P6 carry-over notes.

## Acceptance Criteria

Criteria marked **[CI]** depend on the pull-request CI run and are checked off only after that run, with the run recorded under `.dev/active/0060-privacy-guard/evidence/qa-gates/`. Test names below are the required test function names; parametrized cases may be added under them.

### Tree fixes

- [x] AC1. Line 4 of each file listed in B1 reads exactly `- Author: repository owner` (stated here inside code formatting), and a Grep of `.dev/` for author lines whose value is not `repository owner` returns no match.
- [x] AC2. Neither `pr-body` evidence file listed in B1 contains a session link, and each keeps its generator line (file check).
- [x] AC3. Line 486 of `.dev/active/0046-desktop-electron-shell/policy-audit.2026-12-03T09-52.md` holds `<owner-pattern>` in place of the surname alternative and keeps the other alternatives (file check).
- [x] AC4. In both push-down records listed in B1, `destination_root` is `<destination-root>` and `repo_root` is `<extension-resources-root>`, and neither record contains a PRV001 match (file check and tree scan).

### Scanner rules

Each rule criterion names its positive, negative, and boundary tests in `tests/scripts/privacy/test_privacy_rules.py` (PRV001 to PRV010) or `tests/scripts/privacy/test_privacy_scan.py` (PRV011, PRV012, and the scan functions of AC17).

- [x] AC5. PRV001: `test_prv001_flags_user_profile_paths` (drive, MSYS, macOS, and Linux forms with a synthetic name), `test_prv001_ignores_placeholders_and_regex_text` (each allowed name, `<user>`, `$USER`, `%USERNAME%`, and a pattern followed by `|`, backtick, or `[`), and `test_prv001_boundaries` (double separators, mixed case, one finding for a line with two paths) pass.
- [x] AC6. PRV002: `test_prv002_flags_email_outside_allow_list`, `test_prv002_allows_listed_addresses` (each allow-list form, and the lock-file maintainer address in `package-lock.json`), and `test_prv002_boundaries` (the lock-file maintainer address in any other path is flagged; an address whose domain ends with an allowed domain name without a dot boundary, such as `notexample.com`, is flagged) pass.
- [x] AC7. PRV003: `test_prv003_flags_luhn_valid_card_numbers` (plain, space-separated, hyphen-separated, computed check digit), `test_prv003_ignores_invalid_numbers` (Luhn-invalid, first digit outside 2 to 6, preceded by `.`), and `test_prv003_boundaries` (12 and 20 digits not flagged, 13 and 19 digits flagged, adjacent letter or digit not flagged) pass.
- [x] AC8. PRV004: `test_prv004_flags_valid_routing_numbers` (computed check digit), `test_prv004_ignores_invalid_routing_numbers` (checksum off by one digit, prefix outside the allowed ranges, inside a hex string), and `test_prv004_boundaries` (8 and 10 digits not flagged, prefix range edges, including both ends `00` and `12` of the first range) pass.
- [x] AC9. PRV005: `test_prv005_flags_ssn_form`, `test_prv005_ignores_excluded_ranges` (area 000, 666, 900 to 999, group 00, serial 0000), and `test_prv005_boundaries` (area 899 flagged, adjacent digits not flagged) pass.
- [x] AC10. PRV006: `test_prv006_flags_session_link`, `test_prv006_ignores_prefix_without_identifier` (prose and regex text), and `test_prv006_boundaries` (identifier of one character flagged; link in a commit message flagged) pass.
- [x] AC11. PRV007: `test_prv007_flags_secret_forms` (each listed prefix and a private-key header, assembled at run time), `test_prv007_ignores_near_misses` (prefix with a too-short body, the rule source text), and `test_prv007_boundaries` (minimum body length flagged, one less not flagged) pass.
- [x] AC12. PRV008: `test_prv008_flags_forbidden_generated_files`, `test_prv008_ignores_similar_names` (`docs/coverage.md`, `.envrc`, `logbook.md`, `settings.json`), and `test_prv008_boundaries` (nested paths and `.coverage.<suffix>`) pass.
- [x] AC13. PRV009: `test_prv009_flags_financial_files_outside_fixtures`, `test_prv009_allows_synthetic_fixture_folder`, and `test_prv009_boundaries` (upper-case extensions flagged; a path that only resembles the fixture folder flagged) pass.
- [x] AC14. PRV010: `test_prv010_flags_author_line_under_dev`, `test_prv010_ignores_repository_owner_and_other_paths` (the exact allowed value; the same line outside `.dev/`), and `test_prv010_boundaries` (trailing whitespace, a different case of the allowed value, the marker not at line start) pass.
- [x] AC15. PRV011: `test_prv011_flags_owner_pattern_case_insensitive` (an owner pattern outside the handle is flagged), `test_prv011_suppresses_match_inside_public_token` (suppressed inside the handle followed by another repository name, the bare handle at line end, the handle followed by a dot, the `github.com/<handle>/` and `<handle>/quicken_helper` forms, the scope form, and the extension-identifier form), and `test_prv011_boundaries` (a match that only partly overlaps the handle is flagged; the handle embedded in a longer identifier is flagged; a line that holds an allowed public token and a separate owner match is flagged; regex metacharacters in a pattern are matched literally) pass, using synthetic patterns and a synthetic handle only.
- [x] AC16. PRV012: `test_prv012_flags_non_noreply_identity` (author only, committer only), `test_prv012_allows_noreply_identities`, and `test_prv012_boundaries` (upper-case noreply domain, a lookalike domain flagged) pass.
- [x] AC17. `test_binary_blob_skips_content_rules` passes: a blob with a NUL byte in its first 8192 bytes yields no content finding while path rules still apply, and a NUL byte after that offset does not skip it.

### Output, exit codes, and modes

- [x] AC18. `test_report_masks_matched_values` in `tests/scripts/privacy/test_privacy_cli.py` passes: for a finding of each content rule, no rendered line contains the sample value or any 4-character substring of it, and each line has the form stated in B3.
- [x] AC19. Tests in `tests/scripts/privacy/test_privacy_cli.py` show that `main` returns `0` with no unbaselined finding and no stale entry, `1` with an unbaselined finding, `1` with a stale entry, and `2` for each error listed in B3.
- [x] AC20. Tests in `tests/scripts/privacy/test_privacy_cli.py` show owner-pattern loading from the environment only, from the local file only, from both (environment first), and from neither, where the summary and stderr carry the not-supplied line and the exit code is unaffected; blank and `#` lines are ignored.
- [x] AC21. Tests in `tests/scripts/privacy/test_privacy_cli.py` with a fake `RepositoryReader` show that staged mode scans only added lines and staged paths, tree mode scans every tracked line and path, and range mode scans added lines, the paths of the range's changes (a path finding is asserted), commit messages, and commit identities.
- [x] AC22. Tests in `tests/scripts/privacy/test_privacy_sources.py` with a fake `runner` assert the exact git argument lists stated in the API section, including `<base>..<head>` for the commit log and `<base>...<head>` for the diff, so that range mode reads only the pull request's own commits, and parse NUL-separated and record-separated output.
- [x] AC23. A range-mode test in `tests/scripts/privacy/test_privacy_cli.py` returns `1` for a commit whose author email is not a noreply address and for a commit whose committer email is not a noreply address, and returns `0` when both are noreply addresses.
- [x] AC24. Tests in `tests/scripts/privacy/test_privacy_sources.py` cover the default runner with `subprocess.run` and `shutil.which` monkeypatched: success, a non-zero git exit, and `which` returning `None`; the CLI maps the last two to exit `2`. No real git process runs.
- [x] AC25. `scripts/privacy/` imports only standard-library modules and modules of `scripts.privacy` (Grep check of the import lines), and the only `noqa` comment in it is the pre-authorized S603 form.

### Baseline

- [x] AC26. `config/privacy-baseline.json` has `schema_version` `1` and one PRV001 entry and one PRV011 entry each for `.claude/settings.json` line 80 and `.claude/skills/cleanup-merged-worktrees/SKILL.md` lines 524 and 534, each with `path`, `line`, `rule`, `line_sha256`, and `action`, and no entry holds any part of a matched value (file check).
- [x] AC27. Tests in `tests/scripts/privacy/test_privacy_baseline.py` show that a matching entry suppresses its finding, also when the entry's `line` differs from the finding's line; that an entry whose line hash no longer matches the line is reported as stale and the finding is reported as unbaselined; that an entry matching no finding is reported as stale; and that a non-manifest path, malformed JSON, a missing field, a PRV011 entry for a path that is not a push-down manifest key, and a PRV012 entry each raise the error that the CLI maps to exit `2`; and that a PRV011 entry for a push-down manifest path is accepted and suppresses its finding, and is reported as stale when its line hash no longer matches.

### Owner patterns and local file

- [x] AC28. `.gitignore` contains the anchored line `/.privacy-deny-patterns`, asserted by `test_gitignore_ignores_local_pattern_file` in `tests/scripts/privacy/test_privacy_cli.py`, which reads the committed `.gitignore` text and runs no git; `.gitignore` also contains `/.claude/settings.local.json`.
- [x] AC29. No repository-owned committed file contains an owner pattern: a local tree-mode run with `.privacy-deny-patterns` supplied reports `owner patterns: <n> loaded from local file`, exit `0`, and no unbaselined PRV011 finding without any edit to the files that hold the public handle (PRV011 hits are allowed only on the baselined lines of push-down managed files, per B5), recorded under `.dev/active/0060-privacy-guard/evidence/qa-gates/` with counts only and no pattern text; and no committed file, test, or document of this feature contains pattern text.

### Full-tree scan

- [x] AC30. `python -m scripts.privacy.check_private_data --mode tree` exits `0` on the branch head, with the baseline entries of AC26 as the only baselined hits, recorded under `.dev/active/0060-privacy-guard/evidence/qa-gates/`; the scanner's own source and test files produce no finding.

### CI job and documentation

- [x] AC31. `.github/workflows/ci.yml` contains job `privacy-scan` named `Privacy scan` with the steps and conditions stated in B6, and `privacy-scan` appears in the `needs:` lists of both `full-run-marker` and `ci-required-gate` (file check).
- [ ] AC32. **[CI]** Every `uses:` reference in `.github/workflows/` is pinned to a 40-character commit SHA, and the `Workflow lint` check passes on the pull-request run.
- [ ] AC33. **[CI]** The `Privacy scan` job succeeds on the pull-request run, and its log shows that the range step and the tree step both ran and that `git check-ignore` succeeded.
- [ ] AC34. **[CI]** Every check of the `CI` workflow, including `CI full run` and `CI Required Gate`, succeeds on the pull-request head, and the run lists eight checks.
- [x] AC35. `CLAUDE.md` `## Trunk and CI` states eight checks with `Privacy scan` in the list, has a bullet describing the job, and states six jobs for `CI full run`; `docs/developer-tooling.md` states the same counts, has a `Privacy scan` table row, and has a `## Privacy Scan` section covering rules, modes, the local file, secret setup without a value in any command, baseline policy, and sanitizing of push-down records; no other `CLAUDE.md` text changes (file check and branch diff).
- [x] AC36. `.pre-commit-config.yaml` contains the `privacy-scan` hook stated in B7, `docs/developer-tooling.md` `## Pre-commit Hooks` lists it, and no `.githooks/` directory exists (file check).

### Carry-over notes from issue 58

- [x] AC37. `tests/controllers/test_transfer_guard.py` includes the `("[ ]", True)` case with its comment, and the test passes.
- [x] AC38. `tests/desktop/renderer/merge/rowFormat.test.ts` expects `Skipped 1 transfer transaction (left unchanged).` for a count of 1 and the plural form for a count of 2, `tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx` expects the singular form, and both pass.
- [x] AC39. In `tests/sidecar/test_sidecar_context.py`, `case_apply_splits` is not in the shared parameter list, and a dedicated test that patches `apply_excel_splits` with a recorder returning `3` asserts the recorded call `(MATCH, {"clear_top_category": True})` and the value `3`, and passes.

### Quality gates

- [x] AC40. Every new or modified production file reaches at least 85% line and 75% branch coverage in the final-QA coverage run: each `scripts/privacy/` module measured with `--cov=scripts.privacy --cov-branch`, and `desktop/renderer/merge/rowFormat.ts` at its Phase 0 baseline of 100% line and branch in `run-test-suite.sh jest --coverage`; changed lines lose no coverage.
- [x] AC41. `pyproject.toml` lists `scripts` in `[tool.coverage.run] source` and `pythonpath = ["."]` in `[tool.pytest.ini_options]`, `scripts/__init__.py` and `scripts/privacy/__init__.py` exist, and neither `pyproject.toml` nor `jest.config.cjs` gains an `omit`, `exclude`, or ignore entry for a production path (file check).
- [x] AC42. Every new or modified production, test, and script file ends at 800 logical lines or fewer, and `config/file-size-baseline.json` gains no entry (file check).
- [x] AC43. New and changed tests are deterministic: they create no temporary files, run no real git or other process, make no network calls, read no real environment variable or local pattern file, perform no waits, and assemble every sample value at run time (review check of the test diff and AC30).
- [x] AC44. Every Python test file basename under `tests/` is unique (Glob check of `tests/**/test_*.py`).
- [x] AC45. The local toolchain passes in one clean pass: `poetry run black --check .`, `poetry run ruff check --no-fix`, `poetry run pyright` with 0 errors, the Python test suite, and the TypeScript stages `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run lint:arch`, and the Jest suite.
- [ ] AC46. **[CI]** The `quality-checks7 / Code Quality & Tests (3.13)` job, including `Enforce Python coverage thresholds` with `scripts` in the measured source, succeeds on the pull-request run.
- [x] AC47. `test_summary_reports_rule_counts_baselined_and_stale` in `tests/scripts/privacy/test_privacy_cli.py` passes: for known findings, baselined hits, and stale entries, the rendered summary holds the exact `PRV001=<n>` to `PRV012=<n>` fields, `baselined=<k>`, and `stale=<s>` stated in B3.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [ ] Tests updated/added (unit/integration as applicable)
- [ ] Edge cases and error handling covered by tests
- [ ] Docs updated (`CLAUDE.md`, `docs/developer-tooling.md`)
- [ ] Telemetry/logging added or updated (not applicable)
- [ ] Toolchain pass completed (format → lint → type-check → test)

## Seeded Test Conditions (from potential)

- [ ] Each rule: positive, negative, and boundary samples built at run time (AC5 to AC16).
- [ ] Allow-list forms and placeholder paths (AC5, AC6, AC15).
- [ ] Commit-range mode against an injected git reader double (AC21 to AC23).
- [ ] Workflow lint on the new job (AC32).
