# quicken_helper/utilities/config_logging.py
"""Logging configuration template and the explicit, idempotent configuration entry.

Importing this module performs no logging configuration and touches no file.
Application entry points call :func:`configure_logging` once at start-up; it
resolves the log directory, creates it, and applies a copy of :data:`LOGGING`
whose file handler points at ``<log dir>/app.log``.
"""

from __future__ import annotations

import copy
import logging.config
import os
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Final

LOG_DIR_ENV_VAR: Final[str] = "QUICKEN_HELPER_LOG_DIR"
LOG_FILE_NAME: Final[str] = "app.log"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {"format": "%(levelname)s %(name)s: %(message)s"},
        "verbose": {
            "format": "%(asctime)s %(levelname)s %(name)s "
            "[%(process)d:%(threadName)s] %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "level": "INFO",
            "formatter": "simple",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "DEBUG",
            "formatter": "verbose",
            "filename": "logs/app.log",
            "maxBytes": 5_000_000,
            "backupCount": 5,
            "encoding": "utf-8",
        },
    },
    "loggers": {
        # root logger
        "": {
            "level": "DEBUG",
            "handlers": ["console", "file"],
        },
        # quiet a noisy third-party lib if you want
        "urllib3": {"level": "WARNING", "propagate": True},
    },
}

# Path of the log file applied by the last successful configure_logging call;
# None until configuration succeeds, so a failed attempt can be retried.
_configured_log_file: Path | None = None


def default_log_dir() -> Path:
    """Return the package-anchored default log directory.

    The directory is ``logs`` beside the ``quicken_helper`` package directory,
    which is the repository-root ``logs/`` directory for a source checkout. The
    result does not depend on the process working directory.

    Returns:
        Path: Absolute path of the default log directory. The directory is not
        created.
    """
    return Path(__file__).resolve().parents[2] / "logs"


def resolve_log_dir(*, log_dir: Path | None = None, environ: Mapping[str, str]) -> Path:
    """Resolve the log directory from an argument, the environment, or the default.

    Args:
        log_dir: Explicit directory supplied by the caller, or None.
        environ: Environment mapping consulted for ``QUICKEN_HELPER_LOG_DIR``.

    Returns:
        Path: The explicit directory when given; otherwise the environment
        value after stripping whitespace when it is non-blank; otherwise
        :func:`default_log_dir`.
    """
    # Precedence is explicit argument, then environment override, then the
    # package-anchored default, so callers and deployments can each override
    # the location without editing code.
    if log_dir is not None:
        return log_dir
    env_value = environ.get(LOG_DIR_ENV_VAR, "").strip()
    # A blank or whitespace-only value is treated as unset rather than as the
    # current directory, so an empty export cannot redirect the log.
    if env_value:
        return Path(env_value)
    return default_log_dir()


def build_logging_config(log_file: Path) -> dict[str, Any]:
    """Build a configuration dictionary whose file handler writes ``log_file``.

    Args:
        log_file: Path of the rotating log file.

    Returns:
        dict[str, Any]: A deep copy of :data:`LOGGING` that differs from it only
        in ``handlers.file.filename``, set to ``str(log_file)``. ``LOGGING`` is
        not mutated.
    """
    # Any is required: the standard library configuration function accepts a
    # dict[str, Any], and the template mixes nested dicts, lists, and scalars.
    config: dict[str, Any] = copy.deepcopy(LOGGING)
    config["handlers"]["file"]["filename"] = str(log_file)
    return config


def _ensure_dir(path: Path) -> None:
    """Create ``path`` and its parents, accepting an existing directory.

    This thin wrapper is the module's only filesystem call; it exists so that
    :func:`configure_logging` can receive it as an injectable seam.

    Args:
        path: Directory to create.

    Returns:
        None.

    Raises:
        OSError: When the directory cannot be created.
    """
    path.mkdir(parents=True, exist_ok=True)


def configure_logging(
    *,
    log_dir: Path | None = None,
    environ: Mapping[str, str] | None = None,
    ensure_dir: Callable[[Path], None] = _ensure_dir,
    apply_config: Callable[[dict[str, Any]], None] = logging.config.dictConfig,
) -> Path:
    """Configure logging once and return the path of the log file.

    The first successful call resolves the log directory, creates it through
    ``ensure_dir``, and applies :func:`build_logging_config` through
    ``apply_config``. The directory is created first because the rotating file
    handler opens its file when it is constructed. Later calls return the
    recorded path and call neither seam.

    Args:
        log_dir: Explicit log directory; see :func:`resolve_log_dir`.
        environ: Environment mapping; None reads ``os.environ`` at call time.
        ensure_dir: Seam that creates the log directory.
        apply_config: Seam that applies the configuration dictionary.

    Returns:
        Path: ``<log dir>/app.log``.

    Raises:
        OSError: Propagated unchanged from ``ensure_dir``.
        ValueError: Propagated unchanged from ``apply_config``.

    Side effects:
        Creates the log directory, reconfigures the root logger, and records
        the log file path in module state. A failure leaves the state unset,
        so a later call retries the full sequence.
    """
    global _configured_log_file
    # Idempotence: once configuration has succeeded, repeated calls must not
    # reconfigure the root logger or reopen the log file.
    if _configured_log_file is not None:
        return _configured_log_file
    resolved_dir = resolve_log_dir(
        log_dir=log_dir, environ=os.environ if environ is None else environ
    )
    log_file = resolved_dir / LOG_FILE_NAME
    ensure_dir(resolved_dir)
    apply_config(build_logging_config(log_file))
    _configured_log_file = log_file
    return log_file
