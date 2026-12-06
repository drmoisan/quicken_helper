---
name: privacy-scan-uncommitted
description: check_private_data range and tree modes never see untracked files, so a no-commit executor run of them passes vacuously; flag at preflight
metadata:
  type: project
---

`scripts/privacy/check_private_data.py` `--mode tree` reads `git ls-files` and index blobs, and `--mode range` diffs `base...head` commits. Files a plan creates stay untracked when the executor does not commit (fast-mode epic children), so neither mode scans them and the acceptance "both privacy modes exit 0" cannot fail.

**Why:** found at the issue 64 preflight (epic 62 child 3); returned as a substantive defect.

**How to apply:** at preflight, when a plan runs the privacy scan before any commit, require a staged scan (`--mode staged` after staging the change set) or a post-commit run owned by the committing step. See [[preflight-coverage-compare]].
