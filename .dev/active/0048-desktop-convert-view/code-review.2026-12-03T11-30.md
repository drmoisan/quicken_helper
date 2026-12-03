# Code Review: Desktop Convert View (#48)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0048-desktop-convert-view`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 48.
**Base Branch:** `origin/epic/gui-modernization-integration` (merge base `5dc649be2ba84cd6c1b7bf3cd2ffaf980eb771e7`)
**Head Branch:** `feature/desktop-convert-view-48` (reviewed head `5dadef077678b895b36303bb8e3b475853bd10c4`; no pull request yet)
**Review Type:** Initial review

---

## Executive Summary

The branch adds the React Convert view of epic #44: a form that reproduces the Tk Convert tab, plus progress, cancellation, overwrite confirmation, and a log pane. The design keeps branching in pure modules (`convertParams.ts`, `convertErrors.ts`, `convertState.ts`) and keeps the components declarative. The view reaches the sidecar only through the `ConvertApi` interface, which `convertApiAdapter.ts` maps onto the preload bridge (`QuickenHelperApi`). `ConvertViewHost.tsx` renders the view only when the bridge exists, and `app.tsx` gains one import and one element. Evidence reviewed: the full diff against the merge base (64 paths); `ConvertView.tsx`, `ConvertViewHost.tsx`, `ProgressPanel.tsx`, `convertApi.ts`, and `convertApiAdapter.ts` read in full; `desktop/shared/ipc/bridge-api.ts` and `channels.ts` for the bridge signatures and the method allowlist (`convert.run` and `task.cancel` are renderer methods); the header of `convertContract.test.ts`; the final-QC, coverage, scope-check, and AC-verification artifacts; and Greps for logging, timers, Node and Electron imports, suppressions, `any`, personal names, and absolute host paths (all empty).

**What changed:**
- Production: eleven new modules under `desktop/renderer/convert/`; `app.tsx` mounts `ConvertViewHost`.
- Tooling: `jest.config.cjs` adds ten per-file threshold entries at 85 / 75 through a `convertViewProductionFiles` list.
- Tests: seven test files, one harness, one new entry test, and one adjusted listener-count assertion (1 to 2) in `app.status-banner.test.tsx`.
- Records: spec, user story, plan, and evidence.

**Top 3 risks:**
1. The view is verified only through jsdom tests with a fake API (D10). Behavior against the live sidecar and the built shell is not exercised by any gate (Info).
2. `ConvertView` closes over `state` in `onRun`, `onConfirmOverwrite`, and `onCancel`; correctness relies on the buttons being disabled while a request is in flight, which `disabled` and the phase checks enforce (Info).
3. `getStatus()` in `useConvertApiEvents` has no rejection handler; the adapter converts a rejected status read to `fatal`, so the view is safe through the adapter, but another `ConvertApi` implementation could leave an unhandled rejection (Info).

**PR readiness recommendation:** **Ready** - no blocking finding. Open the pull request against `epic/gui-modernization-integration`.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Info | `desktop/renderer/convert/ConvertView.tsx` | `useConvertApiEvents`, lines 88-93 | `void api.getStatus().then(...)` has no rejection branch. `createConvertApiAdapter` maps a rejected `getStatus` to `fatal`, so the shipped path cannot reject. | Optional: add a rejection handler that dispatches `fatal` so the hook holds for any `ConvertApi`. | Defense in depth for the interface contract; the type says the promise resolves. | Code read of `ConvertView.tsx` and `convertApiAdapter.ts` lines 73-78 |
| Info | `desktop/renderer/convert/ConvertView.tsx` | `onRun`, `onConfirmOverwrite`, `onCancel` | Handlers read `state` from the render closure. Run and Cancel are disabled while a request is active, so a stale closure cannot start a second task; `onCancel` sends `state.taskId`, which is set in `running`, the only phase that renders Cancel. | None. | Correct under the current rendering; a future change that shows Cancel in `starting` would send a null `task_id`. | Code read; `ProgressPanel.tsx` `RunningArea` renders Cancel only for `running` and `cancelling` |
| Info | `desktop/renderer/convert/convertApiAdapter.ts` | `selectInputFile`, `shellDialogOptions` | The default extension of a dialog option is dropped because the shell dialog options carry no such field; the spec records this fallback (G8). `openFile` returns an array and only the first element is used. | None. | Matches spec G8. | Code read; `bridge-api.ts` `OpenFileOptions`, `SaveFileOptions` |
| Info | `tests/desktop/renderer/app.status-banner.test.tsx` | lines 52-53 | The expected listener count rises from 1 to 2 because the mounted Convert view subscribes to status. The comment states the reason and the entry-test disposition record documents it. | None. | A necessary consequence of mounting the view in the entry. | `entry-test-disposition.2026-12-03T10-58.md` |
| Info | `.dev/active/0048-desktop-convert-view/spec.md`; `user-story.md` | `Status`; `## Definition of Done` | Both documents still carry `Status: Draft`, and the spec's `## Definition of Done` template checklist is unchecked. Neither is an acceptance-criteria section. | Optional: set the status and the checklist at PR time. | Documentation hygiene only. | File read |
| Info | `jest.config.cjs` | `convertViewProductionFiles` | `convertApi.ts` has no per-file entry because it holds types only and has no executable statements; this matches the type-only clarification in `.claude/rules/general-unit-test.md`. No production file is excluded and `collectCoverageFrom` is unchanged. | None. | Policy-compliant. | Diff read; `coverage-per-file.2026-12-03T11-02.md` note |

---

## Detailed Review Notes

### Production modules

- `convertApiAdapter.ts`: the only module that touches the bridge types. `mapStatus` collapses `ready` and `degraded` to `ready`, `fatal` to `fatal`, and every other state (`stopped`, `stopping`, `starting`, `handshaking`, `restarting`) to `starting`. `mapNotification` narrows `task.progress` and `task.finished` by method name and outcome without type assertions.
- `ConvertView.tsx`: `startRequest` classifies the response through `describeError`, dispatches `started`, `overwrite_requested`, or `request_failed`, and turns a rejected invoke into the generic `-32603` presentation. The notification subscription is made in an effect before any `invoke`, consistent with the spec's buffering design; cleanup unsubscribes both listeners and ignores a late status.
- `ConvertViewHost.tsx`: reads `window` once through the existing `hasQuickenHelperApi` and `getQuickenHelperApi` helpers of the renderer client and renders nothing outside the shell.
- `ProgressPanel.tsx`: an indeterminate `progress` element omits `value`; list keys combine index and text; role attributes (`alert`, `alertdialog`) give the status and the confirmation accessible roles.
- No logging call, timer, clock read, `window.quickenHelper` access, or Node or Electron import exists in the view modules, which meets the coordinator instruction of no logging in the Convert view.

### Tests

- Tests use a fake `ConvertApi` and a fake bridge; the contract test validates `buildConvertParams` output and the option constants against the committed `convert.run` schema through Ajv draft 2020-12, with the three strict sub-options relaxed in the same way as the shell's contract test.
- Greps over `tests/desktop/renderer` and `tests/desktop/support` find no timer, clock, temporary-file, network, skip, or suppression token.

### Typed-Python review

No `.py` file is in the diff. The Python regression run (Black, Ruff, Pyright clean; pytest 1465 passed, coverage equal to the baseline) applies.

---

## File Size Advisory

No covered file in the diff is at or above 700 logical lines. The largest production file is `convertState.ts` at 437 and the largest test file is `convertState.test.ts` at 637. No Warning row applies. `config/file-size-baseline.json` is not changed.

---

## Verdict

No blocking finding. Six Info notes are non-blocking. Recommendation: proceed to the pull request.
