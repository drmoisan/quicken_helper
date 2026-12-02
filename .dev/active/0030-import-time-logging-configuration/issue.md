# import-time-logging-configuration (Issue #30)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Promoted -> .dev/active/0030-import-time-logging-configuration/ (Issue #30)

- Issue: #30
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/30
- Last Updated: 2026-12-02
- Work Mode: full-feature

## Problem / Why

Six modules call `logging.config.dictConfig(LOGGING)` at import time: `quicken_helper/controllers/data_session.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/gui_viewers/app.py`, `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, and `quicken_helper/gui_viewers/probe_tab.py`. `LOGGING` in `quicken_helper/utilities/config_logging.py` defines a rotating file handler for `logs/app.log`, relative to the working directory. The `logs/` directory is ignored by `.gitignore`, so on a fresh clone and in CI the first import fails with `ValueError: Unable to configure handler 'file'`.

Issue #22 observed this as 88 errors in the first `Phase 0 baseline` run and worked around it by creating `logs/` on the host and adding a `Create runtime log directory` step (`mkdir -p logs`) to `.github/workflows/ci.yml`. Importing a module should not have filesystem side effects, and repeated `dictConfig` calls reconfigure logging each time one of these modules is imported.

## Proposed Behavior

- Configure logging once, at the application entry point (the GUI launcher and any command-line entry point), not at module import.
- Create the log directory at configuration time, and resolve its location from configuration or a known application directory rather than the working directory.
- Leave modules with only `logging.getLogger(__name__)`, so that importing them has no side effects.

## Acceptance Criteria (early draft)

- [ ] No module under `quicken_helper/` calls `logging.config.dictConfig` at import time; a search for module-level `dictConfig` calls returns only the entry-point configuration function.
- [ ] Importing every module under `quicken_helper/` in a working directory without a `logs/` directory succeeds, verified by a test.
- [ ] The entry-point configuration creates the log directory when it is absent, verified by a test through an injected filesystem seam (no temporary files).
- [ ] The `Create runtime log directory` step can be removed from `.github/workflows/ci.yml` and the `logs/` precondition removed from `CLAUDE.md` and `docs/developer-tooling.md`, with CI still green.

## Constraints & Risks

- The GUI must still write `logs/app.log` (or the configured location) when launched as before.
- Tests that rely on logging output must configure their own handlers or use `caplog`.

## Test Conditions to Consider

- [ ] Import of each affected module without a `logs/` directory.
- [ ] Entry-point configuration with the directory present and absent.
- [ ] Idempotence of calling the configuration function twice.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/import-time-logging-configuration/` folder from the template
