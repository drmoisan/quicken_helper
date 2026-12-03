# convert-tab-empty-input-path-guard (Issue #28)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Promoted -> .dev/active/0028-convert-tab-empty-input-path-guard/ (Issue #28)

- Issue: #28
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/28
- Last Updated: 2026-12-02
- Work Mode: minor-audit

## Problem / Why

`ConvertTab.run_conversion` in `quicken_helper/gui_viewers/convert_tab.py` builds `in_path = Path(self.in_path.get().strip())` and then guards with `if not in_path or not in_path.exists()`. An empty input field yields `Path("")`, which is the current directory: it is truthy and it exists, so the guard never fires for an empty input. The same applies to the `if not out_path` guard.

The test `tests/gui_viewers/test_convert_tab.py::test_run_missing_input_shows_error` passes on Windows only because a later step fails and the broad exception handler shows an error dialog. On Linux (first CI run of pull request #23, workflow run 46894578871) no error dialog is shown and the test fails. The feature for issue #22 does not change production or test code, so the CI quality job was moved to a Windows runner, which is the platform the application targets, and this defect was recorded here.

## Proposed Behavior

- Validate the raw input and output strings before building `Path` objects: an empty or whitespace-only value shows the corresponding error dialog and returns.
- An input path that is a directory is rejected with the same input error dialog.
- Fixing the defect allows a test step to be restored in the `Dev Container CI` workflow (`.github/workflows/devcontainer-ci.yml`). Issue #24 removed that step, because the suite fails on Linux until this defect is fixed.

## Acceptance Criteria (early draft)

- [x] An empty input field produces the "Please select a valid input QIF file." dialog from the guard, not from the exception handler, on every platform.
- [x] An empty output field produces the "Please choose an output file." dialog.
- [x] An input path that names a directory is rejected by the guard.
- [x] `test_run_missing_input_shows_error` asserts the guard message and passes on Windows and Linux.

## Constraints & Risks

- The Tk interface is scheduled for replacement (React and Electron with a Python sidecar). Apply the validation in the controller or API layer that survives the replacement, if that work comes first.

## Test Conditions to Consider

- [ ] Unit tests for empty, whitespace-only, directory, and missing input paths
- [ ] Unit test for the empty output path
- [ ] Run of the suite on a Linux host to confirm platform independence

## Next Step

- [ ] Promote to GitHub issue (bug template)
- [ ] Create the `.dev/active/` feature folder from the template
