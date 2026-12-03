# Follow-ups for the Orchestrator

Timestamp: 2026-12-03T05-39
Command: none (record transcribed from spec `## Follow-ups (for the orchestrator)` and the execution results)
EXIT_CODE: 0
Output Summary: seven follow-up entries, one per spec item, followed by the five pull request statements that AC-30 requires. The executor created no `.dev/potential/` entry; the orchestrator decides whether to record each item there.

## Follow-ups

1. **Sidecar wiring.** Point the conversion request of the replacement GUI at `run_conversion_pipeline` through `TaskRunner`, and retire the Tk copy of the conversion sequence when the Tk interface is retired. Until then, `test_convert_tab_pipeline_parity.py` detects any divergence between the two copies.
2. **Nested progress.** Add a sub-reporter that maps the per-transaction progress of the `load` step into the pipeline-level reporter without a second `start`. Today the default loader forwards only the cancellation token, so the pipeline reports one unit per step.
3. **`DataSession` reuse.** Add an optional loader that consults a `DataSession` cache, matching the `ConvertTab` cache branch. This branch is excluded from the equivalence guarantee and from `load_conversion_transactions`.
4. **Versioned configuration loader.** Add a configuration loader with a version field on top of `build_pipeline` once the React UI defines saved pipelines.
5. **Relocate toolkit-independent modules.** Move toolkit-independent modules out of `quicken_helper/gui_viewers/` before the Tk interface is removed (decision D2). The modules are the filters in `helpers.py` and `csv_profiles.py`. `conversion_pipeline.py` imports `quicken_helper.gui_viewers.helpers` today.
6. **Write-and-replace output.** Make the output write-and-replace, so that a cancellation or failure during the `write` step leaves no partial file. This is shared with the #40 export-hooks follow-up.
7. **Merge-flow pipeline.** This requires the copy design recorded as the #40 follow-up for `apply_excel_splits`.

Observation from execution: the parity test found no difference between the pipeline and the Tk flow in any of the eleven matrix cases, and no Tk-flow defect was observed. No additional follow-up arises from the parity work.

## Pull Request Statements

- The Tk interface is unchanged and does not call the pipeline. No file under `quicken_helper/gui_viewers/` is modified.
- The pipeline has no production caller until the sidecar exists; tests are its only callers.
- The conversion sequence is duplicated in `ConvertTab.run_conversion` until the Tk interface is retired, and the differential parity test detects divergence between the two copies.
- `hypothesis` is added as a development dependency (owner-authorized; `hypothesis 6.170.27`, with `sortedcontainers 2.4.0` locked as its dependency), with no runtime dependency change. `.gitignore` gains the line `/.hypothesis/` for its tool cache.
- Excluded items: the merge flow, and a declarative or versioned configuration format.
