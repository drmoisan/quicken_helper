# Branch References

Timestamp: 2026-12-02T13-16
Task: [P0-T2]
Command: git fetch origin; git rev-parse origin/master origin/refactor/typed-data-model origin/main; git merge-base origin/main HEAD; git log -1 --format='%H %s' --fixed-strings --grep='Add typescript harness'
EXIT_CODE: 0
Output Summary:
- origin/master: 0e9231c90d88d84508eff287546f5eee3204db7a
- origin/refactor/typed-data-model: 6185eaef8089655a6176225b5fadd6885dd9f9c4
- origin/main: 6185eaef8089655a6176225b5fadd6885dd9f9c4
- BASE (merge base of origin/main and HEAD): 6185eaef8089655a6176225b5fadd6885dd9f9c4
- TSPACK: 9550ea33d6695538819374367c2e8333548a7ef8 (subject: Add typescript harness)
- origin/main equals origin/refactor/typed-data-model.
- This artifact is the AC-26 reference: the orchestrator compares origin/master and origin/refactor/typed-data-model at merge time with the ids above.
