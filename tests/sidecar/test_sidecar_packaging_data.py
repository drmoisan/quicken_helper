"""Packaging check: the frozen sidecar build collects the grocery package data."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

REPO_ROOT = Path(__file__).resolve().parents[2]

GROCERY_DATA_OPTION = "--collect-data quicken_helper.grocery"


def _package_sidecar_script() -> str:
    """Return the `package:sidecar` script of the root `package.json`.

    Returns:
        str: The script text.

    Raises:
        AssertionError: When the manifest has no string `package:sidecar` script.
    """
    manifest = cast(
        "dict[str, object]",
        json.loads((REPO_ROOT / "package.json").read_text(encoding="utf-8")),
    )
    scripts = manifest.get("scripts")
    assert isinstance(scripts, dict), "package.json must hold a scripts object"
    script = cast("dict[str, object]", scripts).get("package:sidecar")
    assert isinstance(script, str), "package:sidecar must be a string script"
    return script


def test_package_sidecar_collects_grocery_data() -> None:
    """The `package:sidecar` script passes the grocery package to `--collect-data`."""
    # Arrange / Act
    script = _package_sidecar_script()

    # Assert
    assert GROCERY_DATA_OPTION in script, (
        f"package:sidecar must contain {GROCERY_DATA_OPTION!r} so that the default "
        "grocery list file is in the frozen build"
    )
