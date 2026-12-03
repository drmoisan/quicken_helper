# privacy-guard (Issue #60)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0060-privacy-guard/ (Issue #60)

- Issue: #60
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/60
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The repository is public. The owner's rule is that no personal data is ever committed and that every example is synthetic. A read-only audit on 2026-12-03 found no financial data, family details, credentials, or order data on any ref, but it found identity data in tracked files on `main`: author lines stamped with a personal name by a template tool, absolute host paths that contain a host user name, and session links in evidence files. Nothing mechanical prevents a recurrence, and the next epic handles household and purchase data.

## Proposed Behavior

1. Tree fixes on `main` for files this repository owns:
   - Replace the stamped `- Author:` value with `repository owner` in the `.dev/active/*/issue.md` and `.dev/potential/promoted/*.md` files that carry a personal name.
   - Remove session links from the committed pull-request-body evidence files.
   - Rewrite the committed privacy-check pattern in the issue 46 policy audit so it does not contain a surname.
2. A privacy scanner, `scripts/privacy/check_private_data.py`, standard library only, with unit tests. Modes: staged diff, commit range (added lines, commit author and committer email, commit messages), and full tree. Generic rules are committed: absolute user-profile paths (Windows, MSYS, macOS, Linux) with placeholder forms allowed; email addresses outside an allow-list; card numbers with a Luhn check; bank routing numbers with a checksum; social-security-number form; session links; secret prefixes and private-key headers; forbidden generated files (coverage databases, logs, local settings, environment files); financial data files outside a synthetic fixtures folder; `- Author:` lines under `.dev/` other than `repository owner`.
3. Owner-specific deny patterns (personal name, host user name) are never committed. The scanner reads them from an environment variable in CI (a repository Actions variable) and from an untracked local file; a test asserts the local file is ignored by git.
4. A CI job `Privacy scan` in workflow `CI`, required by `CI full run` and `CI Required Gate`: commit-range mode on pull requests, full-tree mode on pushes to `main`.
5. Local enforcement: a pre-commit hook under `.githooks/` and documentation of `git config core.hooksPath .githooks`.
6. Files maintained by the harness push-down are scanned and reported, but a hit there is recorded as a baseline entry with the instruction to fix the source repository, because those files are not edited by hand here.
7. Carry-over review notes from issue 58: a test for a category of `[ ]`, the singular form of the skipped-transfer status line, and the test double in `tests/sidecar/test_sidecar_context.py` that returns a list where an integer is now returned.

Out of scope: rewriting git history; editing pull request bodies on GitHub (done separately by the orchestrator); changes to push-down managed files; the dependency-review job.

## Acceptance Criteria (early draft)

- [ ] No tracked file owned by this repository contains a personal name in an `Author` line, a session link, or a surname inside a pattern.
- [ ] The scanner reports each rule's violations with file, line, and rule name, without echoing the matched sensitive value in full.
- [ ] The scanner passes on the full tree of the branch, with push-down managed hits listed in a committed baseline that contains no sensitive value.
- [ ] Owner-specific patterns are read only from the environment or an untracked file; no committed file contains them.
- [ ] The `Privacy scan` job runs on pull requests and on `main`, is pinned and linted like the other jobs, and is required by the gate.
- [ ] A commit whose author or committer email is not a noreply address fails the commit-range mode.
- [ ] Per-file coverage of the scanner is at least 85% line and 75% branch; tests use no temporary files.

## Constraints & Risks

- False positives on the public GitHub handle and the tooling's package scope must be handled by exact allow-list forms.
- The scanner's own tests need sample values; they must be synthetic and must not trip the scanner on its own test files (the tests build samples at run time).
- Push-down managed files cannot be edited here; the baseline must not become a general escape route.
- The Actions variable must be created by the owner or by `gh variable set`; when it is absent the job runs the generic rules and reports that the owner patterns were not supplied.

## Test Conditions to Consider

- [ ] Each rule: positive, negative, and boundary samples built at run time.
- [ ] Allow-list forms and placeholder paths.
- [ ] Commit-range mode against an injected git reader double.
- [ ] Workflow lint on the new job.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/privacy-guard/` folder from the template
