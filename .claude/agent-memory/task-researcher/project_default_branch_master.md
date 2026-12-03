---
name: project-default-branch-master
description: quicken_helper default branch is stale `master` while trunk is `main`; Dependabot config, schedule and workflow_dispatch triggers only work from the default branch
metadata:
  type: project
---

As of 2026-12-02 (issue #24) the GitHub default branch of quicken_helper is `master` (stale); all work merges to `main`. Changing the default branch is an owner setting that features must not change.

**Why:** GitHub reads `.github/dependabot.yml` only from the default branch, `schedule` runs only on the default branch, and `workflow_dispatch` needs the workflow file on the default branch (verified in GitHub docs). Files added to `main` alone are inert for these features.

**How to apply:** For any research touching Dependabot, scheduled workflows, or dispatch fallbacks, state the owner activation step (change default to `main` or merge into `master`) and propose `scope_change` wording for acceptance criteria that depend on it. See [[project-destination-harness-gaps]].

Research technique: WebFetch will not reproduce long raw GitHub files verbatim; ask targeted questions (quote `uses:` lines, concurrency, permissions). Verify action SHAs with two endpoints: `api.github.com/repos/<o>/<r>/tags` and `/commits/<tag>`.
