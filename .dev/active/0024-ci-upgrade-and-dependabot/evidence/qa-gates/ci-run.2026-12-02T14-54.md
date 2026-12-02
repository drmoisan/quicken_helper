Timestamp: 2026-12-02T14-54
Command: gh pr checks 25 --json bucket,name,link; gh run view 46907775422 --log
EXIT_CODE: 0
Output Summary:
- Pull request 25, head 3ee6751886d19ccd56be3e7a5ef97e3880f9190c, workflow CI, event pull_request, run 46907775422, first run of the upgraded workflow
- Workflow lint: pass
- quality-checks7 / Python 3.13 static: pass
- quality-checks7 / Code Quality & Tests (3.13): pass
- CI full run: pass
- CI Required Gate: pass
- log: ^[[36;1mecho "Every action reference is pinned to a full commit SHA."^[[0m
- log: Every action reference is pinned to a full commit SHA.
- log: ok -- validation done
- log: ============================ 417 passed in 12.19s =============================
- log: Line coverage 64.29% (threshold 64% from CLAUDE.md)
- log: Branch coverage 44.13% (threshold 44% from CLAUDE.md)
- Acceptance criteria: AC-16, AC-31, AC-32
