Timestamp: 2026-12-03T08-13
Command: python -I SCRATCH/issue-47-contracts.py <worktree root> (throwaway generator; writes contracts/sidecar-protocol/v1/), then python -I -c "<list every *.json under contracts/sidecar-protocol/v1, json.loads each, print $schema of each schema, count examples by kind>"
EXIT_CODE: 0
Output Summary:
- Every file parsed as JSON. Every schema file names `$schema` `https://json-schema.org/draft/2020-12/schema` and carries `$id` = `https://quicken-helper.invalid/contracts/sidecar-protocol/v1/<relative path>`, so relative `$ref` values resolve through the harness registry. Params objects carry `additionalProperties: false`.
- Schema files: 21.
  - common.schema.json (transaction, bank_transaction, excel_transaction, split, pair, category_row, category_pair, parse_stats, task_ref, decimal, date_or_null, index types)
  - envelope.schema.json (request, success_response, error_response, notification)
  - errors.schema.json (error_object; code enumeration of the 12 D4 codes; message bound to the D4 name per code)
  - methods/convert.run.schema.json, methods/match.categories.list.schema.json, methods/match.categories.pair.schema.json, methods/match.categories.run.schema.json, methods/match.categories.unpair.schema.json, methods/match.transactions.list.schema.json, methods/match.transactions.pair.schema.json, methods/match.transactions.run.schema.json, methods/match.transactions.unpair.schema.json, methods/session.load_excel.schema.json, methods/session.load_qif.schema.json, methods/session.save.schema.json, methods/system.handshake.schema.json, methods/system.ping.schema.json, methods/system.shutdown.schema.json, methods/task.cancel.schema.json (each defines `params`, `result`, `request`, `response`; the six long-running methods also define `finished_result` and `finished`)
  - notifications/task.finished.schema.json, notifications/task.progress.schema.json
- Example files: 54 = 16 requests + 16 responses + 6 finished results + 1 progress + 3 outcomes + 12 errors.
  - Requests and responses: examples/<method>.request.json and examples/<method>.response.json for each of the 16 D3 methods.
  - Finished results: examples/convert.run.finished.json, examples/match.categories.run.finished.json, examples/match.transactions.run.finished.json, examples/session.load_excel.finished.json, examples/session.load_qif.finished.json, examples/session.save.finished.json.
  - Progress: examples/task.progress.notification.json.
  - Outcomes: examples/task.finished.succeeded.json, examples/task.finished.failed.json, examples/task.finished.cancelled.json.
  - Errors: examples/error.32700.json, error.32600.json, error.32601.json, error.32602.json, error.32603.json, error.32001.json, error.32002.json, error.32003.json, error.32004.json, error.32005.json, error.32006.json, error.32007.json.
- Example paths are relative (`data/...`); no host path appears in the tree.
- Validator name rule (used by [P3-T4]): `<method>.request.json` -> methods/<method>.schema.json#/$defs/request; `<method>.response.json` -> #/$defs/response; `<method>.finished.json` -> #/$defs/finished; `task.progress.notification.json` -> notifications/task.progress.schema.json; `task.finished.<outcome>.json` -> notifications/task.finished.schema.json; `error.<code>.json` -> envelope.schema.json#/$defs/error_response.
- AC checked: spec S3.
