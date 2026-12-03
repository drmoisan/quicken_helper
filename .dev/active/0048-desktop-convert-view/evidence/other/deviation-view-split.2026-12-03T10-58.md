# Deviation: view split

Timestamp: 2026-12-03T10-58
Command: n/a (record per [P2-T3])
EXIT_CODE: 0
Output Summary: The view is split into ConvertView.tsx (wiring), ConvertForm.tsx (form fields), ProgressPanel.tsx (banner, progress, result, overwrite prompt), and LogPane.tsx (log), each below 250 logical lines. The split was taken at authoring time to keep the branching declarative and each file small; a single file was estimated near the 400-line trigger.
