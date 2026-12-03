# Code Review: Privacy Guard (#60)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0060-privacy-guard`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 60.
**Base Branch:** `origin/main` (merge base `d1f313a105f2b440cdf5f88228e06d4d87b31823`)
**Head Branch:** `feature/privacy-guard-60` (reviewed head `97875a4b96a5bf557bc39533ba398defaeb8a92d`; pull request 61, open)
**Review Type:** Initial review of the full branch diff

---

## Executive Summary

The review covers the full diff `d1f313a..97875a4` (108 paths: 7 new production files under `scripts/`, 1 modified TypeScript production file, 5 new and 4 modified test files, `ci.yml`, `.pre-commit-config.yaml`, `pyproject.toml`, `.gitignore`, `config/privacy-baseline.json`, `CLAUDE.md`, `docs/developer-tooling.md`, two push-down records, nine tree-fix documents, and the feature-folder documents and evidence). All eight checks of workflow `CI` passed on pull request 61 at the reviewed head (run 47153136369, reviewer read of job and step conclusions).

**What changed:**
- Tree fixes: six author lines set to `repository owner`; two session-link lines removed (generator lines kept); one pattern alternative replaced by `<owner-pattern>`; `destination_root` and `repo_root` of two push-down records replaced by placeholders.
- Scanner: `scripts/privacy/` with rules PRV001 to PRV010 and allow-lists (`rules.py`), PRV011, PRV012, and the scan functions (`scan.py`), git access through an injected runner (`sources.py`), the push-down-only baseline (`baseline.py`), and the CLI (`check_private_data.py`).
- Enforcement: CI job `Privacy scan` (range mode on pull requests, tree mode on every event) required by `CI full run` and `CI Required Gate`; `repo: local` pre-commit hook in staged mode; `.gitignore` entries for the local pattern file and local settings.
- Carry-overs from issue 58: `[ ]` transfer-guard case, singular skipped-transfer status line, integer-returning recorder test.

**Rule correctness (reviewed in detail):**
- PRV001: four path forms; the name class excludes `|`, backtick, `[`, `<`, `$`, `%`, so placeholders and regex text do not match; the allowed-name check strips trailing dots (sentence end) and compares case-insensitively; one finding per line at the left-most disallowed match across all forms. A synthetic 8.3 short-name form is flagged (probe).
- PRV002: the domain allow-list requires equality or a dot boundary (`domain.endswith("." + d)`), so a lookalike domain without the dot is flagged; the lock-file maintainer address is stored as a SHA-256 and accepted only when `path == "package-lock.json"`.
- PRV003: `[2-6](?:[ -]?[0-9]){12,18}` with letter, digit, and `.` boundaries, then Luhn on the digits with separators removed. Backtracking can match the first 13-19 digits of a longer separated run only when that prefix is Luhn-valid; this errs toward reporting.
- PRV004 and PRV005: prefix ranges 00-12, 21-32, 61-72, 80 and the 3-7-1 checksum; SSN area 000, 666, 9xx, group 00, serial 0000 excluded.
- PRV006 and PRV007: an identifier must follow the session prefix; the key-header dashes are written as `-{5}`.
- PRV010: exact marker at line start under `.dev/`; value compared after `rstrip()`.
- PRV011: handle matched with a guard on both sides; suppression requires the match span to lie wholly inside one public-token span; partial overlap and an embedded handle are flagged.
- PRV012: author and committer checked independently; lookalike noreply domains are flagged because the check is a suffix match on `@users.noreply.github.com` or exact `noreply@github.com`.
- Masking: `Finding` has no value field; the renderer prints path, line, column, rule, and length only; stale entries are printed without their hash; error messages carry no file content or git output; owner patterns are reported by count and source.

**Top 3 risks:**
1. Staged and range modes skip file sections whose diff header git quotes or writes with a non-default prefix (Low L1, L2). The CI tree step still scans every tracked file in full, so CI enforcement is not affected; the local pre-commit hook is.
2. Public tokens other than the handle are suppressed without a trailing guard (Low L3).
3. PRV011 is not enforced in CI until the repository secret exists (Info I8, follow-up F1).

**PR readiness recommendation:** **Ready** — commit the AC check-off and the CI evidence, then confirm the run on the final head at S9. The Low notes are follow-up candidates and do not block.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Warning | `tests/scripts/privacy/test_privacy_cli.py` | whole file | 729 logical lines, in the 700-line advisory tier (hard limit 800). | Consider splitting by concern (exit codes and errors; owner-pattern loading; modes; baseline and stale scope) when the file next grows. | File Size Limit, advisory tier; non-blocking. | Reviewer logical line count |
| Low | `scripts/privacy/sources.py` | `_header_path`, `parse_diff` | A diff header whose path git quotes (`core.quotePath`, non-ASCII or control characters: `+++ "b/..."`) is not recognised, so the whole file section is dropped: neither path rules nor content rules run on that file in staged or range mode. Confirmed with a synthetic diff (`parse_diff` returns an empty list). The docstring records the quoting limitation but not that the section is dropped. | Run the diff commands with `-c core.quotePath=false` (or `-z` parsing), and fail closed (exit 2) on a file section whose path cannot be parsed instead of skipping it. | The CI tree step uses `git ls-files -z` and reads every blob, so CI still catches content and paths; the pre-commit hook does not. | `scripts/privacy/sources.py:142-199`; reviewer probe `SCRATCH/issue-60/probe.py` |
| Low | `scripts/privacy/sources.py` | `staged_changes`, `range_changes` | The diff commands do not pin output options. A local `diff.mnemonicPrefix` (`c/` and `i/` prefixes), `diff.noprefix`, `color.diff=always`, or `diff.external` setting makes `parse_diff` find no path, so the staged hook scans nothing and exits 0. Confirmed with a synthetic mnemonic-prefix diff. | Add `--no-color --no-ext-diff --src-prefix=a/ --dst-prefix=b/` to both diff commands and update the AC22 argument-list tests. | CI runs without user configuration and the tree step backstops it; the local hook is the affected layer. | `scripts/privacy/sources.py:261-279`; reviewer probe |
| Low | `scripts/privacy/scan.py` | `_public_spans` | The npm scope and extension identifier tokens are matched anywhere, without the trailing guard the handle has. An owner pattern inside a token occurrence that is followed by further letters, digits, or a hyphen (form `user@<scope-name>-host`) is suppressed. An e-mail form is still caught by PRV002, and a profile path by PRV001. Conforms to spec B2 ("one occurrence of a committed public token"). | Apply `_HANDLE_GUARD_AFTER` to every public token (the `.mcp.json` form is followed by `/` and the record form by `-`; a guard that allows `/`, `.`, and the version suffix keeps both); add a boundary test. | Narrows the suppression to the forms the spec names. | `scripts/privacy/scan.py:43-66`; reviewer probe with a synthetic token (0 findings for the suffixed form) |
| Info | `scripts/privacy/sources.py` | `parse_diff` | Added lines of a CRLF file keep the trailing CR in range and staged modes, while tree mode strips it, so a baseline line hash does not match the same line in a diff. Effect: a reported finding (fail closed), not a hidden one. | Strip one trailing CR from added lines, as `split_lines` does. | Consistent hashing across modes. | Reviewer probe (range keeps CR, tree strips it) |
| Info | `scripts/privacy/rules.py` | `_SESSION_LINK`, `_SECRETS` | PRV006 is case-sensitive; PRV007 covers `AKIA` long-term keys and not `ASIA` temporary keys. Both match the spec text. | Optional: add `re.IGNORECASE` to PRV006 and `ASIA` to the AWS form. | Wider coverage at low false-positive cost. | Reviewer probe (0 findings for each) |
| Info | `scripts/privacy/check_private_data.py` | `render_finding` | The match length is printed for PRV011 findings, which discloses the length of an owner pattern in public logs. Accepted by spec D8. | None. | Recorded for awareness. | Spec B3, D8 |
| Info | `scripts/privacy/sources.py` | `parse_log` | A commit message that contains the record separator `\x1e` splits a record into fewer than four fields; the resulting `ValueError` is not mapped, so the CLI exits 1 with a traceback instead of 2. The traceback carries no message text. | Optional: use `%x00%x00` framing or map a parse failure to `SourceError`. | Fails closed; exit-code contract only. | `scripts/privacy/sources.py:213-218` |
| Info | `config/privacy-baseline.json`, `.push-down-manifest.json` | baseline policy | A pull request can add a line to a push-down managed file together with a matching baseline entry, or add a manifest key. Both are visible in the diff, and a manifest hash change without a push-down run is a blocking review finding. Stale or wrong entries cannot hide a new value, because suppression requires the whole-line hash; the tree-mode-only stale reporting (third deviation) does not change suppression. | Reviewers check every diff of the baseline file and the manifest. | Residual risk statement for item 2 of the review request. | `scripts/privacy/baseline.py:189-219`; deviation record |
| Info | `.github/workflows/ci.yml` | job `privacy-scan` | On `pull_request` events the scanner code of the pull request itself runs, so a pull request that weakens `scripts/privacy/` is checked by its own code. | Treat changes to `scripts/privacy/` and `config/privacy-baseline.json` as review-required. | Inherent to in-repository checks. | Workflow read |
| Info | `scripts/privacy/rules.py` | `PUBLIC_HANDLE`, `PUBLIC_TOKENS` | The committed allow-list holds the public GitHub handle, the npm scope, and the extension identifier. These contain the owner's public account forms. Spec D7 classifies them as configuration and the owner-authored `issue.md` requires exact allow-list forms for the handle and the scope; the values already appear on `main`. | None required; the owner may confirm this reading of the privacy rule. | Recorded because the review request asks that no owner literal appear in changed files. | `scripts/privacy/rules.py:99-103`; `issue.md` Constraints & Risks |
| Info | repository settings | secret `PRIVACY_DENY_PATTERNS` | The CI run printed `owner patterns: not supplied; generic rules only` in both scan steps, so PRV011 is enforced only locally until the secret is created. | Owner creates the secret (F1) as `docs/developer-tooling.md` describes. | Follow-up recorded in the spec. | Job log summary lines, counts only |

---

## Detailed Review Notes

### Baseline

- `_entry` validates types (booleans rejected as line numbers), hash form, fixed action text, rule membership (`PRV001`-`PRV011`), and manifest membership, in that order; the first invalid entry is reported by index.
- `apply_baseline` matches on `(path, rule, line_sha256)`; one entry suppresses every finding with that key, which can only be the same line text in the same file.
- `stale_applies` reports unmatched entries only in tree mode, and PRV011 entries only when owner patterns are loaded. Without patterns no PRV011 finding can exist, so skipping those entries cannot hide a finding.

### CI job

- Expressions appear only in `env:`; `run:` lines reference `"${BASE_SHA}"` and `"${HEAD_SHA}"` quoted; the secret is never echoed.
- `git check-ignore -q .privacy-deny-patterns` succeeds on a path that does not exist, because the check is pattern-based; it proves the anchored ignore line.
- The job has no Poetry install and uses the SHAs already pinned for checkout and setup-python.

### Tests

- Samples are assembled at run time (for example a synthetic name and handle built from two literals, computed check digits, `"-" * 5` key headers); the CI tree scan reports no finding in the test files.
- No temporary file, real git process, network call, wait, or real environment read; `test_gitignore_ignores_local_pattern_file` reads the committed `.gitignore`, as AC28 requires.

### TypeScript carry-over

- `saveStatusLine` keeps the guard for non-number and non-positive values and selects the noun with `skipped === 1`; both branches are covered.

### Privacy (owner rule)

- Generic counts: 0 author lines under `.dev/` with a value other than `repository owner` (44 total); 0 tracked files with a session link; 0 profile-path matches in the two push-down records, which are not manifest keys; every commit identity in the range is a noreply address.
- These review records name owner values by kind only.

---

## File Size Advisory

`tests/scripts/privacy/test_privacy_cli.py` is at 729 logical lines (advisory tier; Warning row above). No other changed covered file is at or above 700: `test_privacy_rules.py` 610, `rules.py` 497, `check_private_data.py` 428. No file exceeds 800, and `config/file-size-baseline.json` is not in the diff.

---

## Verdict

No blocking finding. One Warning, three Low, and eight Info notes are non-blocking. Recommendation: commit the AC check-off and the CI evidence records, confirm the run on the final head at S9, and schedule the Low notes L1 to L3 as a follow-up to harden the local hook and the token suppression.
