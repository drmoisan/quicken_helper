# `privacy-guard` — User Story

- Issue: #60
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-03
- Spec: `.dev/active/0060-privacy-guard/spec.md`

## Story Statement

- As the repository owner, I want every commit and every tracked file checked mechanically for personal data before it reaches `main`, so that the public repository never exposes my identity, my host details, or household and financial data.
- As an agent or contributor committing to this repository, I want a local check and a required CI check that name the rule and location of a problem without repeating the sensitive value, so that I can fix the problem before review and the report itself discloses nothing.
- As a reviewer, I want push-down managed exceptions recorded in a value-free baseline that reports stale entries, so that the exceptions stay visible and cannot grow into a general escape route.

## Problem / Why

The repository is public. The owner's rule is that no personal data is ever committed and that every example is synthetic. A read-only audit on 2026-12-03 found no financial data, family details, credentials, or order data on any ref, but it found identity data in tracked files on `main`: author lines stamped with a personal name by a template tool, absolute host paths that contain a host user name, and session links in evidence files. Nothing mechanical prevents a recurrence, and the next epic handles household and purchase data.

## Personas & Scenarios

- Persona: Repository owner
  - Maintains a public personal-finance tool and directs agent-driven development.
  - Cares that no personal name, host user name, email address, or financial record is published.
  - Constraint: owner-specific patterns cannot be committed, because committing them would publish them.
  - Goal: a guard that runs without manual effort on every pull request and on `main`.
  - Frustration: earlier exposures came from tools that stamped values automatically, not from deliberate edits.
- Persona: Committing agent or contributor
  - Produces commits, evidence files, and documents, often from templates and generated records.
  - Cares about a clear, fast signal that names the file, line, and rule.
  - Constraint: cannot see the owner patterns and must not need them to run the generic rules.
- Persona: Reviewer
  - Checks feature branches against repository policy.
  - Cares that exceptions are narrow, justified, and verifiable without seeing the values.

- Scenario: A generated record carries a host path
  - An agent runs a push-down that writes a new record under `artifacts/claude-customizations/` with an absolute host path.
  - On `git commit`, the pre-commit hook runs the scanner in staged mode and reports `PRV001 user-profile-path [masked, <n> chars]` with the file, line, and column.
  - The agent replaces the root values with placeholders, as `docs/developer-tooling.md` directs, and the commit succeeds.
- Scenario: A pull request carries a commit with a personal email
  - A contributor opens a pull request whose commit uses a non-noreply author email.
  - The `Privacy scan` job runs range mode over the pull request's own commits and reports `PRV012` for that commit, naming the field but not the address.
  - `CI Required Gate` fails; the contributor rewrites the branch commit with a noreply address and pushes again.
- Scenario: The owner patterns are not configured
  - A Dependabot pull request runs without access to the repository secret.
  - The job runs the generic rules, prints `owner patterns: not supplied; generic rules only`, and passes when no generic rule finds anything.
- Scenario: A push-down refresh moves a baselined line
  - A push-down changes `.claude/settings.json`, so the baselined line hash no longer matches.
  - The tree scan reports the entry as stale and the finding as unbaselined; the reviewer sees the change and the baseline is updated in the same pull request.

## Acceptance Criteria

- [x] No repository-owned tracked file contains a personal name in an author line, a session link, a surname inside a pattern, or an absolute host path; the files listed in spec B1 are fixed.
- [x] The scanner reports each violation with file, line, column (or commit and field), and rule, and never prints any part of the matched value.
- [x] The scanner exits `0` on a clean scan, `1` on a finding or stale baseline entry, and `2` on a usage or environment error.
- [x] Each scanner rule PRV001 to PRV012 has passing positive, negative, and boundary tests built from synthetic samples assembled at run time.
- [x] Owner patterns are read only from the `PRIVACY_DENY_PATTERNS` environment variable (filled from the repository secret in CI) or the git-ignored `.privacy-deny-patterns` file; no committed file contains them; an absent value is reported and does not fail the scan.
- [x] Push-down managed hits are listed in `config/privacy-baseline.json` with path, line, rule, and line hash only; a stale entry, including one whose line hash no longer matches, is reported.
- [x] The full-tree scan passes on the branch head.
- [x] Commit-range mode checks only the pull request's own commits and fails on a non-noreply author or committer email and on a session link in a commit message.
- [x] The `Privacy scan` job runs on pull requests and on `main`, is pinned and passes `Workflow lint`, and is required by `CI full run` and `CI Required Gate`; `CLAUDE.md` and `docs/developer-tooling.md` state the updated check count. **[CI]** for the run results.
- [x] The local hook runs through `.pre-commit-config.yaml` after the documented `pre-commit install`; nothing installs it automatically.
- [x] The issue 58 carry-over notes are delivered: the `[ ]` transfer-guard case, the singular skipped-transfer status line, and the integer-returning recorder test.
- [x] Every new or modified production file meets 85% line and 75% branch coverage with `scripts/` measured and no production file excluded; tests are deterministic and use no temporary files, real git, or network.

## Non-Goals

- Rewriting git history.
- Editing pull request bodies on GitHub.
- The dependency-review job.
- Editing push-down managed files; their fixes belong in the push-down source repository.
- Creating the `PRIVACY_DENY_PATTERNS` secret, which is an owner-side settings step recorded as a follow-up in the spec.
