"""Source scans of the order adapters: no ``float``, one ``pypdf`` importer.

The scans parse each module with ``ast``, so words in docstrings and comments
do not count.
"""

from __future__ import annotations

import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
ADAPTERS = REPO_ROOT / "quicken_helper" / "orders" / "adapters"
PACKAGE = REPO_ROOT / "quicken_helper"


def parse(path: Path) -> ast.Module:
    """Return the syntax tree of one source module."""
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def float_uses(tree: ast.Module) -> list[int]:
    """Return the line numbers of every ``float`` name in a syntax tree."""
    # Any reference to the name covers calls, annotations, and isinstance uses.
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Name) and node.id == "float"
    ]


def imports_pypdf(tree: ast.Module) -> bool:
    """Return whether a syntax tree imports ``pypdf`` or one of its modules."""
    # Check both import forms for the package or a submodule of it.
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(
            alias.name.split(".")[0] == "pypdf" for alias in node.names
        ):
            return True
        if (
            isinstance(node, ast.ImportFrom)
            and (node.module or "").split(".")[0] == "pypdf"
        ):
            return True
    return False


def test_adapters_use_no_float() -> None:
    """No module under the adapters package names ``float``."""
    # Arrange
    modules = sorted(ADAPTERS.rglob("*.py"))

    # Act
    offending = {
        str(path.relative_to(REPO_ROOT)): float_uses(parse(path))
        for path in modules
        if float_uses(parse(path))
    }

    # Assert
    assert modules, "the adapters package has modules"
    assert offending == {}


def test_pypdf_imported_only_by_pdf_text() -> None:
    """``receipts/pdf_text.py`` is the only production module importing pypdf."""
    # Arrange
    modules = sorted(PACKAGE.rglob("*.py"))

    # Act
    importers = [
        path.relative_to(REPO_ROOT).as_posix()
        for path in modules
        if imports_pypdf(parse(path))
    ]

    # Assert
    assert importers == ["quicken_helper/orders/adapters/receipts/pdf_text.py"]
