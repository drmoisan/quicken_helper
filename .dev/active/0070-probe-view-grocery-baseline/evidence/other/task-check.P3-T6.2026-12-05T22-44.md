# Task Check P3-T6

Timestamp: 2026-12-05T22-44
Task: [P3-T6] grocery settings reader and composition of the grocery service

## Changed files

- `quicken_helper/grocery/grocery_settings.py` (new, 166 lines): `BLS_API_KEY`, `GrocerySettingsReader`.
- `quicken_helper/grocery/wiring.py` (new, 331 lines): `TextFileSeams`, `GroceryPorts`, `compose_grocery_ports`, `build_grocery_service`, `default_grocery_service`.
- `tests/grocery/test_grocery_grocery_settings.py` (new, 278 lines), `tests/grocery/test_grocery_wiring.py` (new, 351 lines), `tests/grocery/grocery_wiring_support.py` (new, 220 lines).

## Selection and rule

Rule: the mirrored tests of each changed production file and every test file that imports a changed module. Both new modules are imported only by tests under `tests/grocery/`.

- pytest: `tests/grocery/`.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black quicken_helper/grocery/grocery_settings.py quicken_helper/grocery/wiring.py tests/grocery/test_grocery_grocery_settings.py tests/grocery/test_grocery_wiring.py tests/grocery/grocery_wiring_support.py`
EXIT_CODE: 0
Output Summary: 5 files left unchanged on the final run (earlier runs reformatted the two test files; the static checks were repeated after each rewrite).

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix` on the same five files
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright` on the same five files
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery -q -p no:cacheprovider --cov=quicken_helper.grocery --cov-branch --cov-report=term-missing`
EXIT_CODE: 0
Output Summary: 412 passed, 0 failed. `grocery_settings.py` 100% line and branch; `wiring.py` 100% line and branch; package total 100%.

## Acceptance

- Defaults and stored values: `test_defaults_without_settings_file`, `test_stored_non_default_values_are_returned` (with `InMemorySettingsFileSystem`, `SettingsStore`, `InMemoryCredentialStore`).
- BLS key: `test_bls_api_key_constant`, `test_absent_key_selects_v1`, `test_stored_key_selects_v2`, `test_unavailable_credential_store_reads_as_no_key`, `test_blank_key_reads_as_no_key`. The v1 and v2 tests run a `BlsPriceSource` over the reader's `bls_config` and a recording opener and assert the requested endpoint.
- Wiring: `test_build_grocery_service_calls_no_accessor_on_construction`, `test_composed_ports_are_the_adapters`, `test_build_grocery_service_price_sources_are_override_and_bls`, `test_definition_version_is_active_content_hash`, `test_storage_unavailable_propagates_from_service_operation`, `test_default_grocery_service_reads_no_foundation_accessor_on_construction`, `test_pure_grocery_modules_import_no_io_module`, `test_wiring_module_level_runs_no_call`, and four further tests of the service operations, the judge port, the default database accessor, and the text seams.

## Notes

- Signature: `build_grocery_service` takes the five lazy callables the task names and two further keyword parameters, `llm_factory` and `files`. `default_grocery_service` passes `AnthropicCategorizerLlm` and `LocalFileStore()`. The two parameters are the seams through which the tests supply a scripted model client and an in-memory file store; without them the list store and the override table would read the local file system in a unit test.
- `compose_grocery_ports` returns the adapters as the frozen dataclass `GroceryPorts`; `build_grocery_service` passes them to `GroceryAnalysisService`. The tests read the adapters, the baseline chain, and the `definition_version` callable from `GroceryPorts`, because `GroceryAnalysisService` and `OrdersGroceryItemSource` keep their collaborators in private attributes.
- `TextFileSeams` adapts the categories `TextFileStore` (bytes by `Path`) to the text seams of `FileGroceryListStore` and `OverrideTable`.
- A blank stored BLS key reads as no key (not stated in the task; a blank key would otherwise select API v2 with an empty registration key).
- `default_grocery_service` builds the categories services on first use through `functools.cache(open_category_services)` and resolves the data directory on first use through `functools.partial(resolve_data_dir, os.environ)`.
- Support module: the fakes of the wiring test are in `tests/grocery/grocery_wiring_support.py`, which keeps the test file under 500 lines.
- Import-time behavior of `wiring.py` is asserted statically (`test_wiring_module_level_runs_no_call`: no call expression at module level outside definitions).
- Hook denial: the first write of `tests/grocery/test_grocery_wiring.py` was refused by the unit-test purity hook with the message "Python unit test purity violations in '<worktree>\tests\grocery\test_grocery_wiring.py': network access forbidden in unit tests. Replace with pure code paths, dependency-injection seams, or in-memory fakes per .claude/rules/python.md." The file held one assertion, not required by the task, whose string literal named the request submodule of `urllib`. The assertion was removed and the write was accepted; the denied-module set the task requires is unchanged.
- Acceptance criterion checked: `spec.md`, "The BLS adapter uses API v1 when no `bls-api-key` is stored and API v2 when one is stored, never prompts for a key, and falls back to the cache and then `estimated` ..." (P1-T8 tests and the four P3-T6 tests pass).
