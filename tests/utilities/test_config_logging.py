"""Unit tests for quicken_helper.utilities.config_logging.

Every test injects recording seams; no test creates a file or directory or
reconfigures the real root logger.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, cast

import pytest

import quicken_helper
from quicken_helper.utilities import config_logging
from quicken_helper.utilities.config_logging import (
    LOG_DIR_ENV_VAR,
    LOGGING,
    build_logging_config,
    configure_logging,
    default_log_dir,
    resolve_log_dir,
)

LOG_DIR = Path("configured") / "log-dir"


@pytest.fixture(autouse=True)
def reset_configured_log_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start every test with no recorded configuration."""
    monkeypatch.setattr(config_logging, "_configured_log_file", None)


class _Recorder:
    """Records seam calls in one shared, ordered call list."""

    def __init__(self) -> None:
        """Create an empty call list."""
        self.calls: list[tuple[str, object]] = []

    def ensure_dir(self, path: Path) -> None:
        """Record a directory-creation request."""
        self.calls.append(("ensure_dir", path))

    # dict[str, Any] mirrors the apply_config seam type of configure_logging.
    def apply_config(self, config: dict[str, Any]) -> None:
        """Record a configuration application."""
        self.calls.append(("apply_config", config))


# --------------------------
# resolve_log_dir / default_log_dir (AC6)
# --------------------------


def test_resolve_log_dir_explicit_argument_wins_over_environment() -> None:
    """An explicit log_dir is returned even when the environment sets a value."""
    environ = {LOG_DIR_ENV_VAR: "from-env"}

    result = resolve_log_dir(log_dir=LOG_DIR, environ=environ)

    assert result == LOG_DIR, "explicit argument must take precedence"


def test_resolve_log_dir_uses_environment_value_when_no_argument() -> None:
    """A non-blank environment value is used, stripped of whitespace."""
    environ = {LOG_DIR_ENV_VAR: "  from-env  "}

    result = resolve_log_dir(environ=environ)

    assert result == Path("from-env"), "environment value must be stripped and used"


@pytest.mark.parametrize(
    "environ",
    [{}, {LOG_DIR_ENV_VAR: ""}, {LOG_DIR_ENV_VAR: "   "}],
    ids=["absent", "empty", "whitespace"],
)
def test_resolve_log_dir_falls_back_to_default_for_missing_or_blank_environment(
    environ: dict[str, str],
) -> None:
    """A missing or blank environment value falls back to default_log_dir()."""
    result = resolve_log_dir(environ=environ)

    assert result == default_log_dir(), f"expected default for environ={environ!r}"


def test_default_log_dir_is_logs_directory_beside_package() -> None:
    """The default is the logs directory beside the quicken_helper package."""
    package_dir = Path(quicken_helper.__file__).resolve().parent

    result = default_log_dir()

    assert result.name == "logs", "final component must be logs"
    assert (
        result.parent == package_dir.parent
    ), "parent must be the directory that contains the quicken_helper package"


# --------------------------
# build_logging_config (AC7)
# --------------------------


def test_build_logging_config_sets_file_name_and_leaves_template_unchanged() -> None:
    """The copy differs only in handlers.file.filename and LOGGING is not mutated."""
    before = copy.deepcopy(LOGGING)
    log_file = LOG_DIR / "app.log"

    result = build_logging_config(log_file)

    assert LOGGING == before, "LOGGING must not be mutated"
    assert result["handlers"]["file"]["filename"] == str(log_file)
    expected = copy.deepcopy(before)
    # dict[str, Any] narrows the nested handlers value of the mixed-type template.
    cast("dict[str, Any]", expected["handlers"])["file"]["filename"] = str(log_file)
    assert result == expected, "only handlers.file.filename may differ"


# --------------------------
# configure_logging (AC3, AC4, AC5)
# --------------------------


def test_configure_logging_creates_directory_before_applying_config() -> None:
    """ensure_dir runs before apply_config, with the resolved file name and return value."""
    recorder = _Recorder()

    result = configure_logging(
        log_dir=LOG_DIR,
        environ={},
        ensure_dir=recorder.ensure_dir,
        apply_config=recorder.apply_config,
    )

    assert [name for name, _ in recorder.calls] == ["ensure_dir", "apply_config"]
    assert recorder.calls[0][1] == LOG_DIR
    # dict[str, Any] mirrors the apply_config seam type of the recorded argument.
    applied = cast("dict[str, Any]", recorder.calls[1][1])
    assert applied["handlers"]["file"]["filename"] == str(LOG_DIR / "app.log")
    assert result == LOG_DIR / "app.log"


def test_configure_logging_default_ensure_dir_calls_mkdir_with_parents_and_exist_ok() -> (
    None
):
    """The default ensure_dir creates the log directory with parents and exist_ok."""
    mkdir_calls: list[dict[str, object]] = []

    class _StubLogDir:
        """Stand-in log directory that records mkdir calls and joins to a real Path."""

        def mkdir(self, **kwargs: object) -> None:
            """Record the keyword arguments of the mkdir call."""
            mkdir_calls.append(kwargs)

        def __truediv__(self, name: str) -> Path:
            """Return the log file path under the stub directory."""
            return LOG_DIR / name

    recorder = _Recorder()

    result = configure_logging(
        log_dir=cast("Path", _StubLogDir()),
        environ={},
        apply_config=recorder.apply_config,
    )

    assert mkdir_calls == [
        {"parents": True, "exist_ok": True}
    ], "default ensure_dir must call mkdir once with parents and exist_ok"
    assert [name for name, _ in recorder.calls] == [
        "apply_config"
    ], "configuration must be applied once"
    assert result == LOG_DIR / "app.log"


def test_configure_logging_is_idempotent() -> None:
    """A second call returns the same path and calls neither seam."""
    recorder = _Recorder()
    first = configure_logging(
        log_dir=LOG_DIR,
        environ={},
        ensure_dir=recorder.ensure_dir,
        apply_config=recorder.apply_config,
    )
    calls_after_first = len(recorder.calls)

    second = configure_logging(
        log_dir=LOG_DIR,
        environ={},
        ensure_dir=recorder.ensure_dir,
        apply_config=recorder.apply_config,
    )

    assert second == first
    assert len(recorder.calls) == calls_after_first, "no further seam calls expected"


def test_configure_logging_propagates_ensure_dir_error_and_retries() -> None:
    """An OSError from ensure_dir propagates, apply_config is skipped, and a retry runs."""
    recorder = _Recorder()

    def failing_ensure_dir(path: Path) -> None:
        """Record the call and fail as a directory-creation error would."""
        recorder.calls.append(("failing_ensure_dir", path))
        raise OSError("cannot create")

    with pytest.raises(OSError, match="cannot create"):
        configure_logging(
            log_dir=LOG_DIR,
            environ={},
            ensure_dir=failing_ensure_dir,
            apply_config=recorder.apply_config,
        )
    assert [name for name, _ in recorder.calls] == ["failing_ensure_dir"]

    result = configure_logging(
        log_dir=LOG_DIR,
        environ={},
        ensure_dir=recorder.ensure_dir,
        apply_config=recorder.apply_config,
    )

    assert [name for name, _ in recorder.calls] == [
        "failing_ensure_dir",
        "ensure_dir",
        "apply_config",
    ]
    assert result == LOG_DIR / "app.log"


def test_configure_logging_propagates_apply_config_error_and_retries() -> None:
    """A ValueError from apply_config propagates and a later call retries both seams."""
    recorder = _Recorder()

    # dict[str, Any] mirrors the apply_config seam type of configure_logging.
    def failing_apply_config(config: dict[str, Any]) -> None:
        """Record the call and fail as an invalid configuration would."""
        recorder.calls.append(("failing_apply_config", config))
        raise ValueError("bad config")

    with pytest.raises(ValueError, match="bad config"):
        configure_logging(
            log_dir=LOG_DIR,
            environ={},
            ensure_dir=recorder.ensure_dir,
            apply_config=failing_apply_config,
        )

    result = configure_logging(
        log_dir=LOG_DIR,
        environ={},
        ensure_dir=recorder.ensure_dir,
        apply_config=recorder.apply_config,
    )

    assert [name for name, _ in recorder.calls] == [
        "ensure_dir",
        "failing_apply_config",
        "ensure_dir",
        "apply_config",
    ]
    assert result == LOG_DIR / "app.log"


def test_configure_logging_reads_os_environ_when_environ_is_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With environ=None the environment variable is read from os.environ."""
    env_dir = str(Path("from-os-environ"))
    monkeypatch.setenv(LOG_DIR_ENV_VAR, env_dir)
    recorder = _Recorder()

    result = configure_logging(
        ensure_dir=recorder.ensure_dir, apply_config=recorder.apply_config
    )

    assert result == Path(env_dir) / "app.log"
    assert recorder.calls[0] == ("ensure_dir", Path(env_dir))


# --------------------------
# Public names (AC9)
# --------------------------


def test_logging_names_are_importable() -> None:
    """LOGGING and configure_logging stay importable from their public locations."""
    from quicken_helper.utilities import (
        LOGGING as package_logging,
        configure_logging as package_configure_logging,
    )
    from quicken_helper.utilities.config_logging import LOGGING as module_logging

    assert module_logging is LOGGING
    assert package_logging is module_logging, "package must re-export LOGGING"
    assert (
        package_configure_logging is configure_logging
    ), "package must export configure_logging"
