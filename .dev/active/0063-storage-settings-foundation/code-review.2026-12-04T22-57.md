# Code Review: Storage, Settings, and Credential Foundation (#63)

---

**Review Date:** 2026-12-04
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0063-storage-settings-foundation`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 63.
**Base Branch:** `origin/epic/all-in-one-helper-integration` (merge base `2f4e93851d24e9ead17eea0030fea584895494ed`)
**Head Branch:** `feature/storage-settings-foundation-63-r1` (reviewed head `5a4b8fdc853ae2044238cd8640fc916857d84299`; no pull request, `child_ci: integration_only`)
**Review Type:** Delta confirmation review after the cycle-1 re-audit (`code-review.2026-12-04T22-52.md` at `e620a83`)

---

## Executive Summary

The delta `e620a83..5a4b8fd` is one commit with 8 paths: the three 22-52 review artifacts, `evidence/qa-gates/local-final-qc.2026-12-04T22-51.md`, and four `.claude/agent-memory/` files (feature-review and orchestrator). No production, test, configuration, or workflow file changed, so no code-quality finding of the 22-52 review changes state. Every 22-52 finding and note is carried forward by reference.

The local final-QC record shows one full pass at `e620a83` (11 steps exit 0, `git status --porcelain` empty before and after): pytest 1918 passed, Python 99.46% / 98.04%; Jest 590 passed, 100% / 100%; renderer build exit 0; 27 of 27 changed production files at or above 85% / 75% with no drop against the `Phase 0 baseline`. This supersedes the 22-52 assumption that read the repository-wide figure from the `ee63acd` run.

The agent-memory edits were read in full. They are factual, use neutral wording, contain no personal data or secret values, and describe repository process (classification of CI-dependent criteria under `child_ci: integration_only`, the launcher requirement for pytest, and committing agent memory before the final review under `review_mode: "concurrent"`).

**Top 3 risks:** carried forward from the 22-52 review.
1. `settings.update` writes the file before the retailer password policy runs (Medium).
2. An update after an invalid load compares against defaults, so a vaulted retailer password is not deleted (Low).
3. CI-dependent criteria (AC23, AC29, US2, US13) depend on the integration pull request's run (non-blocking).

**PR readiness recommendation:** **Ready** for the child's local-QC gate at `5a4b8fd`.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Info | `.claude/agent-memory/feature-review/project_all_in_one_epic_review_checks.md`, `.claude/agent-memory/orchestrator/project_commit_memory_before_final_review.md`, two `MEMORY.md` index files | whole files | Delta content review: neutral tone, no personal name, e-mail, account, or financial data, no secret value; links reference other memory names only. | None. | Tone and privacy rules. | `git diff e620a83..5a4b8fd -- .claude/agent-memory`; privacy scan range mode PRV001-PRV012 all 0 |
| Info | `.dev/active/0063-storage-settings-foundation/evidence/qa-gates/local-final-qc.2026-12-04T22-51.md` | header | Carries `Timestamp`, `Head`, `Command`, `EXIT_CODE`, `Output Summary`; the `Head:` line names `e620a83`, not the final head `5a4b8fd`. The delta changes no file the pass measured. | When `local_qc_gate` requires the evidence head to equal the final head, run a fresh pass at `5a4b8fd`; otherwise cite this review's delta classification. | Head binding of the local-QC record. | `git diff --name-status e620a83..5a4b8fd` |
| Medium | `quicken_helper/sidecar/foundation_services.py` | `FoundationServices.update_settings` | Carried forward from `code-review.2026-12-04T22-52.md`: file write before retailer password deletion. | As in the 22-52 review. | US9 intent under a vault failure. | 22-52 review |
| Low | `quicken_helper/sidecar/foundation_services.py` | `update_settings` with `was_invalid_file` | Carried forward: vaulted password not deleted after an invalid-file load. | As in the 22-52 review. | US9 intent. | 22-52 review |
| Low | `quicken_helper/settings/store.py` | `SettingsStore.update` | Carried forward: update after an invalid load replaces the whole file. | As in the 22-52 review. | Visibility of a configuration reset. | 22-52 review |
| Low | `quicken_helper/storage/selection.py` | `_probe` guard | Carried forward: invalid-file status reports `engine: "sqlite"`. | As in the 22-52 review. | Renderer display. | 22-52 review |
| Low | `quicken_helper/settings/store.py` | `LocalSettingsFileSystem.write_text_atomic` | Carried forward: failed write leaves `settings.json.tmp`. | As in the 22-52 review. | Stale files. | 22-52 review |
| Low | `quicken_helper/storage/selection.py` | `_check_identity` docstring | Carried forward: two `Args:` sections. | As in the 22-52 review. | Docstring accuracy. | 22-52 review |
| Low | `scripts/privacy/sources.py` | `DIFF_OPTIONS` | Carried forward: `--default-prefix` requires Git 2.41 or later. | As in the 22-52 review. | Local failure cause. | 22-52 review |
| Warning | `tests/scripts/privacy/test_privacy_cli.py` | whole file | Carried forward: 730 logical lines, at or above the 700-line advisory tier. | Consider splitting by CLI mode later. | File-size advisory tier. | 22-52 logical line count; file unchanged in the delta |
| Info | `.github/workflows/ci.yml` | job `postgres-integration` | Carried forward: no run for the child head; non-blocking pending integration CI. | Confirm on the integration pull request. | Mode-defined CI location. | 22-52 review |

---

## Detailed Review Notes

### Delta classification

- All 8 delta paths are Markdown under `.dev/active/0063-storage-settings-foundation/` or `.claude/agent-memory/`. None is read by Black, Ruff, Pyright, pytest, Prettier, ESLint, tsc, dependency-cruiser, Jest, or the renderer build as source, test, or configuration, so the `e620a83` toolchain and coverage results apply to `5a4b8fd`.
- The three 22-52 artifacts in the delta are identical to the files this review carries forward.

### Agent memory

- `project_all_in_one_epic_review_checks.md` now records the non-blocking classification of CI-dependent criteria under `child_ci: integration_only`, consistent with the 22-52 policy audit, and moves the Medium and Low retailer-password notes into an "open notes" line.
- `project_commit_memory_before_final_review.md` describes the head-binding rule for `review_mode: "concurrent"` and the recommended commit order; it matches the reason this delta review exists.

---

## File Size Advisory

The delta adds or modifies no covered file (all paths are `.md`). Carried forward: `tests/scripts/privacy/test_privacy_cli.py` at 730 logical lines (Warning row above). No covered file exceeds 800 lines; `config/file-size-baseline.json` is unchanged.

---

## Verdict

Delta verdict: PASS. No blocking finding. The 22-52 non-blocking notes (one Medium, five Low, one Warning, Info notes) are carried forward unchanged.
