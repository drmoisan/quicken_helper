"""Import side-effect check for every module under quicken_helper.

Importing a module must not configure logging, install a root handler, or
construct a file handler. The test executes each module body in a fresh module
object with the logging configuration functions replaced by recorders and with
file-handler construction replaced by a function that fails, so it proves that
import succeeds whether or not a ``logs/`` directory exists, without a
subprocess or a temporary directory.
"""

from __future__ import annotations

import importlib.util
import inspect
import logging
import logging.config
import pkgutil
import sys
from collections.abc import Callable

import pytest

import quicken_helper


def test_importing_every_module_configures_no_logging(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No module body configures logging, adds a root handler, or builds a FileHandler."""
    # Arrange: recorders attribute each configuration call to the module that
    # made it (normally the module whose body is executing); file-handler
    # construction fails outright.
    current_module: list[str] = ["<module enumeration>"]
    calls: list[tuple[str, str]] = []

    def recorder_for(function_name: str) -> Callable[..., None]:
        """Return a recorder that logs ``function_name`` against the current module."""

        def record(*args: object, **kwargs: object) -> None:
            """Record one call against the module whose code made the call.

            The caller frame's ``__name__`` identifies the module even when its
            body runs as a nested first-time import of the executing module;
            the executing module is the fallback when no caller frame exists.
            """
            frame = inspect.currentframe()
            caller = frame.f_back if frame is not None else None
            caller_name = (
                str(caller.f_globals.get("__name__", current_module[0]))
                if caller is not None
                else current_module[0]
            )
            calls.append((caller_name, function_name))

        return record

    def refuse_file_handler(*args: object, **kwargs: object) -> None:
        """Fail when any module body constructs a logging.FileHandler."""
        raise AssertionError(
            f"{current_module[0]} constructed a logging.FileHandler at import"
        )

    monkeypatch.setattr(logging.config, "dictConfig", recorder_for("dictConfig"))
    monkeypatch.setattr(logging.config, "fileConfig", recorder_for("fileConfig"))
    monkeypatch.setattr(logging, "basicConfig", recorder_for("basicConfig"))
    monkeypatch.setattr(logging.FileHandler, "__init__", refuse_file_handler)
    root_handlers_before = list(logging.getLogger().handlers)

    # Enumerate every module and subpackage under quicken_helper while the
    # recorders are active, so a package imported during the walk is checked too.
    module_names = [
        info.name
        for info in pkgutil.walk_packages(quicken_helper.__path__, "quicken_helper.")
    ]

    # Act: execute every module body in a fresh module object. The object is
    # registered in sys.modules under its own name only while its body runs,
    # because dataclasses reads sys.modules[cls.__module__] during class
    # creation; the context restores the prior entry (or its absence) afterwards.
    for name in module_names:
        spec = importlib.util.find_spec(name)
        if spec is None or spec.loader is None:
            raise AssertionError(f"no import spec or loader for {name}")
        module = importlib.util.module_from_spec(spec)
        current_module[0] = name
        with monkeypatch.context() as m:
            m.setitem(sys.modules, name, module)
            spec.loader.exec_module(module)
    current_module[0] = "<after execution>"

    # Assert: collect the distinct offending module names for the failure message.
    offending = sorted({module_name for module_name, _ in calls})
    assert calls == [], (
        "modules configured logging at import: "
        + ", ".join(offending)
        + f" (calls: {calls})"
    )
    assert (
        logging.getLogger().handlers == root_handlers_before
    ), "importing modules changed the root logger handler list"
