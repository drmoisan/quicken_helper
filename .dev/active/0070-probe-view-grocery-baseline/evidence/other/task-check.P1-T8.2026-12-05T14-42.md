# Task Check P1-T8

Timestamp: 2026-12-05T14-42
Task: [P1-T8] `bls.py`

## Changed files

- `quicken_helper/grocery/bls.py` (new, 404 lines)
- `tests/grocery/test_grocery_bls.py` (new, 464 lines)

## Selection

`tests/grocery/` and `tests/test_import_side_effects.py` (rule: mirrored test file of the changed production file, plus every test file that imports a changed module; `test_import_side_effects.py` imports every module under `quicken_helper`).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black -q quicken_helper/grocery tests/grocery`, then `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (26 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (0 errors, 0 warnings). A first run reported 1 error (`reportUnknownArgumentType` for an empty dict literal in the test file); it was fixed and the loop was restarted from formatting.

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery tests/test_import_side_effects.py --cov=quicken_helper.grocery --cov-branch --cov-report=term-missing`
EXIT_CODE: 0 (282 passed; informational: `bls.py` 100% line and branch)

## Acceptance

- `test_v1_without_key_and_v2_with_key`, `test_series_id_composed_from_area_and_item_code` (`APU0000708111`, and `0300` in place of `0000`), `test_opener_receives_configured_timeout`, `test_value_string_parsed_as_decimal`, `test_purchase_month_absent_selects_latest_earlier_month`, `test_fetched_value_is_written_to_cache`, `test_cache_refresh_boundary` (6 days: no request; 7 days: request), `test_failure_falls_back_to_cache_then_none` (11 cases, including HTTP error, malformed JSON, and missing period), `test_disabled_switch_makes_no_request`, and `test_cache_fallback_logs_warning_without_price_or_key` (one `warning` record) pass.
- Suppressions: two `# noqa: S310 - trusted HTTPS endpoint: api.bls.gov` comments in `open_url` (the `Request` construction and the `urlopen` call), in the pre-authorized format. The URL is one of two module constants, a timeout is always passed, and no URL comes from user input. A Ruff run with `--extend-select RUF100` reported neither comment as unused.
- The handler catches `(OSError, ValueError)` only; there is no broad `except`.

## Hook denial and resulting design

The first write of the test file was denied by the PreToolUse hook `check-python-test-purity.ps1`, verbatim:

`PreToolUse:Write hook error: Python unit test purity violations in '<worktree>\tests\grocery\test_grocery_bls.py': network access forbidden in unit tests. Replace with pure code paths, dependency-injection seams, or in-memory fakes per .claude/rules/python.md.`

The hook matches the module name of the standard HTTP request module in test text. The test had imported it only to type the recorded request object; it opened no connection. The opener seam was changed so that no test needs that type: `UrlOpener` takes the URL, the JSON body, and the timeout (`(url: str, body: bytes, timeout: float) -> bytes`), and the default `open_url` builds the request. The test of the default opener replaces `bls.urlopen` with a fake through `monkeypatch`.

## Design notes

- The request covers the purchase year and the year before it. Only the selected period is written to the cache.
- A fresh cached month at or before the purchase month is used without a request, also when it is an earlier month; a stale one is requested again and remains the fallback when the request fails.
- `BlsPriceSource` takes its settings as a `BlsConfig` accessor that is called once per lookup, so the composition root of P3-T6 can read the settings and the API key lazily.
