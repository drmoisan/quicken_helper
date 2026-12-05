# Task Check R1-P2-T3

Timestamp: 2026-12-05T03-21
Command: grep -c -e "-32002" FEATURE/spec.md; git diff CYCLE_BASE -- FEATURE/spec.md | grep -cE '^[-+]- \[[ x]\] AC-'
EXIT_CODE: 0
Output Summary: 5 lines of spec.md match `-32002` (the four definition and version rows and the new E14 behavior bullet); 0 added or removed `- [ ] AC-` / `- [x] AC-` lines against CYCLE_BASE.

## Changed files

- FEATURE/spec.md (text only)

## Selection

`FEATURE/spec.md` selects no test (`### Test Selections`).

## Edits

- `## Sidecar Methods (E12)`: Errors cells of status, reload, validation, and versions list add -32002 `invalid_state` with `data.required` `storage` while storage is not ready; the two profile rows add "independent of the storage state".
- Wiring (D-S1) paragraph: the profile store is built without storage, the configuration on first use, the engine resolved per version-store operation; a failed build is retried.
- `## Public Interfaces (for child 5)`: the `CategoryServices` row describes `configuration` as a property built on first access that raises `StorageUnavailableError` while storage is not ready.
- `## Renderer Settings Panel (E14)` Behavior: new bullet for -32002 with `data.required` `storage`.
